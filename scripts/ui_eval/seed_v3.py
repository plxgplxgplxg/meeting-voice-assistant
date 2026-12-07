"""Seed the data the v3 UI cases (docs/05-testing/new-eval, sheet "UI UX mới") need.

Creates dedicated users with exact meeting counts (0, 1, 20, 21, 57), a user with a 255-character
title, and an FX-01 meeting (Have A Sip 117 transcript, summary, three action items) for the PRO
fixture user created by ``scripts/ui_autotest_seed.py``. Writes ``/tmp/mva_ui_eval/data.json``.

Usage:
    .venv/bin/python scripts/ui_eval/seed_v3.py --env /tmp/mva_impl/env.development
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import tempfile
import time
from pathlib import Path

import httpx

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "ai-service"))

from evals.envfile import stack_env
from evals.runner import SeedWorker

OUT = Path("/tmp/mva_ui_eval/data.json")
TITLES = ["Kế hoạch quý", "Họp sprint", "Phỏng vấn ứng viên", "Báo cáo tuần", "Đánh giá dự án", "Tư vấn khách hàng"]


async def register(http: httpx.AsyncClient, api: str, email: str, password: str, name: str) -> None:
    """Create an account, tolerating an existing one and rate limits."""
    for _ in range(8):
        reply = await http.post(f"{api}/api/v1/auth/register", json={"email": email, "full_name": name, "password": password})
        if reply.status_code == 429:
            await asyncio.sleep(int(reply.headers.get("Retry-After", "10")) + 1)
            continue
        if reply.status_code not in (201, 409):
            raise RuntimeError(f"register {email}: {reply.status_code} {reply.text}")
        return


async def main() -> None:
    """Seed users and meetings."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env", type=Path, default=Path("/tmp/mva_impl/env.development"))
    parser.add_argument("--fixtures", type=Path, default=Path("/tmp/mva_ui_fixtures/fixtures.json"))
    parser.add_argument("--only-indexed", action="store_true", help="add the indexed FX-01 meeting to an existing data.json")
    args = parser.parse_args()
    base = json.loads(args.fixtures.read_text(encoding="utf-8"))
    api, password = base["api"], base["password"]
    env = {k: v for k, v in stack_env(args.env).items() if k != "PYTHONPATH"}
    env["EVAL_SEED_STDERR"] = str(Path(tempfile.gettempdir()) / "mva-seed-worker.log")
    worker = SeedWorker(REPO / "backend-api", sys.executable, env)
    await worker.start()
    run = time.strftime("%m%d%H%M%S")
    fx1 = next(f for f in json.loads((REPO / "docs/05-testing/new-eval/fixtures-v3.json").read_text(encoding="utf-8")) if f["id"] == "FX-01")
    users: dict[str, dict[str, object]] = {}
    items = [{"description": a["title"], "assignee": a["assignee"], "status": a["status"], "source": a["source"], "due": a["due"]} for a in fx1["action_items"]]
    segments = [{k: s[k] for k in ("speaker", "start", "end", "text")} for s in fx1["segments"]]
    if args.only_indexed:
        data = json.loads(OUT.read_text(encoding="utf-8"))
        indexed = await worker.call(cmd="seed", owner=base["users"]["PRO"]["email"], title="UI FX-01 trợ lý (đã lập chỉ mục)", index=True,
                                    segments=segments, summary=fx1["summary"], action_items=items)
        await worker.stop()
        data["fx01_indexed_meeting_id"] = indexed["meeting_id"]
        OUT.write_text(json.dumps(data, indent=1), encoding="utf-8")
        print("added indexed meeting", indexed["meeting_id"])
        return
    async with httpx.AsyncClient(timeout=60) as http:
        for key, count in (("PAG0", 0), ("PAG1", 1), ("PAG20", 20), ("PAG21", 21), ("PAG57", 57), ("LONG", 1)):
            email = f"ui.{key.lower()}.{run}@e2e-mail.com"
            await register(http, api, email, password, f"UI {key}")
            for n in range(count):
                title = ("A" * 255) if key == "LONG" else f"{TITLES[n % len(TITLES)]} {n + 1:02d}"
                await worker.call(cmd="seed", owner=email, title=title, segments=[{"speaker": "SPEAKER_00", "start": 0, "end": 5, "text": f"Nội dung {n}"}],
                                  summary={}, action_items=[], index=False)
            users[key] = {"email": email, "count": count}
        pro_email = base["users"]["PRO"]["email"]
        seeded = await worker.call(cmd="seed", owner=pro_email, title="UI FX-01 Have A Sip 117", index=False,
                                   segments=segments, summary=fx1["summary"], action_items=items)
    await worker.stop()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"users": users, "fx01_meeting_id": seeded["meeting_id"], "password": password, "api": api, "web": base["web"]}, indent=1), encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    asyncio.run(main())
