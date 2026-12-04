# Module Specification

## Description
This modul process orders from a given .csv file.It analyses the orders and conclude for each date: the total number of paid orders, the best selling  product based on its sold quantity and the revenue in egyption currency.

## Input:
- file name: a .csv file with the following columns saved as UTF-8.
- Columns: [order_id : integer number,  
            date : date in format yyyy-mm-dd, 
            customer: name english or arabic, 
            product:  product name, 
            qty: positve integer number > 0, 
            unit_price: positve decimal number > 0, 
            status: {paid or unpaid or refunded or cancelled}]

## Output
- A summary report for each day printed:
    1: The total number of paid orders : integer number.
    2: The revenue in egyption currency: decimal number with 2 floating points.
    3: The best selling item based on the quantity sold: product name.

- Data printed in ascending order based on the date attribute (older first).

- Output format: 
    - Valid row: <date : order_date, orders: total paid orders, revenue: daily calculated revenue, best_seller: product name>
    - Invalid row: <warning message: "Warning!! Invalid {col name} for order {order_id}, {exit code: 1}">
    - Empty file with or without header: <warning message: "Warning!! Empty File provided, no orders to scan, {exit code: 1}">
    - All output goes in stdout
    - Exit code is 0 if all rows valid, 1 otherwise and is printed at the end of the program.

## Rules:
R1. Only rows with "paid" status are counted.
R2. A day with no "paid" orders has 0 orders and 0.00 EGP revenue and no best seller product.
R3. Revenue = Summation of (qty * unit_price) per day, revenue should be decimal number with 2 floating points.
R4. If two products tie for best seller, print the one that comes first alphabetically.
R5. A row with a bad number, date or misspilled/Unknown status, regardless it is paid or not, is not dropped silently: print a warning with its order_id, carry on, and exit with code 1 at the end.
R6. Ignore case for status columns and accept only cases in (paid, unpaid, refunded, cancelled).

## Edge Cases
E1. Row has bad unit_price -> row rejected, print warning stating the order_id, exit_code.
- Example: 11010, 2026-03-02, Mona Ali, socks, 1, -50.0, paid

E2. Row has customer arabic name -> row should be read correctly with no errors.
- Example: 11010, 2026-03-02, محمد احمد, T-shirt, 1, 120.0, paid

E3. Row has different date format -> row rejected, print warning with the order_id, exit_code.
- Example: 11010, 23/04/2026, Ali, scarf, 1, 100.0, paid

E4. input .csv file has 0 rows with or without headers -> file rejected, print message "Warning!! No data is provided, empty file.", exit code.

E5. Row has status "pa id" or "paied" -> row rejected,  print warning with the order_id, exit_code.

## Checks
C1. Input:
      <11010, 2026-03-02, Ali, scarf, 1, 100.0, paid>
      <11011, 2026-03-02, Mona, socks, 2, 90.0, paid>
    -> Output: <date: 2026-03-02, orders: 2, revenue: 280.00 EGP, best_seller: socks> (R1, R3)
               <exit code: 0>

C2. Input:
      <11010, 2026-03-02, Ali, scarf, 1, 100.0, paid>
      <11011, 2026-03-02, Mona, scarf, 2, 80.0, refunded>
    -> Output: 
        <date: 2026-03-02, orders: 1, revenue: 100.00 EGP, best_seller: scarf> (R1)
        <exit code: 0>
        

C3. Input:
      <11010, 2026-03-02, Ali, scarf, 1, 100.0, unpaid>
      <11011, 2026-03-02, Mona, scarf, 2, 80.0, refunded>
    -> Output: 
        <date: 2026-03-02, orders: 0, revenue: 0.00 EGP, best_seller: no product> (R2)
        <exit code: 0>

C4. Input:
      <11010, 2026-03-02, Ali, socks, 2, 50.0, paid>
      <11011, 2026-03-02, Mona, gloves, 2, 240.0, paid>
    -> Output: 
        <date: 2026-03-02, orders: 2, revenue: 580.00 EGP, best_seller: gloves> (R4)
        <exit code: 0>

C5. Input:
      <11010, 2026-03-02, Ali, socks, 2.9, 50.0, paid>
      <11011, 2026-03-02, Mona, gloves, 2, 240.0, paid>
    -> Output: 
        <Warning!! Invalid quantity for order 11010> (R5)
        <date: 2026-03-02, orders: 1, revenue: 480.00 EGP, best_seller: gloves>
        <exit code: 1>

C6. Input:
      <11010, 2026-03-05, Ali, socks, 2, 50.0, paid>
      <11011, 2026-03-02, Mona, gloves, 1, 240.0, paid>
      <11012, 2026-03-05, Mai, scarf, 1, 100.0, paid>
    -> Output: 
        <date: 2026-03-02, orders: 1, revenue: 240.00 EGP, best_seller: gloves>
        <date: 2026-03-05, orders: 2, revenue: 200.00 EGP, best_seller: socks>
        <exit code: 0>

C7. Input:
      <11010, 2026-02-31, Ali, socks, 2, 50.0, paid>
      <11011, 2026-03-02, Mona, gloves, 2, 240.0, paid>
    -> Output: 
        <Warning!! Invalid date for order 11010> (R5)
        <date: 2026-03-02, orders: 1, revenue: 480.00 EGP, best_seller: gloves>
        <exit code: 1>

C8. Input:
      <11010, 2026-02-01, Ali, socks, 2, 50.332, paid>
    -> Output: 
        <date: 2026-02-01, orders: 1, revenue: 100.66 EGP, best_seller: socks> (R3)
        <exit code: 0>

C9. Input:
      <11010, 2026-02-01, Ali, socks, 2, abc, paid>
    -> Output: 
        <Warning!! Invalid unite_price for order 11010> (R5)
        <exit code: 1>
