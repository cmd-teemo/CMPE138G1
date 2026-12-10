"""A multi-unit historical order must use its recorded unit prices, not catalog prices."""
import sqlite3
import unittest

from app.queries import workload


class RevenueTests(unittest.TestCase):
    def test_multi_unit_lines_at_different_historical_prices(self):
        with sqlite3.connect(":memory:") as db:
            db.execute("ATTACH DATABASE ':memory:' AS cmpe138_project")
            db.executescript("""
                CREATE TABLE cmpe138_project.products(product_id INTEGER, category TEXT, price REAL);
                CREATE TABLE cmpe138_project.orders(order_id INTEGER, order_date TEXT);
                CREATE TABLE cmpe138_project.order_items(order_item_id INTEGER, order_id INTEGER,
                    product_id INTEGER, quantity INTEGER, price REAL);
                INSERT INTO cmpe138_project.products VALUES (102,'Toys',999);
                INSERT INTO cmpe138_project.orders VALUES (1,'2026-12-01');
                INSERT INTO cmpe138_project.order_items VALUES (1,1,102,2,10),(2,1,102,3,8);
            """)
            values = {"category": "Toys", "product_id": 102}
            self.assertEqual(db.execute(workload()["Q08"]["sql"], values).fetchall(), [("Toys", 44)])
            for key in ("Q09A", "Q09B"):
                with self.subTest(query=key):
                    self.assertEqual(db.execute(workload()[key]["sql"], values).fetchall(), [("2026-12-01", 5, 44)])


if __name__ == "__main__":
    unittest.main()
