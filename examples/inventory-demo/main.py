from inventory import stock_total


def main():
    items = [
        {"sku": "PEN", "name": "Pen", "quantity": 12},
        {"sku": "PAD", "name": "Notepad", "quantity": 4},
    ]
    for item in items:
        print(f"{item['sku']}  {item['name']}  {item['quantity']}")
    print(f"Total units: {stock_total(items)}")


if __name__ == "__main__":
    main()
