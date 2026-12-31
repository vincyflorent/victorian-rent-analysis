-- queries.sql: questions about Victorian rents, answered with SQL (SQLite)
-- Tables: lga_rent (council areas, quarterly) and suburb_rent (suburbs/towns, moving annual)
-- level = 'area' for individual places; 'victoria_total', 'metro_split' and 'region_total' for summary rows.
-- Rents are median WEEKLY rents in dollars, not adjusted for inflation.

-- Q1. Median weekly rent for Victoria, Metro and Non-Metro, each June quarter (all properties)
WITH t AS (
    SELECT year,
           MAX(CASE WHEN area = 'Victoria'  THEN median_weekly_rent END) AS victoria,
           MAX(CASE WHEN area = 'Metro'     THEN median_weekly_rent END) AS metro,
           MAX(CASE WHEN area = 'Non-Metro' THEN median_weekly_rent END) AS non_metro
    FROM lga_rent
    WHERE level IN ('victoria_total', 'metro_split')
      AND property_type = 'All properties'
      AND quarter = 2
    GROUP BY year
)
SELECT year, victoria,
       ROUND(100.0 * (victoria - LAG(victoria) OVER (ORDER BY year))
             / LAG(victoria) OVER (ORDER BY year), 1) AS victoria_change_pct,
       metro, non_metro
FROM t
ORDER BY year;

-- Q2. Council areas with the fastest rent growth, Jun 2021 to Jun 2026 (all properties)
-- Only areas with at least 30 new lettings in each of the compared quarters.
WITH r AS (
    SELECT area, region, quarter_label, median_weekly_rent AS rent, new_lettings AS n
    FROM lga_rent
    WHERE level = 'area' AND property_type = 'All properties'
      AND quarter_label IN ('Jun 2016', 'Jun 2021', 'Jun 2026')
),
g AS (
    SELECT a.area, a.region,
           b.rent AS rent_2016, c.rent AS rent_2021, a.rent AS rent_2026,
           ROUND(100.0 * (a.rent - c.rent) / c.rent, 1) AS growth_5yr_pct,
           ROUND(100.0 * (a.rent - b.rent) / b.rent, 1) AS growth_10yr_pct
    FROM r a
    JOIN r c ON c.area = a.area AND c.quarter_label = 'Jun 2021'
    JOIN r b ON b.area = a.area AND b.quarter_label = 'Jun 2016'
    WHERE a.quarter_label = 'Jun 2026'
      AND a.n >= 30 AND b.n >= 30 AND c.n >= 30
)
SELECT area, region, rent_2016, rent_2021, rent_2026, growth_5yr_pct, growth_10yr_pct
FROM g
ORDER BY growth_5yr_pct DESC
LIMIT 10;

-- Q3. Council areas with the slowest rent growth, Jun 2021 to Jun 2026 (same rules as Q2)
WITH r AS (
    SELECT area, region, quarter_label, median_weekly_rent AS rent, new_lettings AS n
    FROM lga_rent
    WHERE level = 'area' AND property_type = 'All properties'
      AND quarter_label IN ('Jun 2016', 'Jun 2021', 'Jun 2026')
),
g AS (
    SELECT a.area, a.region,
           b.rent AS rent_2016, c.rent AS rent_2021, a.rent AS rent_2026,
           ROUND(100.0 * (a.rent - c.rent) / c.rent, 1) AS growth_5yr_pct,
           ROUND(100.0 * (a.rent - b.rent) / b.rent, 1) AS growth_10yr_pct
    FROM r a
    JOIN r c ON c.area = a.area AND c.quarter_label = 'Jun 2021'
    JOIN r b ON b.area = a.area AND b.quarter_label = 'Jun 2016'
    WHERE a.quarter_label = 'Jun 2026'
      AND a.n >= 30 AND b.n >= 30 AND c.n >= 30
)
SELECT area, region, rent_2016, rent_2021, rent_2026, growth_5yr_pct, growth_10yr_pct
FROM g
ORDER BY growth_5yr_pct ASC
LIMIT 10;

-- Q4. The 10 most and 10 least expensive council areas, Jun 2026 (all properties, 30+ lettings)
SELECT * FROM (
    SELECT 'Most expensive' AS group_name, area, region, median_weekly_rent AS rent, new_lettings
    FROM lga_rent
    WHERE level = 'area' AND property_type = 'All properties'
      AND quarter_label = 'Jun 2026' AND new_lettings >= 30
    ORDER BY median_weekly_rent DESC, area
    LIMIT 10
)
UNION ALL
SELECT * FROM (
    SELECT 'Least expensive' AS group_name, area, region, median_weekly_rent AS rent, new_lettings
    FROM lga_rent
    WHERE level = 'area' AND property_type = 'All properties'
      AND quarter_label = 'Jun 2026' AND new_lettings >= 30
    ORDER BY median_weekly_rent ASC, area
    LIMIT 10
);

-- Q5. Victoria-wide rent by property type: Jun 2016, 2021 and 2026, with growth
SELECT property_type,
       MAX(CASE WHEN quarter_label = 'Jun 2016' THEN median_weekly_rent END) AS rent_2016,
       MAX(CASE WHEN quarter_label = 'Jun 2021' THEN median_weekly_rent END) AS rent_2021,
       MAX(CASE WHEN quarter_label = 'Jun 2026' THEN median_weekly_rent END) AS rent_2026,
       ROUND(100.0 * (MAX(CASE WHEN quarter_label = 'Jun 2026' THEN median_weekly_rent END)
                    - MAX(CASE WHEN quarter_label = 'Jun 2021' THEN median_weekly_rent END))
             / MAX(CASE WHEN quarter_label = 'Jun 2021' THEN median_weekly_rent END), 1) AS growth_5yr_pct,
       ROUND(100.0 * (MAX(CASE WHEN quarter_label = 'Jun 2026' THEN median_weekly_rent END)
                    - MAX(CASE WHEN quarter_label = 'Jun 2016' THEN median_weekly_rent END))
             / MAX(CASE WHEN quarter_label = 'Jun 2016' THEN median_weekly_rent END), 1) AS growth_10yr_pct
FROM lga_rent
WHERE level = 'victoria_total'
  AND quarter_label IN ('Jun 2016', 'Jun 2021', 'Jun 2026')
GROUP BY property_type
ORDER BY property_type;

-- Q6. New lettings in Victoria per calendar year (all properties), full years only
SELECT year, SUM(new_lettings) AS new_lettings
FROM lga_rent
WHERE level = 'victoria_total' AND property_type = 'All properties'
  AND year BETWEEN 2000 AND 2025
GROUP BY year
ORDER BY year;

-- Q7. Melbourne suburbs: the 10 most and 10 least expensive for a 2 bedroom flat, Jun 2026
-- (moving annual median; Melbourne regions only; at least 30 lettings in the year)
SELECT * FROM (
    SELECT 'Most expensive' AS group_name, area AS suburb, region, median_weekly_rent AS rent, new_lettings
    FROM suburb_rent
    WHERE level = 'area' AND property_type = '2 bedroom flat' AND quarter_label = 'Jun 2026'
      AND new_lettings >= 30
      AND region IN ('Inner Melbourne', 'Inner Eastern Melbourne', 'Southern Melbourne',
                     'Outer Western Melbourne', 'North Western Melbourne',
                     'North Eastern Melbourne', 'Outer Eastern Melbourne', 'South Eastern Melbourne')
    ORDER BY median_weekly_rent DESC, area
    LIMIT 10
)
UNION ALL
SELECT * FROM (
    SELECT 'Least expensive' AS group_name, area AS suburb, region, median_weekly_rent AS rent, new_lettings
    FROM suburb_rent
    WHERE level = 'area' AND property_type = '2 bedroom flat' AND quarter_label = 'Jun 2026'
      AND new_lettings >= 30
      AND region IN ('Inner Melbourne', 'Inner Eastern Melbourne', 'Southern Melbourne',
                     'Outer Western Melbourne', 'North Western Melbourne',
                     'North Eastern Melbourne', 'Outer Eastern Melbourne', 'South Eastern Melbourne')
    ORDER BY median_weekly_rent ASC, area
    LIMIT 10
);

-- Q8. Regions of Victoria: all-properties rent, Jun 2016 vs Jun 2026 (moving annual median)
WITH r AS (
    SELECT region, quarter_label, median_weekly_rent AS rent
    FROM suburb_rent
    WHERE level = 'region_total' AND property_type = 'All properties'
      AND quarter_label IN ('Jun 2016', 'Jun 2026')
)
SELECT a.region, b.rent AS rent_2016, a.rent AS rent_2026,
       ROUND(100.0 * (a.rent - b.rent) / b.rent, 1) AS growth_10yr_pct
FROM r a
JOIN r b ON b.region = a.region AND b.quarter_label = 'Jun 2016'
WHERE a.quarter_label = 'Jun 2026'
ORDER BY growth_10yr_pct DESC;
