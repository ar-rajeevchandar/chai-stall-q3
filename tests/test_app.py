import unittest

from app import app, connect, init_db


class ChaiStallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        init_db()

    def setUp(self):
        self.client = app.test_client()

    def test_health_and_menu(self):
        health = self.client.get("/healthz")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json, {"database": "connected"})
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Masala Chai", page.data)

    def test_order_is_saved_in_postgres(self):
        response = self.client.post("/orders", data={"item": "masala-chai", "quantity": 2})
        self.assertEqual(response.status_code, 303)
        with connect() as db:
            order = db.execute(
                "SELECT quantity, unit_price FROM orders WHERE item_slug = %s ORDER BY id DESC LIMIT 1",
                ("masala-chai",),
            ).fetchone()
        self.assertEqual(order, {"quantity": 2, "unit_price": 25})

    def test_rejects_invalid_order(self):
        self.assertEqual(self.client.post("/orders", data={"item": "masala-chai", "quantity": 0}).status_code, 400)
        self.assertEqual(self.client.post("/orders", data={"item": "missing", "quantity": 1}).status_code, 404)
