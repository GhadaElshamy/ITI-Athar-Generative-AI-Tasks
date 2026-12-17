# Critique

## 1. What Copilot got right

| # | What it did well | How I know (test or command, and what it showed) |
|---|---|---|
| R1 | generating the dataset based on rules in spec.md 
| R2 | all test cases and edge cases that only stated in the spec directly passed.

## Problems

### Problem 1: Decimal overflow

| Field | Details |
|---|---|
| Issue | `unit_price = 1e999999999` caused a decimal overflow. |
| Code / commit | `totals.revenue += order.quantity * order.unit_price` (`8cb0a85`) |
| Input | `11010,2026-03-02,Ali,Scarf,1,1e999999999,paid` |
| Expected | `Warning!! Invalid unit_price for order 11010` |
| Actual | A `decimal.Overflow` exception was thrown and terminated the program. |
| How I found it | `test_unit_price_decimal_overflow` failed. |
| Impact | The app terminated unexpectedly. |

### Problem 2: Missing input file

| Field | Details |
|---|---|
| Issue | The input file does not exist. |
| Code / commit | `Path(file_path).open(encoding="utf-8-sig", newline="")` (`8cb0a85`) |
| Input | `test_orders.csv` |
| Expected | `Warning!! File not found` |
| Actual | A `FileNotFoundError` exception was thrown and terminated the program. |
| How I found it | `test_file_not_found` failed. |
| Impact | The app terminated unexpectedly. |

### Problem 3: Invalid customer name

| Field | Details |
|---|---|
| Issue | Customer names with invalid characters were accepted. |
| Code / commit | Customer-name validation was missing (`8cb0a85`). |
| Input | `test_invalid_customer_name` |
| Expected | `Warning!! Invalid customer for order 11010` |
| Actual | The program returned exit code `0`. |
| How I found it | `test_invalid_customer_name` failed. |
| Impact | Invalid customer names could be accepted. |

## Solutions

| # | Change | Why (problem no.) | How I checked it | Commit |
|---|---|---|---|---|
| 1 | Catch decimal overflow while validating a unit price or adding its line total; reject that order with an invalid-unit-price warning. | Resolves Problem 1: an excessively large price must not crash the program. | `test_unit_price_decimal_overflow` passes and checks the warning and exit code 1. | `54eb3f3` |
| 2 | Catch a missing input file and print a warning with exit code 1. | Resolves Problem 2: a missing file must not terminate with an unhandled exception. | `test_file_not_found` passes and checks the stdout warning and exit code. | `54eb3f3` |
| 3 | Validate customer names to allow English and Arabic letters separated by spaces, rejecting digits and special characters. | Resolves Problem 3: invalid customer names must not be accepted. | `test_invalid_customer_name` passes for digit and punctuation examples; Arabic-name tests pass. | `54eb3f3` |


## 3. What I would change in SPEC.md

| add more description for validating customer name to be letters only no special characters nor numbers. 