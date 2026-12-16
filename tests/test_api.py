import json
import logging
import os
import uuid
from unittest.mock import patch

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
import unittest
from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe

import jwt

from alembic import command
from alembic.config import Config
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import event, select

from app.models.models import Comment

from app.core.config import APP_NAME, APP_VERSION
from app.core import database, event_logging, security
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
        command.upgrade(config, "0005")
        with psycopg.connect(cls.test_dsn) as conn:
            conn.execute("""
                INSERT INTO users (email, display_name) VALUES ('legacy@example.com', 'Legacy User')
            """)
        command.upgrade(config, "head")
        command.upgrade(config, "head")
        with psycopg.connect(cls.test_dsn) as conn:
            cls.migrated_rows = conn.execute("SELECT * FROM tickets ORDER BY id").fetchall()
            cls.legacy_account = conn.execute(
                "SELECT email, password_hash, is_active, role FROM users"
            ).fetchone()

    @staticmethod
    def drop_test_schema(dsn, schema):
        with psycopg.connect(dsn) as conn:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))

    def setUp(self):
        with psycopg.connect(self.test_dsn) as conn:
            conn.execute("TRUNCATE TABLE comments, tickets, users RESTART IDENTITY")
            # Leave IDs starting at 1 for the fixtures that assert their values.
            self.admin_id = conn.execute("""
                INSERT INTO users (id, email, display_name, password_hash, role)
                OVERRIDING SYSTEM VALUE VALUES (1000, 'admin@example.com', 'Test Admin', 'fixture', 'admin')
                RETURNING id
            """).fetchone()[0]
        self.enterContext(patch.object(security, "SECRET_KEY", token_urlsafe(48)))
        if self._testMethodName != "test_logging":
            self.enterContext(patch("app.api.routes.ticket_controller.write_ticket_created"))
        self.client = TestClient(app, headers=self.bearer_headers(self.admin_id))
        self.addCleanup(self.client.close)

    @staticmethod
    def bearer_headers(user_id):
        return {"Authorization": f"Bearer {security.issue_access_token(user_id)}"}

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
        self.assertEqual(result["owner_id"], self.admin_id)
        page = self.client.get("/tickets").json()
        item, = page["items"]
        self.assertEqual({key: item[key] for key in result}, result)
        self.assertEqual(item["owner"]["id"], self.admin_id)
        self.assertEqual(page["total"], 1)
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
        self.assertEqual(response.json(), {**body, "id": 1, "owner_id": self.admin_id})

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
        token = security.issue_access_token(self.admin_id)
        with self.assertLogs("helpdesk.access", level=logging.INFO) as access:
            with self.assertLogs("helpdesk.ticket_events", level=logging.INFO) as audit:
                self.create("Sensitive ticket title")
                self.client.get("/tickets/1?secret=hidden-secret",
                                headers={"Authorization": f"Bearer {token}"})
                self.client.post("/auth/login", json={"email": "invalid", "password": "unlogged-password"})
                self.client.delete("/tickets/1")
        for value in (token, "hidden-secret", "Sensitive ticket title", "unlogged-password"):
            self.assertNotIn(value, " ".join(access.output + audit.output))
        access_record = json.loads(access.records[1].getMessage())
        self.assertEqual((access_record["route"], access_record["status"], access_record["user_id"]),
                         ("/tickets/{ticket_id}", 200, self.admin_id))
        event = json.loads(audit.records[0].getMessage())
        self.assertEqual(set(event), {"time", "event", "ticket_id"})
        self.assertEqual((event["event"], event["ticket_id"]), ("ticket_created", 1))

    def test_migration_preserves_existing_ticket(self):
        expected = [(*row, None, "GENERAL") for row in self.legacy_rows]
        self.assertEqual(len(expected), 1)
        self.assertEqual(self.lab6_rows, expected)
        self.assertEqual(self.migrated_rows, [(*row, None) for row in expected])
        self.assertEqual(self.legacy_account, ("legacy@example.com", None, True, "user"))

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
        self.assertEqual(ticket["owner_id"], self.admin_id)
        path = f"/tickets/{ticket['id']}"
        bad = self.client.patch(path, json={"owner_id": 999, "status": "IN_PROGRESS"})
        self.assertEqual(bad.status_code, 404)
        self.assertEqual(self.client.get(path).json(), ticket)
        self.assertEqual(
            self.client.patch(path, json={"owner_id": None}).json()["owner_id"], None
        )
        self.assertEqual(self.client.post("/tickets", json={**body, "owner_id": 999}).json()["owner_id"], self.admin_id)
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
            self.assertEqual(comment["author_id"], self.admin_id)
            self.assertEqual(comment["text"], message.strip())
            self.assertIsNotNone(datetime.fromisoformat(comment["created_at"]).tzinfo)
            comments.append(comment)
        self.assertEqual(self.client.get(path).json(), [
            {**comment, "author": {"id": self.admin_id, "display_name": "Test Admin"}}
            for comment in comments
        ])
        self.assertEqual(self.client.delete(f"/tickets/{ticket_id}").status_code, 200)
        self.assertEqual(self.client.get(path).status_code, 404)
        with psycopg.connect(self.test_dsn) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM comments").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT count(*) FROM users").fetchone()[0], 2)

    def test_comments_validate_content_and_foreign_keys(self):
        user_id = self.create_user()
        ticket_id = self.create()["id"]
        path = f"/tickets/{ticket_id}/comments"
        for message in ("", "  \t\n ", "x" * 1001):
            with self.subTest(length=len(message)):
                self.assertEqual(self.client.post(path, json={
                    "author_id": user_id, "text": message,
                }).status_code, 422)
        self.assertEqual(self.client.post(path, json={"author_id": 999, "text": "OK"}).json()["author_id"], self.admin_id)
        self.assertEqual(self.client.post("/tickets/999/comments", json={
            "author_id": user_id, "text": "OK",
        }).status_code, 404)
        self.assertEqual(len(self.client.get(path).json()), 1)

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


    def test_pagination_filters_and_sorting(self):
        owner = self.create_user()
        with psycopg.connect(self.test_dsn) as conn:
            conn.execute("""
                INSERT INTO tickets (title, description, owner_id, status, priority, created_at)
                SELECT 'Printer ' || n, 'Lab description', %s, 'IN_PROGRESS',
                       CASE WHEN n = 1 THEN 'HIGH' WHEN n = 2 THEN 'NORMAL' ELSE 'LOW' END,
                       '2026-02-01T00:00:00Z'::timestamptz
                FROM generate_series(1, 120) AS n
            """, (owner,))
            conn.execute("""
                INSERT INTO tickets (title, description, status, created_at)
                VALUES ('Other', 'Contains 100% literally', 'NEW', '2026-01-01T00:00:00Z')
            """)
        filters = {
            "status": "in_progress", "owner_id": owner, "search": "PRINTER",
            "created_after": "2026-01-31T00:00:00Z", "limit": 100,
        }
        first = self.client.get("/tickets", params=filters).json()
        second = self.client.get("/tickets", params={**filters, "offset": 100}).json()
        self.assertEqual((first["total"], second["total"]), (120, 120))
        self.assertEqual((len(first["items"]), len(second["items"])), (100, 20))
        ids = [row["id"] for row in first["items"] + second["items"]]
        self.assertEqual(ids, list(range(120, 0, -1)))
        self.assertEqual(first["items"][0]["owner"]["id"], owner)
        priority = self.client.get("/tickets", params={**filters, "sort": "priority", "limit": 3}).json()
        self.assertEqual([row["priority"] for row in priority["items"]], ["HIGH", "NORMAL", "LOW"])
        literal = self.client.get("/tickets", params={"search": "%"}).json()
        self.assertEqual([row["title"] for row in literal["items"]], ["Other"])
        self.assertEqual(self.client.get("/tickets", params={"search": "missing", "limit": 4}).json(),
                         {"items": [], "total": 0, "offset": 0, "limit": 4})
        self.assertEqual(self.client.get("/tickets", params={**filters, "offset": 120}).json(),
                         {"items": [], "total": 120, "offset": 120, "limit": 100})

    def test_invalid_ticket_filters(self):
        for params in (
            {"limit": 0}, {"limit": 101}, {"offset": -1}, {"sort": "title"},
            {"status": "wrong"}, {"owner_id": 0}, {"created_after": "not-a-date"},
            {"search": "   "},
        ):
            with self.subTest(params=params):
                self.assertEqual(self.client.get("/tickets", params=params).status_code, 422)

    def test_author_queries_with_and_without_eager_loading(self):
        ticket_id = self.create()["id"]
        with psycopg.connect(self.test_dsn) as conn:
            conn.execute("""
                INSERT INTO users (email, display_name)
                SELECT 'author' || n || '@example.com', 'Author ' || n
                FROM generate_series(1, 3) AS n
            """)
            conn.execute("""
                INSERT INTO comments (ticket_id, author_id, text)
                SELECT %s, id, 'Lab comment' FROM users WHERE id <> 1000
            """, (ticket_id,))

        statements = []

        def count_select(conn, cursor, statement, parameters, context, executemany):
            if statement.lstrip().upper().startswith("SELECT"):
                statements.append(statement)

        event.listen(database.engine, "before_cursor_execute", count_select)
        try:
            with database.SessionLocal() as session:
                comments = session.scalars(
                    select(Comment).where(Comment.ticket_id == ticket_id)
                ).all()
                self.assertEqual(len([comment.author.display_name for comment in comments]), 3)
            self.assertEqual(len(statements), 4)

            statements.clear()
            response = self.client.get(f"/tickets/{ticket_id}/comments")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(len({comment["author"]["id"] for comment in response.json()}), 3)
            self.assertEqual(len(statements), 2)  # Account lookup plus comments/author JOIN.
        finally:
            event.remove(database.engine, "before_cursor_execute", count_select)

    def auth_account(self):
        credentials = {"email": "student@example.com", "password": token_urlsafe(24)}
        response = self.client.post("/auth/register", json=credentials)
        self.assertEqual(response.status_code, 201)
        return credentials, response.json()

    def test_registration_login_and_profile(self):
        credentials, account = self.auth_account()
        self.assertEqual(set(account), {"id", "email", "display_name", "is_active", "role"})
        self.assertEqual(account["display_name"], "student")
        self.assertTrue(account["is_active"])
        with psycopg.connect(self.test_dsn) as conn:
            stored_hash = conn.execute("SELECT password_hash FROM users WHERE id <> 1000").fetchone()[0]
        self.assertTrue(stored_hash.startswith("$argon2id$"))
        self.assertNotIn(credentials["password"], stored_hash)
        self.assertTrue(security.verify_password(credentials["password"], stored_hash))

        duplicate = self.client.post("/auth/register", json=credentials)
        self.assertEqual(duplicate.status_code, 409)
        key = token_urlsafe(48)
        with patch.object(security, "SECRET_KEY", key):
            login = self.client.post("/auth/login", json=credentials)
            self.assertEqual(login.status_code, 200)
            self.assertEqual(login.headers["cache-control"], "no-store")
            self.assertEqual(set(login.json()), {"access_token", "token_type", "expires_in"})
            claims = jwt.decode(login.json()["access_token"], key, algorithms=["HS256"],
                                audience=security.AUDIENCE, issuer=security.ISSUER)
            self.assertEqual(claims["exp"] - claims["iat"], 900)
            self.assertEqual(claims["sub"], str(account["id"]))
            me = self.client.get("/users/me", headers={
                "Authorization": "Bearer " + login.json()["access_token"]
            })
            self.assertEqual(me.status_code, 200)
            self.assertEqual(me.json(), account)

    def test_wrong_password_legacy_and_invalid_credentials(self):
        credentials, _ = self.auth_account()
        self.create_user()
        wrong = self.client.post("/auth/login", json={**credentials, "password": "wrong"})
        missing = self.client.post("/auth/login", json={**credentials, "email": "missing@example.com"})
        legacy = self.client.post("/auth/login", json={**credentials, "email": "operator@example.com"})
        for response in (wrong, missing, legacy):
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.json(), {"detail": "Invalid email or password"})
        invalid = self.client.post("/auth/register", json={**credentials, "password": "Q9short"})
        self.assertEqual(invalid.status_code, 422)
        self.assertNotIn("Q9short", invalid.text)
        malformed = self.client.post("/auth/login", content='{"password":"proof-redact",')
        self.assertEqual(malformed.status_code, 422)
        self.assertNotIn("proof-redact", malformed.text)

    def test_missing_damaged_expired_and_unknown_user_tokens(self):
        _, account = self.auth_account()
        key = token_urlsafe(48)
        with patch.object(security, "SECRET_KEY", key):
            current = security.issue_access_token(account["id"])
            pieces = current.split(".")
            pieces[2] = ("A" if pieces[2][0] != "A" else "B") + pieces[2][1:]
            damaged = ".".join(pieces)
            now = datetime.now(timezone.utc)
            expired = jwt.encode({
                "sub": str(account["id"]), "iat": now - timedelta(minutes=16),
                "exp": now - timedelta(minutes=1),
                "iss": security.ISSUER, "aud": security.AUDIENCE,
            }, key, algorithm="HS256")
            wrong_audience = jwt.encode({
                "sub": str(account["id"]), "iat": now, "exp": now + timedelta(minutes=1),
                "iss": security.ISSUER, "aud": "other-app",
            }, key, algorithm="HS256")
            for token in (None, "invalid", damaged, expired, wrong_audience,
                          security.issue_access_token(999)):
                with self.subTest(token_present=token is not None):
                    headers = {"Authorization": f"Bearer {token}" if token else ""}
                    response = self.client.get("/users/me", headers=headers)
                    self.assertEqual(response.status_code, 401)
                    self.assertEqual(response.headers["www-authenticate"], "Bearer")

    def test_inactive_account_cannot_log_in_or_use_old_token(self):
        credentials, account = self.auth_account()
        with patch.object(security, "SECRET_KEY", token_urlsafe(48)):
            token = security.issue_access_token(account["id"])
            with psycopg.connect(self.test_dsn) as conn:
                conn.execute("UPDATE users SET is_active = FALSE WHERE id = %s", (account["id"],))
            login = self.client.post("/auth/login", json=credentials)
            self.assertEqual(login.status_code, 403)
            self.assertNotIn("access_token", login.json())
            me = self.client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
            self.assertEqual(me.status_code, 401)

    def test_missing_secret_during_login(self):
        credentials, _ = self.auth_account()
        with patch.object(security, "SECRET_KEY", None):
            result = self.client.post("/auth/login", json=credentials)
        self.assertEqual(result.status_code, 503)
        self.assertEqual(result.json(), {"detail": "Authentication is not configured"})

    def test_ticket_permissions_change_with_database_role(self):
        _, owner = self.auth_account()
        competitor = self.client.post("/auth/register", json={
            "email": "other@example.com", "password": token_urlsafe(24), "role": "admin",
        }).json()
        self.assertEqual(competitor["role"], "user")
        owner_headers = self.bearer_headers(owner["id"])
        other_headers = self.bearer_headers(competitor["id"])
        data = {"title": "Restricted ticket", "description": "Owned by student", "owner_id": competitor["id"]}
        created = self.client.post("/tickets", headers=owner_headers, json=data)
        self.assertEqual(created.status_code, 201)
        ticket = created.json()
        self.assertEqual(ticket["owner_id"], owner["id"])
        path = f"/tickets/{ticket['id']}"
        self.assertEqual(self.client.get(path, headers={"Authorization": ""}).status_code, 401)
        self.assertEqual(self.client.get(path, headers=owner_headers).status_code, 200)
        for method, suffix, kwargs in (
            ("GET", "", {}), ("PATCH", "", {"json": {"title": "No access"}}),
            ("DELETE", "", {}), ("GET", "/comments", {}),
            ("POST", "/comments", {"json": {"text": "No access"}}),
        ):
            response = self.client.request(method, path + suffix, headers=other_headers, **kwargs)
            self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get("/tickets", headers=other_headers).json()["total"], 0)
        self.assertEqual(self.client.get(f"/tickets?owner_id={owner['id']}", headers=other_headers).json()["total"], 0)
        self.assertEqual(self.client.get("/tickets/count", headers=other_headers).json(), {"count": 0})
        self.assertEqual(self.client.patch(path, headers=owner_headers, json={"owner_id": None}).status_code, 403)
        for status in ("IN_PROGRESS", "RESOLVED"):
            self.assertEqual(self.client.patch(path, headers=owner_headers, json={"status": status}).status_code, 200)
        self.assertEqual(self.client.patch(path, headers=owner_headers, json={"status": "CLOSED"}).status_code, 403)
        with psycopg.connect(self.test_dsn) as conn:
            conn.execute("UPDATE users SET role = 'admin' WHERE id = %s", (competitor["id"],))
        self.assertEqual(self.client.get(path, headers=other_headers).status_code, 200)
        self.assertEqual(self.client.patch(path, headers=other_headers, json={"status": "CLOSED"}).status_code, 200)
        self.assertEqual(self.client.patch(path, headers=owner_headers, json={"status": "IN_PROGRESS"}).status_code, 403)
        with psycopg.connect(self.test_dsn) as conn:
            conn.execute("UPDATE users SET role = 'user' WHERE id = %s", (competitor["id"],))
        self.assertEqual(self.client.get(path, headers=other_headers).status_code, 403)


if __name__ == "__main__":
    unittest.main()
