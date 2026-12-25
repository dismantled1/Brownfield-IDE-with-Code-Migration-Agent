import unittest

from inventory import add_stock, find_item, stock_total


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.items = [{"sku": "PEN", "quantity": 3}, {"sku": "PAD", "quantity": 2}]

    def test_total(self):
        self.assertEqual(stock_total(self.items), 5)

    def test_add_stock(self):
        add_stock(self.items, "PEN", 4)
        self.assertEqual(find_item(self.items, "PEN")["quantity"], 7)

    def test_negative_quantity(self):
        with self.assertRaises(ValueError):
            add_stock(self.items, "PEN", -1)

    def test_unknown_sku(self):
        with self.assertRaises(KeyError):
            add_stock(self.items, "UNKNOWN", 1)
