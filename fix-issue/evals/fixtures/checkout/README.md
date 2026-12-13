# checkout

A tiny checkout service.

## The report

> A customer's checkout total is way higher than their cart. A brand-new cart
> with one $4.00 coffee and no discount charges them much more than $4.00, but
> only when the app has handled other carts first.

## Run it

```bash
# from this directory, in any env with pytest
python -m pytest -q
python -m pytest -q test_checkout.py::test_single_coffee_no_discount
```

## Files

- `cart.py`: shopping cart and subtotal.
- `pricing.py`: discount and tax to amount due.
- `format_money.py`: currency formatting.
- `test_checkout.py`: the test suite.
