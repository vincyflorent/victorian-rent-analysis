"""
03_export_for_tableau.py
Create small, tidy CSV files for Tableau from vic_rent.db.
Run from the project folder:  python 03_export_for_tableau.py
Creates (in tableau/):
  tableau_trend.csv           Victoria / Metro / Non-Metro median rent, every quarter
  tableau_property_type.csv   Victoria rent by property type, every quarter, indexed (Jun 2016 = 100)
  tableau_lga_growth.csv      each council area: rent in 2016, 2021, 2026 and growth
  tableau_suburbs.csv         Melbourne suburbs, Jun 2026, 2 bedroom flat and 3 bedroom house
  tableau_lettings.csv        new lettings in Victoria per calendar year
"""
import os
import sqlite3

import pandas as pd

OUT = "tableau"
os.makedirs(OUT, exist_ok=True)
con = sqlite3.connect("vic_rent.db")

# 1. Trend: Victoria, Metro and Non-Metro, all properties, every quarter
trend = pd.read_sql_query(
    """SELECT quarter_end, year, area, median_weekly_rent, new_lettings
       FROM lga_rent
       WHERE level IN ('victoria_total', 'metro_split') AND property_type = 'All properties'
       ORDER BY quarter_end, area""", con)
trend.to_csv(f"{OUT}/tableau_trend.csv", index=False)

# 2. Property types, indexed to Jun 2016 = 100
pt = pd.read_sql_query(
    """SELECT quarter_end, year, property_type, median_weekly_rent
       FROM lga_rent
       WHERE level = 'victoria_total' AND property_type <> 'All properties'
         AND year >= 2016 AND NOT (year = 2016 AND quarter < 2)
       ORDER BY property_type, quarter_end""", con)
base = pt[pt.quarter_end == "2016-06-30"].set_index("property_type")["median_weekly_rent"]
pt["index_jun2016_100"] = (pt["median_weekly_rent"] / pt["property_type"].map(base) * 100).round(1)
pt = pt[pt.quarter_end >= "2016-06-30"]
pt.to_csv(f"{OUT}/tableau_property_type.csv", index=False)

# 3. Council areas: rent in Jun 2016, 2021, 2026 and growth
r = pd.read_sql_query(
    """SELECT area, region, quarter_label, median_weekly_rent AS rent, new_lettings AS n
       FROM lga_rent
       WHERE level = 'area' AND property_type = 'All properties'
         AND quarter_label IN ('Jun 2016', 'Jun 2021', 'Jun 2026')""", con)
wide = r.pivot(index=["area", "region"], columns="quarter_label", values=["rent", "n"])
wide.columns = [f"{a}_{b[-4:]}" for a, b in wide.columns]
wide = wide.reset_index()
wide["growth_5yr_pct"] = ((wide.rent_2026 - wide.rent_2021) / wide.rent_2021 * 100).round(1)
wide["growth_10yr_pct"] = ((wide.rent_2026 - wide.rent_2016) / wide.rent_2016 * 100).round(1)
wide["enough_data"] = (wide[["n_2016", "n_2021", "n_2026"]].min(axis=1) >= 30)
wide["metro_or_non_metro"] = wide["region"].str.endswith("Metro").map({True: "Metro", False: "Non-metro"})
wide.to_csv(f"{OUT}/tableau_lga_growth.csv", index=False)

# 4. Melbourne suburbs, Jun 2026
sub = pd.read_sql_query(
    """SELECT area AS suburb, region, property_type, median_weekly_rent AS rent, new_lettings,
              (new_lettings >= 30) AS enough_data
       FROM suburb_rent
       WHERE level = 'area' AND quarter_label = 'Jun 2026'
         AND property_type IN ('2 bedroom flat', '3 bedroom house')
         AND region IN ('Inner Melbourne', 'Inner Eastern Melbourne', 'Southern Melbourne',
                        'Outer Western Melbourne', 'North Western Melbourne',
                        'North Eastern Melbourne', 'Outer Eastern Melbourne', 'South Eastern Melbourne')
         AND median_weekly_rent IS NOT NULL
       ORDER BY property_type, rent DESC""", con)
sub["enough_data"] = sub["enough_data"].astype(bool)  # True/False, like the council file
sub.to_csv(f"{OUT}/tableau_suburbs.csv", index=False)

# 5. New lettings per calendar year (full years only)
let = pd.read_sql_query(
    """SELECT year, SUM(new_lettings) AS new_lettings
       FROM lga_rent
       WHERE level = 'victoria_total' AND property_type = 'All properties'
         AND year BETWEEN 2000 AND 2025
       GROUP BY year ORDER BY year""", con)
let.to_csv(f"{OUT}/tableau_lettings.csv", index=False)

for name, df in [("tableau_trend", trend), ("tableau_property_type", pt), ("tableau_lga_growth", wide),
                 ("tableau_suburbs", sub), ("tableau_lettings", let)]:
    print(f"{name}.csv: {len(df)} rows, columns: {list(df.columns)}")
print("\nDone. Files are in the tableau/ folder.")
con.close()
