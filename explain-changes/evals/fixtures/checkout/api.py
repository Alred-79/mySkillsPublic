"""Public checkout API."""

from cart import checkout_total


def final_price(order):
    """Public entry point: total an order with its promo discount."""
    return checkout_total(order["items"], order["promo_pct"])
