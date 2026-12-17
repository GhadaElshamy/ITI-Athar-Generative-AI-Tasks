Problem 1:               decimal Overflow exception: unit_price = 1e999999999
Code:                  totals.revenue += order.quantity * order.unit_price (8cb0a85)
Input that showed it:  "11010,2026-03-02,Ali,Scarf,1,1e999999999,paid"
Expected vs got:       "Warning!! Invalid unit_price for order 11010" VS. decimal.Overflow Exception Thrown and terminates. 
How I found it:        test: test_unit_price_decimal_overflow --> failed
Why it matters:        the app terminated unsafely.

Problem 2:             file does not exist
Code:                  with Path(file_path).open(encoding="utf-8-sig", newline="") as csv_file: (8cb0a85)
Input that showed it:  test_orders.csv
Expected vs got:       "Warning!! File not found" VS. File Not Found Exception Thrown and terminates. 
How I found it:        test: test_file_not_found --> failed
Why it matters:        the app terminated unsafely.

Problem 3:             invalid arabic letters for customer name accepted with no problems
Code:                  No validation on the customer name (8cb0a85)
Input that showed it:  test_invalid_customer_name
Expected vs got:       "Warning!! Invalid customer for order 11010" VS. exit code 0. 
How I found it:        test: test_invalid_customer_name --> failed
Why it matters:        can accept fraud customers.

