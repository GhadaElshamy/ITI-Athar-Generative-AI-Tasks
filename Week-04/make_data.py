"""Generate a deterministic sample orders.csv for the Week 4 exercise."""

import argparse
import csv
import random
from pathlib import Path

SEED = 2026
HEADER = (
    "order_id",
    "date",
    "customer",
    "product",
    "qty",
    "unit_price",
    "status",
)


def generate_orders(empty: bool = False, output_path: Path | None = None) -> Path:
    """Write sample orders to CSV; empty=True writes only the header."""
    if output_path is None:
        output_path = Path(__file__).with_name("orders.csv")

    rows = []
    if not empty:
        rows.extend(
            [
                ["11001", "2026-11-24", "محمد احمد", "T-shirt", "2", "210.332", "paid"],
                ["11002", "2026-11-24", "Mona Ali", "Scarf", "1", "85.555", "paid"],
                ["11003", "2026-11-26", "سارة محمود", "Socks", "3", "50.00", "paid"],
                ["11004", "2026-11-26", "Ali Hassan", "Gloves", "3", "240.00", "paid"],
                ["11005", "2026-11-28", "Nour Adel", "Scarf", "1", "100.00", "refunded"],
                ["11006", "2026-11-28", "Omar Samir", "T-shirt", "2", "120.00", "REFUNDED"],
                ["11007", "2026-11-30", "Mariam Fathy", "Socks", "1", "ab23", "paid"],
                ["11008", "30/11/2026", "Youssef Amin", "Gloves", "2", "240.00", "paid"],
                ["11009", "2026-11-29", "ليلى حسن", "Scarf", "1", "100.00", "cancelled"],
                ["11010", "2026-11-25", "Omar Samir", "Scarf", "1", "-50.00", "paid"],
                ["11011", "2026-11-25", "Mona Ali", "Socks", "-2", "50.00", "paid"],
                ["11012", "2026-11-25", "ليلى حسن", "Gloves", "2.5", "240.00", "paid"],
                ["11013", "2026-11-25", "محمد احمد", "T-shirt", "2", "75.25", "paid"],
                ["11014", "2026-11-31", "Ali Hassan", "Bag", "1", "140.00", "paid"],
                ["11015", "2026-12-01", "Ali Hassan", "Bag", "1", "140.125", "paid"],
                ["11016", "2026-12-01", "Mona Ali", "Socks", "2", "50.333", "paid"],
                ["11017", "2026-12-02", "سارة محمود", "T-shirt", "3", "10.101", "paid"],
                ["11018", "2026-12-02", "Nour Adel", "Gloves", "1", "70.778", "paid"],
            ]
        )

        rng = random.Random(SEED)
        customers = (
            "Mona Ali",
            "Omar Samir",
            "Nour Adel",
            "محمد احمد",
            "سارة محمود",
            "ليلى حسن",
        )
        products = ("Gloves", "Scarf", "Socks", "T-shirt")
        dates = (
            "2026-11-20",
            "2026-11-21",
            "2026-11-22",
            "2026-11-23",
            "2026-11-27",
            "2026-11-29",
            "2026-11-30",
        )
        statuses = ("paid", "paid", "unpaid", "refunded", "cancelled")
        prices = ("50.00", "85.50", "100.00", "120.00", "240.00")

        for order_id in range(11019, 11036):
            rows.append(
                [
                    str(order_id),
                    rng.choice(dates),
                    rng.choice(customers),
                    rng.choice(products),
                    str(rng.randint(1, 5)),
                    rng.choice(prices),
                    rng.choice(statuses),
                ]
            )

    with output_path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(HEADER)
        writer.writerows(rows)

    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--empty",
        action="store_true",
        help="write only the CSV header to test empty input handling",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).with_name("orders.csv"),
        help="output CSV path (default: orders.csv beside this script)",
    )
    args = parser.parse_args()
    generate_orders(empty=args.empty, output_path=args.output)


if __name__ == "__main__":
    main()
