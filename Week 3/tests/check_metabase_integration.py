"""Smoke-test the deployed dashboard from the Metabase host."""

import getpass
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ORIGIN = "http://127.0.0.1:3000"
DASHBOARD = 1


def request(path, *, session=None, payload=None):
    headers = {"Content-Type": "application/json"}
    if session:
        headers["X-Metabase-Session"] = session
    data = json.dumps(payload).encode() if payload is not None else None
    with urlopen(Request(ORIGIN + path, data=data, headers=headers), timeout=65) as response:
        return json.load(response)


def check(condition, failure):
    if not condition:
        raise RuntimeError(failure)


def main():
    check(request("/api/health")["status"] == "ok", "Metabase health check failed")
    print("Metabase health: ok", flush=True)
    try:
        request(f"/api/dashboard/{DASHBOARD}")
    except HTTPError as error:
        check(error.code in (401, 403), f"Unexpected anonymous response: {error.code}")
        print(f"Anonymous dashboard request: HTTP {error.code}", flush=True)
    else:
        raise RuntimeError("Dashboard API allowed anonymous access")

    user = os.environ.get("MB_ADMIN_EMAIL") or input("Metabase login: ").strip()
    password = os.environ.get("MB_ADMIN_PASSWORD") or getpass.getpass("Metabase password: ")
    session = request("/api/session", payload={"username": user, "password": password})["id"]
    dashboard = request(f"/api/dashboard/{DASHBOARD}", session=session)
    cards = {}
    for tile in dashboard["dashcards"]:
        card = tile.get("card") or request(f"/api/card/{tile['card_id']}", session=session)
        result = request(f"/api/card/{card['id']}/query", session=session, payload={})
        check(result["status"] == "completed", f"Card failed: {card['name']}")
        cards[card["name"]] = result["data"]["rows"]

    check(len(cards) == 3, f"Expected three cards, got {len(cards)}")
    for name, rows in cards.items():
        if len(rows) == 10:
            check(rows[0][0] == "Finland" and abs(rows[0][1] - 7.769) < 0.001, "Unexpected Top 10")
        else:
            check(rows in ([[156]], [[5.407]]), f"Unexpected KPI result for {name}")
        print(f"{name}: {len(rows)} row(s), first result {rows[0]}", flush=True)
    check([[156]] in cards.values() and [[5.407]] in cards.values(), "Missing expected KPIs")


if __name__ == "__main__":
    main()
