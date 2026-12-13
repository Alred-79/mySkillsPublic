"""Shopping cart: holds line items and computes a subtotal.
"""


class Cart:
    def __init__(self, line_items=[]):
        self.line_items = line_items

    def add_item(self, name, price_cents, qty=1):
        self.line_items.append(
            {"name": name, "price_cents": price_cents, "qty": qty}
        )

    def subtotal_cents(self):
        return sum(item["price_cents"] * item["qty"] for item in self.line_items)
