SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT country_or_region) AS distinct_countries_or_regions,
    COUNT(score) AS rows_with_score,
    ROUND(AVG(score), 3) AS average_score,
    MIN(score) AS minimum_score,
    MAX(score) AS maximum_score
FROM bi_analytics_db.happiness_2019;
