"""Run every query in queries.sql against vic_rent.db and print the results.
Run from the project folder:  python run_queries.py
To run only some questions:   python run_queries.py 2 5
"""
import re
import sqlite3
import sys

import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)
pd.set_option("display.max_rows", 100)

with open("queries.sql") as f:
    text = f.read()

# Each question starts with a comment line like "-- Q3. ..."
parts = re.split(r"(?m)^-- (Q\d+)\. ", text)
questions = {}
for i in range(1, len(parts), 2):
    number = int(parts[i][1:])
    body = parts[i + 1]
    title, _, sql = body.partition("\n")
    questions[number] = (title.strip(), sql.strip())

wanted = [int(a) for a in sys.argv[1:]] or sorted(questions)
con = sqlite3.connect("vic_rent.db")
for n in wanted:
    title, sql = questions[n]
    print(f"\n===== Q{n}. {title} =====")
    print(pd.read_sql_query(sql, con).to_string(index=False))
con.close()
