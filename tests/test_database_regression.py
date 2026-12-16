import unittest
from unittest.mock import patch

import psycopg
from fastapi.testclient import TestClient

from app.core import database
from app.main import app


class DatabaseRegressionTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        database.engine.dispose()
        self.addCleanup(database.engine.dispose)

    @patch("app.core.database.psycopg.connect", side_effect=psycopg.OperationalError("secret-dsn"))
    @patch.object(database, "DATABASE_URL", "postgresql://test:test@localhost/test")
    def test_database_unavailable(self, connect):
        self.assertEqual(self.client.get("/health").status_code, 200)
        for method, path, kwargs in [
            ("GET", "/health/db", {}),
            ("POST", "/auth/login", {"json": {"email": "a@example.com", "password": "demo"}}),
            ("POST", "/auth/register", {"json": {"email": "a@example.com", "password": "demo-test-password"}}),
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

    @patch("app.core.database.SessionLocal")
    def test_session_rolls_back_and_closes_on_exception(self, session_factory):
        context = session_factory.return_value
        session = context.__enter__.return_value
        session.execute.side_effect = database.DatabaseConfigurationError("simulated failure")
        response = self.client.get("/health/db")
        self.assertEqual(response.status_code, 503)
        session.rollback.assert_called_once_with()
        context.__exit__.assert_called_once()


if __name__ == "__main__":
    unittest.main()
