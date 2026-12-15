CREATE EXTERNAL TABLE IF NOT EXISTS bi_analytics_db.happiness_2019 (
    overall_rank INT,
    country_or_region STRING,
    score DOUBLE,
    gdp_per_capita DOUBLE,
    social_support DOUBLE,
    healthy_life_expectancy DOUBLE,
    freedom_to_make_life_choices DOUBLE,
    generosity DOUBLE,
    perceptions_of_corruption DOUBLE
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
    'separatorChar' = ',',
    'quoteChar' = '"'
)
STORED AS TEXTFILE
LOCATION 's3://bi-datalake-raw-24110033/raw/happiness/2019/'
TBLPROPERTIES ('skip.header.line.count' = '1');
