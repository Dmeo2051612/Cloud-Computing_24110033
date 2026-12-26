"""Compare fresh and reused Athena results for the same reporting query."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from time import monotonic, sleep

import boto3

REGION = "us-east-1"
DATABASE = "bi_analytics_db"
CATALOG = "AwsDataCatalog"
WORKGROUP = "primary"


def invoke(athena, query, target, reuse):
    start = monotonic()
    parameters = {
        "QueryString": query,
        "QueryExecutionContext": {"Database": DATABASE, "Catalog": CATALOG},
        "WorkGroup": WORKGROUP,
        "ResultReuseConfiguration": {
            "ResultReuseByAgeConfiguration": {"Enabled": reuse, "MaxAgeInMinutes": 15},
        },
    }
    if target:
        parameters["ResultConfiguration"] = {"OutputLocation": target}
    identifier = athena.start_query_execution(**parameters)["QueryExecutionId"]
    for _ in range(100):
        execution = athena.get_query_execution(QueryExecutionId=identifier)["QueryExecution"]
        state = execution["Status"]["State"]
        if state == "SUCCEEDED":
            break
        if state in {"FAILED", "CANCELLED"}:
            raise RuntimeError(execution["Status"].get("StateChangeReason", state))
        sleep(0.3)
    else:
        athena.stop_query_execution(QueryExecutionId=identifier)
        raise TimeoutError(f"Athena query {identifier} timed out")
    end = monotonic()
    stats = execution["Statistics"]
    data = athena.get_query_results(QueryExecutionId=identifier)["ResultSet"]["Rows"]
    return {
        "id": identifier, "state": state, "reuse_requested": reuse,
        "reused_previous_result": stats.get("ResultReuseInformation", {}).get("ReusedPreviousResult", False),
        "data_scanned_bytes": stats.get("DataScannedInBytes"),
        "engine_ms": stats.get("EngineExecutionTimeInMillis"),
        "athena_total_ms": stats.get("TotalExecutionTimeInMillis"),
        "client_elapsed_ms": round((end - start) * 1_000),
        "submitted_at": execution["Status"]["SubmissionDateTime"],
        "finished_at": execution["Status"]["CompletionDateTime"],
        "s3_output": execution["ResultConfiguration"]["OutputLocation"],
        "rows": [[cell.get("VarCharValue") for cell in row["Data"]] for row in data],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--s3-results", default="s3://bi-athena-results-24110033/week4-cache/")
    args = parser.parse_args()
    athena = boto3.client("athena", region_name=REGION)
    sts = boto3.client("sts", region_name=REGION)
    account = sts.get_caller_identity()["Account"]
    config = athena.get_work_group(WorkGroup=WORKGROUP)["WorkGroup"]["Configuration"]
    output = None if config.get("EnforceWorkGroupConfiguration") else args.s3_results
    query = (
        "SELECT COUNT(*) AS countries_or_regions, ROUND(AVG(score), 3) AS avg_score, "
        "ROUND(MAX(score) - MIN(score), 3) AS score_span "
        "FROM bi_analytics_db.happiness_2019"
    )
    fresh = invoke(athena, query, output, False)
    cached = invoke(athena, query, output, True)
    evidence = {"account": account, "region": REGION, "workgroup": WORKGROUP,
                "catalog": CATALOG, "database": DATABASE, "sql": query,
                "configured_reuse_max_minutes": 15, "fresh": fresh, "cached": cached,
                "collected_at": datetime.now(timezone.utc)}
    args.output.write_text(json.dumps(evidence, indent=2, default=str) + "\n", encoding="utf-8")
    if fresh["reused_previous_result"] or not cached["reused_previous_result"]:
        raise RuntimeError("Expected a fresh baseline followed by a cache hit")
    if not fresh["data_scanned_bytes"] or cached["data_scanned_bytes"] != 0 or fresh["rows"] != cached["rows"]:
        raise RuntimeError("Expected identical rows and zero scan on the cache hit")
    print(json.dumps(evidence, indent=2, default=str))


if __name__ == "__main__":
    main()
