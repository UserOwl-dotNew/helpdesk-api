import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import psycopg
from fastapi.testclient import TestClient

from app.core import database
from app.main import app
from app.models.models import Ticket
from app.repositories.ticket_repository import TicketRepository


class DatabaseRegressionTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.created_at = datetime(2026, 12, 15, tzinfo=timezone.utc)
        self.row = {
            "id": 7, "title": "Server error",
            "description": "The server is not responding",
            "status": "NEW", "priority": "NORMAL",
            "created_at": self.created_at,
        }

    def test_datetime_mapping(self):
        ticket = Ticket.model_validate(self.row)
        self.assertEqual(ticket.created_at, self.created_at)
        self.assertEqual(ticket.status.value, "NEW")
        self.assertIsNotNone(Ticket(title="Test", description="Description").created_at.tzinfo)

    @patch("app.repositories.ticket_repository.get_connection")
    def test_insert_mapping_and_resource_contexts(self, get_connection):
        connection = MagicMock()
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = self.row
        get_connection.return_value.__enter__.return_value = connection
        response = self.client.post("/tickets", json={
            "title": self.row["title"], "description": self.row["description"],
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json(), {k: self.row[k] for k in (
            "title", "description", "status", "priority")})
        query, values = cursor.execute.call_args.args
        self.assertIn("RETURNING", query)
        self.assertIn("%s", query)
        self.assertEqual(values, (self.row["title"], self.row["description"], "NEW", "NORMAL"))
        connection.cursor.return_value.__exit__.assert_called_once()
        get_connection.return_value.__exit__.assert_called_once()

    @patch("app.core.database.psycopg.connect", side_effect=psycopg.OperationalError("secret-dsn"))
    @patch.object(database, "DATABASE_URL", "postgresql://test:test@localhost/test")
    def test_database_unavailable(self, connect):
        self.assertEqual(self.client.get("/health").status_code, 200)
        for method, path, kwargs in [
            ("GET", "/health/db", {}), ("GET", "/tickets", {}),
            ("POST", "/tickets", {"json": {"title": "Server error", "description": "Server unavailable"}}),
        ]:
            response = self.client.request(method, path, **kwargs)
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json(), {"detail": "Database is unavailable"})
            self.assertNotIn("secret-dsn", response.text)

    @patch.object(database, "DATABASE_URL", None)
    def test_missing_database_url(self):
        response = self.client.get("/health/db")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"detail": "Database is unavailable"})

    @patch("app.api.routes.system_controller.get_connection")
    def test_database_health_success(self, get_connection):
        cursor = get_connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        self.assertEqual(self.client.get("/health/db").json(), {"status": "ok"})
        cursor.execute.assert_called_once_with("SELECT 1")
        get_connection.return_value.__exit__.assert_called_once()


if __name__ == "__main__":
    unittest.main()
