"""Summarize paid order counts, revenue, and best sellers by date."""

import argparse
import csv
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
import sys

INPUT_FILE_PATH = Path(__file__).with_name("orders.csv")


@dataclass
class DailyTotals:
    orders: int = 0
    revenue: Decimal = field(default_factory=lambda: Decimal("0"))
    products: dict[str, int] = field(default_factory=dict)


def calculate_daily_sales(file_path: str | Path = INPUT_FILE_PATH) -> int:
    """Print daily paid-order summaries for a well-formed orders CSV."""
    daily_totals: dict[str, DailyTotals] = {}

    with Path(file_path).open(encoding="utf-8", newline="") as csv_file:
        for row in csv.DictReader(csv_file):
            order_date = row["date"]
            totals = daily_totals.setdefault(order_date, DailyTotals())

            if row["status"].lower() == "paid":
                quantity = int(row["qty"])
                totals.orders += 1
                totals.revenue += quantity * Decimal(row["unit_price"])
                totals.products[row["product"]] = (
                    totals.products.get(row["product"], 0) + quantity
                )

    for order_date in sorted(daily_totals):
        totals = daily_totals[order_date]
        products = totals.products
        if products:
            best_seller = min(
                products,
                key=lambda product: (
                    -products[product],
                    product.casefold(),
                    product,
                ),
            )
        else:
            best_seller = "no product"
        print(
            f"date: {order_date}, orders: {totals.orders}, "
            f"revenue: {totals.revenue:.2f} EGP, "
            f"best_seller: {best_seller}"
        )

    print("exit code: 0")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "input_file",
        nargs="?",
        type=Path,
        default=INPUT_FILE_PATH,
        help="input CSV path (default: orders.csv beside this script)",
    )
    args = parser.parse_args()
    return calculate_daily_sales(args.input_file)


if __name__ == "__main__":
    sys.exit(main())
