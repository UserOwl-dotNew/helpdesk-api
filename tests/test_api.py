import logging
import os
import uuid
from unittest.mock import patch

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
import unittest
from datetime import datetime

from alembic import command
from alembic.config import Config
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.config import APP_NAME, APP_VERSION
from app.core import database
from app.main import app


@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "Set TEST_DATABASE_URL for PostgreSQL integration tests")
class HelpdeskApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dsn = os.environ["TEST_DATABASE_URL"]
        schema = "helpdesk_test_" + uuid.uuid4().hex
        with psycopg.connect(dsn) as conn:
            conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        cls.addClassCleanup(cls.drop_test_schema, dsn, schema)
        cls.test_dsn = make_conninfo(dsn, options=f"-c search_path={schema}")
        with psycopg.connect(cls.test_dsn) as conn:
            conn.execute("""
                CREATE TABLE tickets (
                    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    title VARCHAR(120) NOT NULL CHECK (char_length(title) >= 3),
                    description TEXT NOT NULL CHECK (char_length(description) >= 10),
                    status VARCHAR(20) NOT NULL DEFAULT 'NEW'
                        CHECK (status IN ('NEW', 'IN_PROGRESS', 'RESOLVED', 'CLOSED')),
                    priority VARCHAR(10) NOT NULL DEFAULT 'NORMAL'
                        CHECK (priority IN ('LOW', 'NORMAL', 'HIGH')),
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                INSERT INTO tickets (title, description, status, priority, created_at)
                VALUES ('Legacy ticket', 'Created before Alembic', 'RESOLVED', 'HIGH',
                        '2025-01-01 10:00:00+00')
            """)
            cls.legacy_rows = conn.execute("SELECT * FROM tickets ORDER BY id").fetchall()

        database.engine.dispose()
        cls.enterClassContext(patch.object(database, "DATABASE_URL", cls.test_dsn))
        cls.addClassCleanup(database.engine.dispose)
        config = Config("alembic.ini")
        command.stamp(config, "0001")
        command.upgrade(config, "0003")
        with psycopg.connect(cls.test_dsn) as conn:
            cls.lab6_rows = conn.execute("SELECT * FROM tickets ORDER BY id").fetchall()
        command.upgrade(config, "head")
        command.upgrade(config, "head")
        with psycopg.connect(cls.test_dsn) as conn:
            cls.migrated_rows = conn.execute("SELECT * FROM tickets ORDER BY id").fetchall()

    @staticmethod
    def drop_test_schema(dsn, schema):
        with psycopg.connect(dsn) as conn:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))

    def setUp(self):
        with psycopg.connect(self.test_dsn) as conn:
            conn.execute("TRUNCATE TABLE comments, tickets, users RESTART IDENTITY")
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def create(self, title="Server error"):
        response = self.client.post("/tickets", json={
            "title": title, "description": "The server is not responding"
        })
        self.assertEqual(response.status_code, 201)
        return response.json()

    def test_system_routes(self):
        self.assertEqual(self.client.get("/").json(), {"name": APP_NAME})
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})
        self.assertEqual(self.client.get("/health/db").json(), {"status": "ok"})
        self.assertEqual(self.client.get("/info").json()["version"], APP_VERSION)
        self.assertEqual(self.client.get("/system/version").json(), {"version": APP_VERSION})
        self.assertEqual(self.client.get("/docs").status_code, 200)
        response = self.client.get("/time").json()
        self.assertEqual(datetime.fromisoformat(response["local_time"]),
                         datetime.fromisoformat(response["utc_time"]))

    def test_create_and_list(self):
        result = self.create()
        self.assertEqual(result["status"], "NEW")
        self.assertEqual(result["priority"], "NORMAL")
        self.assertEqual(set(result), {"id", "owner_id", "title", "description", "status", "priority"})
        self.assertEqual(result["id"], 1)
        self.assertIsNone(result["owner_id"])
        self.assertEqual(self.client.get("/tickets").json(), [result])
        self.assertEqual(self.client.get("/tickets/1").json(), result)
        self.assertEqual(self.client.get("/tickets/count").json(), {"count": 1})

    def test_delete_middle_and_create(self):
        self.create("First ticket")
        self.create("Second ticket")
        third = self.create("Third ticket")
        self.assertEqual(self.client.delete("/tickets/2").status_code, 200)
        self.assertEqual(self.client.get("/tickets/2").status_code, 404)
        self.assertEqual(self.client.get("/tickets/3").json(), third)
        fourth = self.create("Fourth ticket")
        self.assertEqual(self.client.get("/tickets/4").json(), fourth)
        self.assertEqual(self.client.get("/tickets/3").json(), third)
        self.assertEqual(self.client.get("/tickets/count").json(), {"count": 3})

    def test_persistence_across_requests(self):
        result = self.create()
        self.assertEqual(self.client.get("/tickets/1").json(), result)

    def test_partial_update(self):
        before = self.create()
        with psycopg.connect(self.test_dsn) as conn:
            timestamp = conn.execute("SELECT created_at FROM tickets WHERE id = 1").fetchone()[0]
        response = self.client.patch("/tickets/1", json={"status": "IN_PROGRESS"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {**before, "status": "IN_PROGRESS"})
        with psycopg.connect(self.test_dsn) as conn:
            created_at, updated_at, category = conn.execute(
                "SELECT created_at, updated_at, category FROM tickets WHERE id = 1"
            ).fetchone()
        self.assertEqual(created_at, timestamp)
        self.assertIsNotNone(updated_at)
        self.assertGreaterEqual(updated_at, created_at)
        self.assertEqual(category, "GENERAL")
        self.assertEqual(self.client.get("/tickets/1").json(), response.json())

    def test_full_update(self):
        self.create()
        body = {"title": "Updated ticket", "description": "Updated description",
                "status": "IN_PROGRESS", "priority": "HIGH"}
        response = self.client.patch("/tickets/1", json=body)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {**body, "id": 1, "owner_id": None})

    def test_missing_ticket(self):
        for method, kwargs in [("GET", {}), ("DELETE", {}),
                               ("PATCH", {"json": {"status": "RESOLVED"}})]:
            with self.subTest(method=method):
                self.assertEqual(self.client.request(method, "/tickets/999", **kwargs).status_code, 404)
        self.assertEqual(self.client.get("/tickets/count").json(), {"count": 0})

    def test_invalid_create(self):
        for body in [{"title": "AB", "description": "Valid description"},
                     {"title": "Valid title"}]:
            self.assertEqual(self.client.post("/tickets", json=body).status_code, 422)

    def test_invalid_patch(self):
        self.create()
        for body in [{"status": "UNKNOWN"}, {"title": None}, {"description": "short"}]:
            self.assertEqual(self.client.patch("/tickets/1", json=body).status_code, 422)
        self.assertEqual(self.client.get("/tickets/abc").status_code, 422)

    def test_unknown_route(self):
        self.assertEqual(self.client.get("/unknown").status_code, 404)

    def test_logging(self):
        with self.assertLogs("app.services.ticket_service", level=logging.INFO) as logs:
            self.create("Sensitive ticket title")
            self.client.delete("/tickets/1")
        output = " ".join(logs.output)
        self.assertIn("Ticket created: id=1", output)
        self.assertIn("Ticket deleted: id=1", output)
        self.assertNotIn("Sensitive ticket title", output)
        self.assertNotIn("The server is not responding", output)

    def test_migration_preserves_existing_ticket(self):
        expected = [(*row, None, "GENERAL") for row in self.legacy_rows]
        self.assertEqual(len(expected), 1)
        self.assertEqual(self.lab6_rows, expected)
        self.assertEqual(self.migrated_rows, [(*row, None) for row in expected])

    def create_user(self):
        response = self.client.post("/users", json={
            "email": "operator@example.com", "display_name": "Support Operator",
        })
        self.assertEqual(response.status_code, 201)
        return response.json()["id"]

    def test_owner_assignment_and_duplicate_email(self):
        user_id = self.create_user()
        body = {"title": "VPN", "description": "Connection fails", "owner_id": user_id}
        response = self.client.post("/tickets", json=body)
        self.assertEqual(response.status_code, 201)
        ticket = response.json()
        self.assertEqual(ticket["owner_id"], user_id)
        path = f"/tickets/{ticket['id']}"
        bad = self.client.patch(path, json={"owner_id": 999, "status": "IN_PROGRESS"})
        self.assertEqual(bad.status_code, 404)
        self.assertEqual(self.client.get(path).json(), ticket)
        self.assertEqual(
            self.client.patch(path, json={"owner_id": None}).json()["owner_id"], None
        )
        self.assertEqual(self.client.post("/tickets", json={**body, "owner_id": 999}).status_code, 404)
        self.assertEqual(self.client.post("/users", json={
            "email": "operator@example.com", "display_name": "Duplicate",
        }).status_code, 409)

    def test_status_workflow_and_atomic_patch(self):
        ticket = self.create()
        path = f"/tickets/{ticket['id']}"
        forbidden = self.client.patch(path, json={"status": "CLOSED", "title": "Changed title"})
        self.assertEqual(forbidden.status_code, 409)
        self.assertEqual(self.client.get(path).json(), ticket)
        for status in ("IN_PROGRESS", "RESOLVED", "IN_PROGRESS", "RESOLVED", "CLOSED"):
            response = self.client.patch(path, json={"status": status})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["status"], status)
        self.assertEqual(self.client.patch(path, json={"status": "IN_PROGRESS"}).status_code, 409)

    def test_comments_create_list_and_cascade(self):
        user_id = self.create_user()
        ticket_id = self.create()["id"]
        path = f"/tickets/{ticket_id}/comments"
        self.assertEqual(self.client.get(path).json(), [])
        comments = []
        for message in ("  Checking VPN logs  ", "x" * 1000):
            response = self.client.post(path, json={"author_id": user_id, "text": message})
            self.assertEqual(response.status_code, 201)
            comment = response.json()
            self.assertEqual(comment["ticket_id"], ticket_id)
            self.assertEqual(comment["author_id"], user_id)
            self.assertEqual(comment["text"], message.strip())
            self.assertIsNotNone(datetime.fromisoformat(comment["created_at"]).tzinfo)
            comments.append(comment)
        self.assertEqual(self.client.get(path).json(), comments)
        self.assertEqual(self.client.delete(f"/tickets/{ticket_id}").status_code, 200)
        self.assertEqual(self.client.get(path).status_code, 404)
        with psycopg.connect(self.test_dsn) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM comments").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT count(*) FROM users").fetchone()[0], 1)

    def test_comments_validate_content_and_foreign_keys(self):
        user_id = self.create_user()
        ticket_id = self.create()["id"]
        path = f"/tickets/{ticket_id}/comments"
        for message in ("", "  \t\n ", "x" * 1001):
            with self.subTest(length=len(message)):
                self.assertEqual(self.client.post(path, json={
                    "author_id": user_id, "text": message,
                }).status_code, 422)
        self.assertEqual(self.client.post(path, json={"author_id": 999, "text": "OK"}).status_code, 404)
        self.assertEqual(self.client.post("/tickets/999/comments", json={
            "author_id": user_id, "text": "OK",
        }).status_code, 404)
        self.assertEqual(self.client.get(path).json(), [])

    def test_comment_is_rolled_back_if_an_exception_occurs_after_flush(self):
        user_id = self.create_user()
        ticket_id = self.create()["id"]
        path = f"/tickets/{ticket_id}/comments"
        def fail_after_flush(comment):
            self.assertIsNotNone(comment.id)
            raise HTTPException(500, "Simulated error after flush")

        with patch("app.services.ticket_service.CommentDto.model_validate",
                   side_effect=fail_after_flush):
            response = self.client.post(path, json={"author_id": user_id, "text": "Rollback check"})
        self.assertEqual(response.status_code, 500)
        self.assertEqual(self.client.get(path).json(), [])



if __name__ == "__main__":
    unittest.main()
