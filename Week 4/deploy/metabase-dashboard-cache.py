"""Enable Athena JDBC result reuse, and regression-test saved Metabase dashboards."""

from datetime import datetime, timezone
import getpass
import json
import os
from pathlib import Path
from runpy import run_path

api = run_path(str(Path(__file__).resolve().parents[2] / "Week 2/deploy/configure-metabase.py"))
Metabase = api["Metabase"]
SOURCE_NAME = api["SOURCE_NAME"]
TITLE = "Số quốc gia và vùng lãnh thổ"


def time_utc():
    return datetime.now(timezone.utc).isoformat()


def login(prefix):
    client = Metabase()
    email = os.environ[f"MB_{prefix}_EMAIL"]
    password = os.environ.get(f"MB_{prefix}_PASSWORD") or getpass.getpass(f"{prefix} password: ")
    client.login(email, password)
    return client


def set_reuse(admin, database_id, enabled):
    route = f"/api/database/{database_id}"
    database = admin.call("GET", route)
    details = database["details"].copy()
    managed = {"enableresultreusebyage", "maxresultreuseageinminutes"}
    options = [
        option.strip() for option in (details.get("additional-options") or "").split(";")
        if option.strip() and option.split("=", 1)[0].strip().lower() not in managed
    ]
    options.extend((f"EnableResultReuseByAge={'TRUE' if enabled else 'FALSE'}",
                    "MaxResultReuseAgeInMinutes=15"))
    details.update({"include-user-id-and-hash": False, "additional-options": ";".join(options) + ";"})
    admin.call("PUT", route, {"details": details})


def query(viewer, card_id):
    result = viewer.call("POST", f"/api/card/{card_id}/query", {"ignore_cache": True})
    if result["status"] != "completed" or not result["data"]["rows"]:
        raise RuntimeError(f"Saved card {card_id} query failed")
    return result["data"]["rows"]


def main():
    admin, viewer = login("ADMIN"), login("VIEWER")
    database = next(item for item in admin.saved_items("/api/database") if item["name"] == SOURCE_NAME)
    dashboard = viewer.call("GET", "/api/dashboard/1")
    tile = next(item for item in dashboard["dashcards"] if item["card"]["name"] == TITLE)
    target_id = tile["card"]["id"]

    set_reuse(admin, database["id"], False)
    try:
        fresh_start = time_utc()
        fresh = query(viewer, target_id)
        fresh_end = time_utc()
    finally:
        set_reuse(admin, database["id"], True)
    reused_start = time_utc()
    reused = query(viewer, target_id)
    repeated = query(viewer, target_id)
    reused_end = time_utc()
    if fresh != reused or fresh != repeated or fresh != [[156]]:
        raise RuntimeError("Expected the same number of countries in all runs")

    dashboards = []
    for dashboard_id in (1, 2, 3):
        current = viewer.call("GET", f"/api/dashboard/{dashboard_id}")
        if current.get("can_write") is not False:
            raise RuntimeError("Viewer unexpectedly has write access")
        checks = [{"id": tile["card"]["id"], "name": tile["card"]["name"],
                   "rows": len(query(viewer, tile["card"]["id"]))}
                  for tile in current["dashcards"]]
        dashboards.append({"id": dashboard_id, "name": current["name"], "can_write": False, "cards": checks})
    if [len(board["cards"]) for board in dashboards] != [3, 2, 2]:
        raise RuntimeError("Expected three Metabase dashboards with seven saved cards")
    print(json.dumps({"card": TITLE, "card_id": target_id, "baseline": {"from": fresh_start, "to": fresh_end},
                      "reuse_enabled": {"from": reused_start, "to": reused_end}, "result": fresh,
                      "jdbc_options": "EnableResultReuseByAge=TRUE;MaxResultReuseAgeInMinutes=15;",
                      "include_user_id_and_hash": False, "dashboards": dashboards},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
