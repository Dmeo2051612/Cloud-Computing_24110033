#!/usr/bin/env python3
"""Configure Athena and the first dashboard through Metabase's local API."""

import getpass
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


METABASE_URL = os.environ.get("METABASE_URL", "http://127.0.0.1:3000")
SOURCE_NAME = "Athena Learner Lab"
DASHBOARD_NAME = "Tổng quan chỉ số hạnh phúc 2019"


class Metabase:
    def __init__(self):
        self.session = None

    def call(self, method, route, data=None):
        headers = {"Content-Type": "application/json"}
        if self.session:
            headers["X-Metabase-Session"] = self.session
        body = json.dumps(data).encode() if data is not None else None
        request = Request(METABASE_URL + route, body, headers, method=method)
        try:
            with urlopen(request, timeout=90) as response:
                return json.load(response)
        except HTTPError as error:
            detail = ""
            if route not in {"/api/session", "/api/setup"}:
                detail = error.read(1800).decode(errors="replace")
            raise RuntimeError(f"{method} {route}: HTTP {error.code} {detail}") from error

    def saved_items(self, route):
        result = self.call("GET", route)
        return result["data"] if isinstance(result, dict) else result

    def login(self, email, password):
        props = self.call("GET", "/api/session/properties")
        token = props.get("setup-token")
        if token:
            result = self.call("POST", "/api/setup", {
                "token": token,
                "user": {"email": email, "password": password, "first_name": "Minh", "last_name": "Lê Đăng"},
                "prefs": {"site_name": "Self-Hosted BI Platform", "allow_tracking": False},
            })
        else:
            result = self.call("POST", "/api/session", {"username": email, "password": password})
        self.session = result["id"]


def connect_athena(metabase):
    for item in metabase.saved_items("/api/database"):
        if item["name"] == SOURCE_NAME and item["engine"] == "athena":
            return item["id"]

    result = metabase.call("POST", "/api/database", {
        "name": SOURCE_NAME,
        "engine": "athena",
        "details": {
            "region": "us-east-1",
            "workgroup": "primary",
            "catalog": "AwsDataCatalog",
            "dbname": "bi_analytics_db",
            "s3_staging_dir": "s3://bi-athena-results-24110033/metabase/",
        },
        "is_full_sync": False,
    })
    return result["id"]


def configure_dashboard(metabase, database, sql):
    dashboard = next((item for item in metabase.saved_items("/api/dashboard")
                      if item["name"] == DASHBOARD_NAME), None)
    if dashboard is None:
        dashboard = metabase.call("POST", "/api/dashboard", {
            "name": DASHBOARD_NAME,
            "description": "Dữ liệu năm 2019 được truy vấn từ Amazon Athena trên CSV lưu tại Amazon S3.",
        })
    dashboard_id = dashboard["id"]
    dashboard = metabase.call("GET", f"/api/dashboard/{dashboard_id}")
    tiles = list(dashboard["dashcards"])
    questions = {item["name"]: item for item in metabase.saved_items("/api/card")}
    specs = [
        ("Số quốc gia và vùng lãnh thổ", "scalar",
         "SELECT COUNT(*) AS total FROM bi_analytics_db.happiness_2019", {}, 0, 0, 12, 3),
        ("Điểm hạnh phúc trung bình", "scalar",
         "SELECT ROUND(AVG(score), 3) AS average_score FROM bi_analytics_db.happiness_2019", {}, 0, 12, 12, 3),
        ("10 quốc gia và vùng lãnh thổ dẫn đầu", "row", sql,
         {"graph.dimensions": ["country_or_region"], "graph.metrics": ["score"]}, 3, 0, 24, 11),
    ]
    changed = False
    for index, (name, display, query, settings, row, col, width, height) in enumerate(specs):
        question = questions.get(name)
        if question is None:
            question = metabase.call("POST", "/api/card", {
                "name": name,
                "type": "question",
                "display": display,
                "visualization_settings": settings,
                "dataset_query": {"database": database, "type": "native", "native": {"query": query}},
            })
        if not any(tile.get("card_id") == question["id"] for tile in tiles):
            tiles.append({
                "id": -index - 1, "card_id": question["id"], "row": row,
                "col": col, "size_x": width, "size_y": height,
            })
            changed = True
    if changed:
        dashboard = metabase.call("PUT", f"/api/dashboard/{dashboard_id}", {"dashcards": tiles})
    for tile in dashboard["dashcards"]:
        card = tile.get("card") or metabase.call("GET", f"/api/card/{tile['card_id']}")
        result = metabase.call("POST", f"/api/card/{card['id']}/query", {})
        if result["status"] != "completed":
            raise RuntimeError(f"Query failed for {card['name']}: {result.get('error', 'unknown')}")
        print(card["name"], result["data"]["rows"][:1])
    print(f"Dashboard: {METABASE_URL}/dashboard/{dashboard_id}", flush=True)


if __name__ == "__main__":
    client = Metabase()
    email = os.environ.get("MB_ADMIN_EMAIL") or input("Metabase admin email: ").strip()
    password = os.environ.get("MB_ADMIN_PASSWORD") or getpass.getpass("Metabase admin password: ")
    client.login(email, password)
    del password
    database = connect_athena(client)
    sql_path = Path(__file__).resolve().parent.parent / "sql" / "04-dashboard-top-10.sql"
    configure_dashboard(client, database, sql_path.read_text(encoding="utf-8").strip().removesuffix(";"))
