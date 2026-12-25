"""In-memory inventory helpers used by the demo application."""


def stock_total(items):
    return sum(item["quantity"] for item in items)


def find_item(items, sku):
    for item in items:
        if item["sku"] == sku:
            return item
    return None


def add_stock(items, sku, quantity):
    if quantity < 0:
        raise ValueError("Quantity must be non-negative")
    item = find_item(items, sku)
    if item is None:
        raise KeyError(sku)
    item["quantity"] += quantity
