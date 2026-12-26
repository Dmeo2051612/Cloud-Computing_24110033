"""Deploy two Metabase dashboards and verify read-only viewer access."""

from datetime import datetime
import getpass
import json
import os
from pathlib import Path
from runpy import run_path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

week2 = Path(__file__).resolve().parents[2] / "Week 2/deploy/configure-metabase.py"
api = run_path(str(week2))
Metabase = api["Metabase"]
METABASE_URL = api["METABASE_URL"]
SOURCE_NAME = api["SOURCE_NAME"]


COLLECTION = "Báo cáo BI — Happiness 2019"
VIEWERS = "BI Viewers"
TABLE = "bi_analytics_db.happiness_2019"
FIRST_DASHBOARD = "Tổng quan chỉ số hạnh phúc 2019"
DASHBOARDS = [
    ("2019 — Xếp hạng cuối và khoảng cách điểm", [
        ("10 quốc gia và vùng lãnh thổ có điểm thấp nhất", "row",
         f"""SELECT country_or_region, score FROM {TABLE}
             WHERE score IS NOT NULL ORDER BY score ASC, country_or_region ASC LIMIT 10""",
         {"graph.dimensions": ["country_or_region"], "graph.metrics": ["score"]}, 10),
        ("Chênh lệch điểm cao nhất và thấp nhất", "scalar",
         f"SELECT ROUND(MAX(score) - MIN(score), 3) AS score_gap FROM {TABLE}", {}, 1),
    ]),
    ("2019 — Kinh tế và hỗ trợ xã hội", [
        ("Điểm trung bình theo mức GDP và hỗ trợ xã hội", "table",
         f"""WITH benchmark AS (
               SELECT AVG(gdp_per_capita) AS avg_gdp, AVG(social_support) AS avg_support
               FROM {TABLE}
             ), segments AS (
               SELECT CASE WHEN gdp_per_capita >= avg_gdp THEN 'At or above avg' ELSE 'Below avg' END AS gdp_band,
                      CASE WHEN social_support >= avg_support THEN 'At or above avg' ELSE 'Below avg' END AS support_band,
                      score
               FROM {TABLE} CROSS JOIN benchmark
               WHERE gdp_per_capita IS NOT NULL AND social_support IS NOT NULL AND score IS NOT NULL
             )
             SELECT gdp_band, support_band, COUNT(*) AS countries_or_regions,
                    ROUND(AVG(score), 3) AS avg_score
             FROM segments GROUP BY gdp_band, support_band ORDER BY avg_score DESC""", {}, 4),
        ("GDP và điểm hạnh phúc theo quốc gia", "scatter",
         f"""SELECT gdp_per_capita, score, country_or_region FROM {TABLE}
             WHERE gdp_per_capita IS NOT NULL AND score IS NOT NULL ORDER BY overall_rank""",
         {"graph.dimensions": ["gdp_per_capita"], "graph.metrics": ["score"]}, 156),
    ]),
]


def named(client, route, name):
    return next((item for item in client.saved_items(route) if item["name"] == name), None)


def native(database, sql):
    return {"database": database, "type": "native", "native": {"query": sql}}


def configure_dashboard(client, database, collection, name, specs):
    dashboard = named(client, "/api/dashboard", name)
    if not dashboard:
        dashboard = client.call("POST", "/api/dashboard", {
            "name": name, "description": "Dữ liệu năm 2019 từ Athena và Amazon S3.",
            "collection_id": collection,
        })
    route = f"/api/dashboard/{dashboard['id']}"
    tiles = client.call("GET", route)["dashcards"]
    for index, (title, chart, sql, settings, _) in enumerate(specs):
        payload = {
            "name": title, "type": "question", "display": chart, "collection_id": collection,
            "visualization_settings": settings, "dataset_query": native(database, sql),
        }
        card = named(client, "/api/card", title)
        if card:
            card = client.call("PUT", f"/api/card/{card['id']}", payload)
        else:
            card = client.call("POST", "/api/card", payload)
        if not any(tile["card_id"] == card["id"] for tile in tiles):
            width = 18 if chart == "row" else 6 if chart == "scalar" else 12
            tiles.append({
                "id": -(index + 1), "card_id": card["id"], "row": 0,
                "col": 0 if index == 0 else 24 - width, "size_x": width, "size_y": 10,
            })
    return client.call("PUT", route, {"collection_id": collection, "dashcards": tiles})


def configure_permissions(client, collection, database):
    groups = client.saved_items("/api/permissions/group")
    all_users = next(group for group in groups if group["name"] == "All Users")
    group = next((group for group in groups if group["name"] == VIEWERS), None)
    if not group:
        group = client.call("POST", "/api/permissions/group", {"name": VIEWERS})
    collection, all_users_id, group_id = map(str, (collection, all_users["id"], group["id"]))
    graph = client.call("GET", "/api/collection/graph")
    before = json.dumps(graph["groups"], sort_keys=True)
    graph["groups"].setdefault(all_users_id, {})[collection] = "none"
    graph["groups"].setdefault(group_id, {})[collection] = "read"
    if json.dumps(graph["groups"], sort_keys=True) != before:
        client.call("PUT", "/api/collection/graph", graph)

    graph = client.call("GET", "/api/permissions/graph")
    before = json.dumps(graph["groups"], sort_keys=True)
    for target in (all_users_id, group_id):
        data_permissions = graph["groups"].setdefault(target, {}).setdefault(str(database), {})
        data_permissions["create-queries"] = "no"
    if json.dumps(graph["groups"], sort_keys=True) != before:
        client.call("PUT", "/api/permissions/graph", graph)
    return group["id"]


def create_or_find_viewer(admin, group, email, password):
    users = admin.saved_items("/api/user")
    viewer = next((user for user in users if user["email"] == email), None)
    if viewer is None:
        viewer = admin.call("POST", "/api/user", {
            "email": email, "first_name": "BI", "last_name": "Viewer",
            "password": password,
            "send_invite": False,
        })
    if viewer["is_superuser"]:
        raise RuntimeError("Expected an ordinary viewer account")
    memberships = admin.call("GET", "/api/permissions/membership")
    user_groups = memberships.get(str(viewer["id"]), [])
    if not any(item["group_id"] == group for item in user_groups):
        admin.call("POST", "/api/permissions/membership", {"user_id": viewer["id"], "group_id": group})


def expect_denied(method, path, accepted_codes, session=None, body=None):
    headers = {"Content-Type": "application/json"}
    if session:
        headers["X-Metabase-Session"] = session
    try:
        request = Request(
            METABASE_URL + path, headers=headers, method=method,
            data=None if body is None else json.dumps(body).encode(),
        )
        with urlopen(request, timeout=30) as response:
            if method == "POST" and path == "/api/dataset" and response.status == 202:
                payload = json.load(response)
                status = payload.get("status")
                error_type = payload.get("error_type")
                error = str(payload.get("error", ""))
                if status == "failed" and (
                    error_type == "missing-required-permissions" or "permission" in error.lower()
                    or "not allowed" in error.lower()
                ):
                    return {"http": 202, "status": status, "error_type": error_type, "error": error}
                raise RuntimeError(
                    f"Unexpected native-query outcome: status={status!r}, "
                    f"error_type={error_type!r}, error={error[:200]!r}"
                )
            raise RuntimeError(f"{method} {path} was unexpectedly allowed (HTTP {response.status})")
    except HTTPError as error:
        if error.code not in accepted_codes:
            raise
        return error.code


def verify(viewer, dashboards, database):
    report = {"dashboard_checks": []}
    expected_counts = [dict(), *[{title: count for title, _, _, _, count in specs}
                                  for _, specs in DASHBOARDS]]
    for dashboard, expected in zip(dashboards, expected_counts):
        path = f"/api/dashboard/{dashboard['id']}"
        document = viewer.call("GET", path)
        if document.get("can_write") is not False:
            raise RuntimeError(f"Viewer must be read-only on {path}")
        cards = []
        for tile in document["dashcards"]:
            card = tile["card"]
            response = viewer.call("POST", f"/api/card/{card['id']}/query", {})
            rows = response["data"]["rows"]
            if response["status"] != "completed" or not rows:
                raise RuntimeError(f"No completed result for {card['name']}")
            if expected and len(rows) != expected[card["name"]]:
                raise RuntimeError(f"Unexpected row count for {card['name']}")
            cards.append({"name": card["name"], "row_count": len(rows), "first_row": rows[0]})
        if len(cards) != (len(expected) or 3):
            raise RuntimeError(f"Unexpected number of cards for {path}")
        report["dashboard_checks"].append({
            "id": dashboard["id"], "name": dashboard["name"], "can_write": False, "cards": cards,
        })
    path = f"/api/dashboard/{dashboards[0]['id']}"
    report["anonymous_read_http"] = expect_denied("GET", path, {401})
    report["viewer_edit_http"] = expect_denied(
        "PUT", path, {403}, viewer.session, {"name": dashboards[0]["name"]},
    )
    report["viewer_admin_http"] = expect_denied("GET", "/api/permissions/graph", {403}, viewer.session)
    report["viewer_native_sql"] = expect_denied(
        "POST", "/api/dataset", {403}, viewer.session,
        native(database, f"SELECT COUNT(*) FROM {TABLE} WHERE score > 6.125"),
    )
    return report


def main():
    admin = Metabase()
    admin.login(os.environ["MB_ADMIN_EMAIL"],
                os.environ.get("MB_ADMIN_PASSWORD") or getpass.getpass("Metabase admin password: "))
    viewer_email = os.environ["MB_VIEWER_EMAIL"]
    viewer_password = os.environ.get("MB_VIEWER_PASSWORD") or getpass.getpass("Viewer password: ")
    database = named(admin, "/api/database", SOURCE_NAME)["id"]
    collection = named(admin, "/api/collection", COLLECTION)
    if not collection:
        collection = admin.call("POST", "/api/collection", {"name": COLLECTION})
    collection_id = collection["id"]
    first = named(admin, "/api/dashboard", FIRST_DASHBOARD)
    first_route = f"/api/dashboard/{first['id']}"
    for tile in admin.call("GET", first_route)["dashcards"]:
        admin.call("PUT", f"/api/card/{tile['card_id']}", {"collection_id": collection_id})
    first = admin.call("PUT", first_route, {"collection_id": collection_id})
    dashboards = [first, *(configure_dashboard(admin, database, collection_id, name, specs)
                           for name, specs in DASHBOARDS)]
    group = configure_permissions(admin, collection_id, database)
    create_or_find_viewer(admin, group, viewer_email, viewer_password)
    viewer = Metabase()
    viewer.login(viewer_email, viewer_password)
    report = verify(viewer, dashboards, database)
    report.update({"viewer_group": VIEWERS, "collection_id": collection_id,
                   "tested_at": datetime.now().astimezone().isoformat(timespec="seconds")})
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
