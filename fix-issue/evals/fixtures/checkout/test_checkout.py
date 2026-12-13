"""Checkout tests."""

from cart import Cart
from pricing import amount_due_cents
from format_money import format_cents


def test_sample_cart_subtotal():
    sample_cart = Cart()
    sample_cart.add_item("bagel", 300)
    sample_cart.add_item("juice", 250)
    assert sample_cart.subtotal_cents() == 550


def test_discount_math_on_explicit_cart():
    cart = Cart(line_items=[])
    cart.add_item("bagel", 300)
    cart.add_item("juice", 250)
    # 550 cents, 10% off -> 495 cents.
    assert amount_due_cents(cart, percent_off=10) == 495


def test_single_coffee_no_discount():
    cart = Cart()
    cart.add_item("coffee", 400)
    assert amount_due_cents(cart) == 400
    assert format_cents(amount_due_cents(cart)) == "$4.00"


def test_format_money_is_fine():
    assert format_cents(0) == "$0.00"
    assert format_cents(5) == "$0.05"
    assert format_cents(410) == "$4.10"
    assert format_cents(-410) == "-$4.10"
    assert format_cents(1234567) == "$12,345.67"
