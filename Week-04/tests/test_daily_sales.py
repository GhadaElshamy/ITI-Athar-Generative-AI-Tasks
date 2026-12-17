import subprocess
import sys
from pathlib import Path
import pytest

# Update this path to point to your implementation script
SCRIPT_PATH = Path(__file__).parent.parent / "daily_sales.py"
TEST_DIR = Path(__file__).parent / "test_data"
TEST_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = "order_id,date,customer,product,qty,unit_price,status\n"


def write_csv(filename: str, rows: list[str], include_header: bool = True) -> Path:
    file_path = TEST_DIR / filename
    content = HEADERS if include_header else ""
    content += "\n".join(rows) + ("\n" if rows else "")
    file_path.write_text(content, encoding="utf-8")
    return file_path


def run_module(csv_path: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), str(csv_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# Checks C1 – C10
# ---------------------------------------------------------------------------

def test_c1_basic_paid_orders_revenue_and_best_seller():
    
    csv_file = write_csv("c1.csv", [
        "11010,2026-03-02,Ali,Scarf,2,100.0,paid",
        "11011,2026-03-02,Mona,Socks,3,50.0,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 0
    assert "date: 2026-03-02, orders: 2, revenue: 350.00 EGP, best_seller: Socks" in result.stdout
    assert "exit code: 0" in result.stdout.lower()


def test_c2_ignores_refunded_order():
    
    csv_file = write_csv("c2.csv", [
        "11010,2026-03-02,Ali,Scarf,1,100.0,paid",
        "11011,2026-03-02,Mona,Scarf,2,100.0,refunded",
    ])
    result = run_module(csv_file)
    assert result.returncode == 0
    assert "date: 2026-03-02, orders: 1, revenue: 100.00 EGP, best_seller: Scarf" in result.stdout
    assert "exit code: 0" in result.stdout.lower()


def test_c3_day_with_no_paid_orders():
   
    csv_file = write_csv("c3.csv", [
        "11010,2026-03-02,Ali,Scarf,1,100.0,unpaid",
        "11011,2026-03-02,Mona,Gloves,2,70.0,refunded",
    ])
    result = run_module(csv_file)
    assert result.returncode == 0
    assert "date: 2026-03-02, orders: 0, revenue: 0.00 EGP, best_seller: no product" in result.stdout
    assert "exit code: 0" in result.stdout.lower()


def test_c4_best_seller_tie_alphabetical():
    
    csv_file = write_csv("c4.csv", [
        "11010,2026-03-02,Ali,Socks,2,50.0,paid",
        "11011,2026-03-02,Mona,Gloves,2,70.0,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 0
    assert "date: 2026-03-02, orders: 2, revenue: 240.00 EGP, best_seller: Gloves" in result.stdout
    assert "exit code: 0" in result.stdout.lower()


def test_c5_invalid_float_quantity_warns_and_continues():
    
    csv_file = write_csv("c5.csv", [
        "11010,2026-03-02,Ali,Socks,2.9,50.0,paid",
        "11011,2026-03-02,Mona,Gloves,2,70.0,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 1
    assert "Warning!! Invalid qty for order 11010" in result.stdout
    assert "11010" in result.stdout
    assert "date: 2026-03-02, orders: 1, revenue: 140.00 EGP, best_seller: Gloves" in result.stdout
    assert "exit code: 1" in result.stdout.lower()


def test_c6_ascending_date_order_and_case_insensitive_status():
    
    csv_file = write_csv("c6.csv", [
        "11011,2026-03-05,Ali,Socks,2,50.0,PAID",
        "11010,2026-03-02,Mona,Gloves,1,70.0,paid",
        "11012,2026-03-05,Mai,Scarf,1,100.0,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 0
    idx_early = result.stdout.find("date: 2026-03-02, orders: 1, revenue: 70.00 EGP, best_seller: Gloves")
    idx_late = result.stdout.find("date: 2026-03-05, orders: 2, revenue: 200.00 EGP, best_seller: Socks")
    assert idx_early != -1
    assert idx_late != -1
    assert idx_early < idx_late
    assert "exit code: 0" in result.stdout.lower()


def test_c7_invalid_calendar_date():
    
    csv_file = write_csv("c7.csv", [
        "11010,2026-02-31,Ali,Socks,2,50.0,paid",
        "11011,2026-03-02,Mona,Gloves,2,70.0,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 1
    assert "Warning!! Invalid date for order 11010" in result.stdout
    assert "date: 2026-03-02, orders: 1, revenue: 140.00 EGP, best_seller: Gloves" in result.stdout
    assert "exit code: 1" in result.stdout.lower()


def test_c8_revenue_rounded_to_two_decimals():
    
    csv_file = write_csv("c8.csv", [
        "11010,2026-02-01,Ali,T-shirt,2,210.332,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 0
    assert "date: 2026-02-01, orders: 1, revenue: 420.66 EGP, best_seller: T-shirt" in result.stdout
    assert "exit code: 0" in result.stdout.lower()


def test_c9_non_numeric_unit_price():
    
    csv_file = write_csv("c9.csv", [
        "11010,2026-02-01,Ali,Bag,2,abc,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 1
    assert "Warning!! Invalid unit_price for order 11010" in result.stdout
    assert "exit code: 1" in result.stdout.lower()


def test_c10_best_seller_aggregates_quantity_across_orders():
    
    csv_file = write_csv("c10.csv", [
        "11010,2026-03-02,Ali,Socks,1,50.0,paid",
        "11011,2026-03-02,Mona,Bag,1,140.0,paid",
        "11012,2026-03-02,Mai,Socks,1,50.0,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 0
    assert "date: 2026-03-02, orders: 3, revenue: 240.00 EGP, best_seller: Socks" in result.stdout
    assert "exit code: 0" in result.stdout.lower()

def test_revenue_rounded_to_two_decimals():
    
    csv_file = write_csv("rev_round.csv", [
        "11010,2026-02-01,Ali,T-shirt,1,210.335,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 0
    assert "date: 2026-02-01, orders: 1, revenue: 210.34 EGP, best_seller: T-shirt" in result.stdout
    assert "exit code: 0" in result.stdout.lower()

def test_unit_price_decimal_overflow():
    
    csv_file = write_csv("dec_overflow.csv", [
        "11010,2026-03-02,Ali,Scarf,1,1e999999999,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 1
    assert "Warning!! Invalid unit_price for order 11010" in result.stdout
    assert "exit code: 1" in result.stdout.lower()

def test_file_not_found():
    
    csv_file = "test_orders.csv"
    result = run_module(csv_file)
    assert result.returncode == 1
    assert "Warning!! File not found" in result.stdout
    assert "exit code: 1" in result.stdout.lower()

@pytest.mark.parametrize(
    "customer",
    ["223##", "Mona3", "Ali@Smith", "محمد-احمد", "علي٢", "محمدـعلي"],
)
def test_invalid_customer_name(customer):
    csv_file = write_csv("bad_name.csv", [
        f"11010,2026-03-02,{customer},Scarf,3,100.0,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 1
    assert "Warning!! Invalid customer for order 11010" in result.stdout
    assert "exit code: 1" in result.stdout.lower()
# ---------------------------------------------------------------------------
# Edge Cases E1 – E5
# ---------------------------------------------------------------------------

def test_e1_negative_unit_price():
    
    csv_file = write_csv("e1.csv", [
        "11010,2026-03-02,Mona Ali,socks,1,-50.00,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 1
    assert "Warning!! Invalid unit_price for order 11010" in result.stdout
    assert "exit code: 1" in result.stdout.lower()


def test_e2_arabic_customer_name():
   
    csv_file = write_csv("e2.csv", [
        "11010,2026-03-02,محمد احمد,T-shirt,1,210.332,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 0
    assert "date: 2026-03-02, orders: 1, revenue: 210.33 EGP, best_seller: T-shirt" in result.stdout
    assert "exit code: 0" in result.stdout.lower()


def test_e3_wrong_date_format():
    
    csv_file = write_csv("e3.csv", [
        "11010,23/04/2026,Ali,Scarf,1,100.00,paid",
    ])
    result = run_module(csv_file)
    assert result.returncode == 1
    assert "Warning!! Invalid date for order 11010" in result.stdout
    assert "exit code: 1" in result.stdout.lower()


@pytest.mark.parametrize("include_header", [True, False])
def test_e4_empty_file(include_header):
    
    csv_file = write_csv(f"empty_{include_header}.csv", [], include_header=include_header)
    result = run_module(csv_file)
    assert result.returncode == 1
    assert "Warning!! Empty File provided, no orders to scan" in result.stdout
    assert "exit code: 1" in result.stdout.lower()


@pytest.mark.parametrize("bad_status", ["pa id", "paied"])
def test_e5_misspelled_status(bad_status):
   
    csv_file = write_csv(f"e5_{bad_status.replace(' ', '_')}.csv", [
        f"11010,2026-03-02,Ali,Scarf,1,100.00,{bad_status}",
    ])
    result = run_module(csv_file)
    assert result.returncode == 1
    assert "Warning!! Invalid status for order 11010" in result.stdout
    assert "exit code: 1" in result.stdout.lower()
