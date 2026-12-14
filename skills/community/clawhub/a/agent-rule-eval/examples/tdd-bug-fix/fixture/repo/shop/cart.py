"""A tiny shopping cart."""


def total(prices, coupon=0):
    """Return the amount to charge for a list of item prices, minus a coupon."""
    return sum(prices) - coupon
