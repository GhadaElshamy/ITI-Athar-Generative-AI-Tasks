"""Summarize paid order counts, revenue, and best sellers by date."""

import argparse
import csv
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, DecimalException, InvalidOperation
from pathlib import Path
import re
import sys
import unicodedata

INPUT_FILE_PATH = Path(__file__).with_name("orders.csv")
VALID_STATUSES = {"paid", "unpaid", "refunded", "cancelled"}
INTEGER_PATTERN = re.compile(r"[+-]?\d+")
ISO_DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
DECIMAL_PATTERN = re.compile(
    r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
)


@dataclass(frozen=True)
class Order:
    date: str
    product: str
    quantity: int
    line_total: Decimal
    status: str


@dataclass
class DailyTotals:
    orders: int = 0
    revenue: Decimal = field(default_factory=lambda: Decimal("0"))
    products: dict[str, int] = field(default_factory=dict)


def _is_customer_letter(character: str) -> bool:
    if "A" <= character <= "Z" or "a" <= character <= "z":
        return True
    return (
        unicodedata.category(character).startswith("L")
        and unicodedata.name(character, "").startswith("ARABIC LETTER")
    )


def _is_valid_customer_name(name: str) -> bool:
    name = name.strip()
    return bool(name) and any(
        _is_customer_letter(character) for character in name
    ) and all(
        character == " " or _is_customer_letter(character)
        for character in name
    )


def _validate_row(
    row: dict[str | None, str | None],
) -> tuple[Order | None, str | None]:
    """Return parsed order data, or the name of its first invalid column."""
    order_id = (row.get("order_id") or "").strip()
    if not INTEGER_PATTERN.fullmatch(order_id):
        return None, "order_id"

    for column in ("date", "customer", "product", "qty", "unit_price", "status"):
        if not (row.get(column) or "").strip():
            return None, column

    customer = (row["customer"] or "").strip()
    if not _is_valid_customer_name(customer):
        return None, "customer"

    date_text = (row["date"] or "").strip()
    if not ISO_DATE_PATTERN.fullmatch(date_text):
        return None, "date"
    try:
        order_date = date.fromisoformat(date_text)
    except ValueError:
        return None, "date"

    quantity_text = (row["qty"] or "").strip()
    if not INTEGER_PATTERN.fullmatch(quantity_text):
        return None, "qty"
    quantity = int(quantity_text)
    if quantity <= 0:
        return None, "qty"

    price_text = (row["unit_price"] or "").strip()
    if not DECIMAL_PATTERN.fullmatch(price_text):
        return None, "unit_price"
    try:
        unit_price = Decimal(price_text)
    except InvalidOperation:
        return None, "unit_price"
    if not unit_price.is_finite() or unit_price <= 0:
        return None, "unit_price"
    try:
        line_total = quantity * unit_price
    except DecimalException:
        return None, "unit_price"

    status = (row["status"] or "").strip().lower()
    if status not in VALID_STATUSES:
        return None, "status"

    return (
        Order(
            date=order_date.isoformat(),
            product=(row["product"] or "").strip(),
            quantity=quantity,
            line_total=line_total,
            status=status,
        ),
        None,
    )


def calculate_daily_sales(file_path: str | Path = INPUT_FILE_PATH) -> int:
    """Print daily paid-order summaries and return 1 for invalid or empty input."""
    daily_totals: dict[str, DailyTotals] = {}
    warnings: list[str] = []
    row_count = 0

    try:
        with Path(file_path).open(encoding="utf-8-sig", newline="") as csv_file:
            for row in csv.DictReader(csv_file):
                row_count += 1
                order_id = (row.get("order_id") or "").strip() or "unknown"
                if None in row:
                    warnings.append(f"Warning!! Invalid row for order {order_id}")
                    continue

                order, invalid_column = _validate_row(row)
                if invalid_column is not None:
                    warnings.append(
                        f"Warning!! Invalid {invalid_column} for order {order_id}"
                    )
                    continue
                if order is None:
                    continue

                if order.status == "paid":
                    totals = daily_totals.get(order.date)
                    if totals is None:
                        totals = DailyTotals()
                    try:
                        revenue = totals.revenue + order.line_total
                    except DecimalException:
                        warnings.append(
                            f"Warning!! Invalid unit_price for order {order_id}"
                        )
                        continue
                    totals.orders += 1
                    totals.revenue = revenue
                    daily_totals[order.date] = totals
                    totals.products[order.product] = (
                        totals.products.get(order.product, 0) + order.quantity
                    )
                else:
                    daily_totals.setdefault(order.date, DailyTotals())
    except FileNotFoundError:
        print("Warning!! File not found")
        print("exit code: 1")
        return 1

    exit_code = 0
    if row_count == 0:
        print("Warning!! Empty File provided, no orders to scan")
        exit_code = 1

    for warning in warnings:
        print(warning)
        exit_code = 1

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

    print(f"exit code: {exit_code}")
    return exit_code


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
