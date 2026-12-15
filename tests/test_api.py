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
            conn.execute("TRUNCATE TABLE tickets RESTART IDENTITY")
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
        self.assertEqual(set(result), {"title", "description", "status", "priority"})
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
        response = self.client.patch("/tickets/1", json={"status": "RESOLVED"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {**before, "status": "RESOLVED"})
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
        self.assertEqual(response.json(), body)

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
        self.assertEqual(self.migrated_rows, expected)


if __name__ == "__main__":
    unittest.main()
