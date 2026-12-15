SELECT country_or_region, score
FROM bi_analytics_db.happiness_2019
ORDER BY overall_rank, country_or_region
LIMIT 10;
