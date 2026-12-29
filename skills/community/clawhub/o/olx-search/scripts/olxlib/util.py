"""Спільний стан виводу: перемикач --summary і друк прогресу."""
SUMMARY = False


def say(*a):
    """Друк прогресу, вимкнений у --summary."""
    if not SUMMARY:
        print(*a)
