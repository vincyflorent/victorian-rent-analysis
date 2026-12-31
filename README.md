# Victorian rents, 1999-2026

An analysis of how median weekly rents have changed across Victoria, using the Victorian Government's Rental Report data to June 2026. I cleaned the Excel files with Python, answered the questions with SQL (SQLite), and built a dashboard in Tableau Public.

**Live dashboard:** https://public.tableau.com/views/Victorianrents1999-2026/Dashboard1

![Dashboard](dashboard.png)

## Questions

1. How have median rents changed in Victoria, and how do Metro and Non-Metro compare?
2. Which council areas saw the fastest and slowest rent growth?
3. How do flats and houses compare?
4. Which Melbourne suburbs are the most and least expensive for a 2-bedroom flat?
5. How has the number of new lettings changed over time?

## Key findings

- Victoria's median weekly rent rose from $160 (June 1999) to $560 (June 2026). In June 2026 Metro was $585 and Non-Metro was $490.
- Rents were flat from 2019 to 2021 ($400, $390, $390 in the June quarters). They then rose 7.7%, 14.3% and 10.4% in the years to June 2022, 2023 and 2024, before slowing to 3.8% in 2025 and 1.8% in 2026.
- Over the ten years to June 2026, all six property types rose between 45% and 64%. The 1-bedroom flat was the only type to fall below its June 2016 level (to an index of 93.9 in June 2021).
- Across the 69 council areas with enough data, median ten-year rent growth was 59.5% in Metro areas (31 areas) and 79.1% in Non-metro areas (38 areas). Non-metro areas started from lower rents: Non-Metro rent was 74% of Metro in June 2016 and 84% in June 2026.
- Five-year growth figures depend on the starting point. June 2021 was during the pandemic, and the City of Melbourne's median fell from $480 in 2016 to $360 in 2021, so its 88.9% five-year growth (to $680) partly reflects a recovery. Its ten-year growth is 41.7%.
- For a 2-bedroom flat, the most expensive Melbourne suburbs are in inner Melbourne (Docklands, $800). Among suburbs with at least 30 lettings, the least expensive are in outer western, north-western, north-eastern and south-eastern Melbourne (for example Melton, $375).
- New lettings in Victoria peaked in 2021 (227,793) and were lower in 2023 (199,631).

These describe the data. They do not explain why rents changed.

## What is in this repository

| File | Contents |
|---|---|
| `02_clean_and_load.py` | Reads the two Excel files, reshapes them into tidy tables and loads them into SQLite |
| `queries.sql` | The eight SQL questions |
| `run_queries.py` | Runs the queries and prints the results |
| `03_export_for_tableau.py` | Creates the small CSV files used in Tableau |
| `tableau/` | The five CSV files behind the dashboard |
| `data/` | The two original Excel files from the Rental Report |
| `dashboard.png` | Screenshot of the dashboard |

## Method

1. **Data.** Two files from the Rental Report, June quarter 2026: quarterly median rents by local government area (79 areas, June 1999 to June 2026, 109 quarters) and moving annual median rents by suburb and town (146 areas, March 2000 to June 2026, 106 quarters). Both have separate sheets for six property types plus "All properties", and give the median weekly rent and the number of new lettings.
2. **Cleaning.** The sheets have three header rows, merged cells and region names that appear only on the first row of each group. The script reshapes them into one row per area, property type and quarter. It converts "-" to missing values, flags region totals, the Victoria total and the Metro and Non-Metro rows so they are not mixed in with individual areas, and checks that no area, property type and quarter appears twice. Two place names in the source were truncated or misspelt ("Mornington Penin'a" and "Wanagaratta") and were corrected.
3. **SQL.** Window functions (LAG) for year-on-year change, common table expressions and self-joins for growth between quarters, and conditional aggregation for pivoting.
4. **Dashboard.** Four charts in Tableau Public: the rent trend, a rent index by property type (June 2016 = 100), a dot plot of ten-year growth by council area, and the most expensive suburbs.

## How to reproduce

1. Put the two Excel files in the `data/` folder (they are included here).
2. Install the libraries: `pip install pandas openpyxl`.
3. Run `python 02_clean_and_load.py`, then `python run_queries.py`, then `python 03_export_for_tableau.py`.

## Limitations

- Rents are nominal. They are not adjusted for inflation.
- Medians are shown only where there were enough lettings. The files show "-" for the rest, and in this data a median appears only when there were at least 5 lettings, so I treat the dashes as suppressed values. Small council areas and less common property types have many gaps (for example, 36% of 3-bedroom flat values are missing).
- The "30 or more lettings" cut-off I use for rankings and growth comparisons is my own choice, to avoid noisy figures from small samples. Ten of the 79 council areas are excluded from the growth comparison for this reason.
- The Rental Report uses rental bond data. It covers new leases in the private market and does not include existing tenancies.
- The suburb file uses moving annual medians (smoothed over a year), and the council file uses quarterly medians, so the two are not directly comparable.
- Individual quarters are noisy, because medians move in whole-dollar steps. I compare June quarters and ten-year changes instead.
- This is descriptive only. The charts show what happened, not why.

## Data source and licence

Source: Victorian Department of Families, Fairness and Housing, *Rental Report*, June quarter 2026 (quarterly median rents by local government area, and moving annual median rent by suburb and town), downloaded on 30 December 2026. Licensed under Creative Commons Attribution 3.0 Australia (CC BY 3.0 AU). I have cleaned and summarised the data. The Department does not endorse this analysis.
