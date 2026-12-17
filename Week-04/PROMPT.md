## Prompts
1. make_data.py creation: 
    - Prompt-v1: "Create a python script "make_data.py" that creates orders.csv file: 20 to 50 rows, saved as UTF-8, fixed random seed to secure same generation every time, has Arabic and English customer names, and a header row. Include some tricky rows in the data on purpose to include: rows contains customer names in Arabic, others contain a day with only refunded orders, others represents a tie for best seller on same day, a unit price of ab23 and a date written 30/11/2026 · Also  add a flag empty=False to allow generate another orders.csv file with empty rows to test against empty data validation."
    - Mode: Agent
    - Model: Github Copliot
    - Outcome: good but need to include more tricky case : -ve numbers and put tie case products in descending order to check alphapitacclu order in tie cases.

    - Prompt-v2: "looks good, but for the tie case in the generated file, put the products in alphabetical descending order. add a tricky row for negative unit_price/qty and a decimal number for unit_price/qty. regenerate the orders.csv"
    - Mode: Agent
    - Model: Github Copliot
    - Outcome: OK

    - Prompt-v3: "update the python script "make_data.py" to regenrate orders.csv file: 20 to 50 rows, saved as UTF-8 for arabic text, ensure it has fixed random seed to secure same generation every time, has Arabic and English customer names, and a header row. Include some tricky rows in the data on purpose to include: rows contains customer names in Arabic, others contain a day with no paid orders, others represents a tie for best seller on same day, a unit price of ab23 or a negative number and an invalid calender date or date written in different format from the reuqired one· Also  add a flag empty=False to allow generate another orders.csv file with empty rows to test against empty data validation."
    - Mode: Agent
    - Model: Github Copliot
    - Outcome: good but need to include more tricky case : unit prices that summed up with 3 or more decimal points.

    - Prompt-v4: "looks good , I want some unit prices that when summed up gives revenue more than 2 floating points"
    - Model: Github Copliot
    - Outcome: OK 