"""
02_clean_and_load.py
Turn the two Victorian Rental Report Excel files into clean, tidy tables
(one row per area + property type + quarter) and load them into SQLite.

Run from the project folder (the one that contains the data/ folder):
    python 02_clean_and_load.py

Inputs  (data/ folder, original file names):
    ...Quarterly_median_rents_by_Local_Government_Area...xlsx
    ...Moving_annual_median_rent_by_suburb_and_town...xlsx
Outputs:
    data/clean/lga_rent.csv
    data/clean/suburb_rent.csv
    vic_rent.db   (tables: lga_rent, suburb_rent)
"""
import glob
import os
import sqlite3

import openpyxl
import pandas as pd

DATA_DIR = "data"
CLEAN_DIR = os.path.join(DATA_DIR, "clean")
DB_PATH = "vic_rent.db"

QUARTER_END = {"Mar": (3, 31), "Jun": (6, 30), "Sep": (9, 30), "Dec": (12, 31)}

# Two place names in the source files are truncated or misspelt; fix them so charts read well.
NAME_FIXES = {"Mornington Penin'a": "Mornington Peninsula", "Wanagaratta": "Wangaratta"}


def find_file(*keywords):
    """Find the one .xlsx file in data/ whose name contains all the keywords.
    Spaces, underscores and dashes in file names are treated the same."""
    matches = []
    for path in glob.glob(os.path.join(DATA_DIR, "*.xlsx")):
        fname = os.path.basename(path)
        if fname.startswith("~$"):  # Excel's temporary lock files
            continue
        norm = fname.lower().replace("_", " ").replace("-", " ")
        if all(k in norm for k in keywords):
            matches.append(path)
    if len(matches) != 1:
        found = sorted(os.listdir(DATA_DIR)) if os.path.isdir(DATA_DIR) else "no data folder"
        raise SystemExit(
            f"Expected exactly one file in data/ containing {keywords}, found {len(matches)}.\n"
            f"Files in data/: {found}"
        )
    return matches[0]


def to_number(v):
    """The files use '-' where a value is suppressed or missing."""
    if v is None or v == "-" or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def parse_workbook(path):
    """Return a tidy DataFrame from one of the Rental Report workbooks."""
    wb = openpyxl.load_workbook(path, data_only=True)
    records = []
    for ws in wb.worksheets:
        property_type = ws.title.strip()
        rows = list(ws.iter_rows(values_only=True))
        quarter_row, measure_row = rows[1], rows[2]

        # Columns that hold data: a quarter label above, 'Count' or 'Median' below.
        columns = []
        for c, (q, m) in enumerate(zip(quarter_row, measure_row)):
            if c >= 2 and q is not None and m in ("Count", "Median"):
                columns.append((c, str(q).strip(), m))

        region = None
        for r in rows[3:]:
            if r[0]:
                region = str(r[0]).strip()
            name = r[1]
            if name is None:
                continue
            name = NAME_FIXES.get(str(name).strip(), str(name).strip())

            # The Metro/Non-metro block repeats the Victoria total; skip the repeat.
            if region == "METRO NON-METRO" and name == "Victoria":
                continue

            # Work out what kind of row this is.
            if name == "Group Total":
                level, area = "region_total", f"{region} (total)"
            elif region == "Table Total":
                level, area = "victoria_total", name
            elif region == "METRO NON-METRO":
                level, area = "metro_split", name
            else:
                level, area = "area", name

            values = {}
            for c, q, m in columns:
                values.setdefault(q, {})[m] = to_number(r[c])
            for q, d in values.items():
                records.append(
                    {
                        "region": region,
                        "area": area,
                        "level": level,
                        "property_type": property_type,
                        "quarter_label": q,
                        "new_lettings": d.get("Count"),
                        "median_weekly_rent": d.get("Median"),
                    }
                )

    df = pd.DataFrame(records)

    # Quarter label such as 'Jun 2026' -> date of the quarter end.
    parts = df["quarter_label"].str.split(" ", expand=True)
    df["year"] = parts[1].astype(int)
    df["quarter_end"] = [
        pd.Timestamp(year=y, month=QUARTER_END[m][0], day=QUARTER_END[m][1]).strftime("%Y-%m-%d")
        for m, y in zip(parts[0], df["year"])
    ]
    df["quarter"] = df["quarter_end"].str[5:7].map({"03": 1, "06": 2, "09": 3, "12": 4})
    df["new_lettings"] = df["new_lettings"].astype("Int64")

    # Each area / property type / quarter should appear exactly once.
    dupes = df.duplicated(["area", "level", "property_type", "quarter_end"]).sum()
    if dupes:
        raise SystemExit(f"Found {dupes} duplicate rows in {os.path.basename(path)}")
    cols = [
        "region", "area", "level", "property_type", "quarter_label",
        "quarter_end", "year", "quarter", "new_lettings", "median_weekly_rent",
    ]
    return df[cols]


def summarise(name, df):
    print(f"\n=== {name} ===")
    print("rows:", len(df))
    print("areas (level='area'):", df.loc[df.level == "area", "area"].nunique())
    print("property types:", sorted(df.property_type.unique()))
    print("quarters:", df.quarter_end.min(), "to", df.quarter_end.max(),
          f"({df.quarter_end.nunique()} quarters)")
    a = df[df.level == "area"]
    print("median missing (suppressed) in area rows:",
          int(a.median_weekly_rent.isna().sum()), "of", len(a),
          f"({a.median_weekly_rent.isna().mean():.1%})")


def main():
    os.makedirs(CLEAN_DIR, exist_ok=True)
    lga_path = find_file("quarterly", "median rent", "local government")
    sub_path = find_file("moving annual", "median rent", "suburb")
    print("LGA file:   ", lga_path)
    print("Suburb file:", sub_path)

    lga = parse_workbook(lga_path)
    sub = parse_workbook(sub_path)

    summarise("lga_rent (quarterly median rent by local government area)", lga)
    summarise("suburb_rent (moving annual median rent by suburb and town)", sub)

    lga.to_csv(os.path.join(CLEAN_DIR, "lga_rent.csv"), index=False)
    sub.to_csv(os.path.join(CLEAN_DIR, "suburb_rent.csv"), index=False)

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    con = sqlite3.connect(DB_PATH)
    lga.to_sql("lga_rent", con, index=False)
    sub.to_sql("suburb_rent", con, index=False)
    con.execute("CREATE INDEX idx_lga ON lga_rent (area, property_type, quarter_end)")
    con.execute("CREATE INDEX idx_sub ON suburb_rent (area, property_type, quarter_end)")
    con.commit()

    # Sanity checks against the original spreadsheet.
    print("\n=== Spot checks (compare with the Excel file) ===")
    q = """SELECT quarter_label, new_lettings, median_weekly_rent FROM lga_rent
           WHERE area='Victoria' AND property_type='All properties'
           AND quarter_label IN ('Jun 1999','Jun 2026') ORDER BY quarter_end"""
    for row in con.execute(q):
        print("Victoria, all properties:", row)
    con.close()
    print("\nDone. Created data/clean/lga_rent.csv, data/clean/suburb_rent.csv and", DB_PATH)


if __name__ == "__main__":
    main()
