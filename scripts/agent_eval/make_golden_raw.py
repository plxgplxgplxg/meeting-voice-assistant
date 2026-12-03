"""Run the test recording through the real pipeline and save the raw transcript.

The saved file is the starting point of the golden transcript used by the agent evaluation: it is
reviewed and corrected afterwards (``golden.json``). The recording is copyrighted, so it is read
from ``MVA_TEST_AUDIO`` and never copied into the repository.

Usage:
    MVA_TEST_AUDIO=/path/audio.mp3 .venv/bin/python scripts/agent_eval/make_golden_raw.py --api http://localhost:8200
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from pathlib import Path

import httpx

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from ui_autotest_seed import Account, Seeder, SeedState

OUT_DIR = REPO_ROOT / "data" / "fixtures" / "haveasip117"


def main() -> int:
    """Create a Pro user, upload the test recording, wait for it and dump the transcript.

    Returns:
        Process exit code.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://localhost:8200")
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args()
    audio = Path(os.environ.get("MVA_TEST_AUDIO", ""))
    if not audio.is_file():
        print("MVA_TEST_AUDIO must point to the test recording", file=sys.stderr)
        return 2
    state = SeedState(run_id=time.strftime("%m%d%H%M") + uuid.uuid4().hex[:3])
    with httpx.Client(base_url=args.api, timeout=300) as client:
        seeder = Seeder(client, "http://localhost:3200", state, "development-only-sepay-key", "")
        seeder.register_accounts()
        seeder.upgrade_pro()
        pro: Account = state.accounts["PRO"]
        created = seeder.upload(pro, "HaveASip 117 golden", audio)
        meeting_id = created["meeting_id"]
        print("meeting", meeting_id, flush=True)
        deadline = time.monotonic() + args.timeout
        detail: dict = {}
        while time.monotonic() < deadline:
            detail = client.get(f"/api/v1/meetings/{meeting_id}", headers=pro.headers).json()
            print(detail["status"], detail.get("summary_status"), detail.get("index_status"), flush=True)
            if detail["status"] in {"ready", "failed"}:
                break
            time.sleep(5)
        segments = client.get(f"/api/v1/meetings/{meeting_id}/transcript", headers=pro.headers).json()
        summary = client.get(f"/api/v1/meetings/{meeting_id}/summary", headers=pro.headers)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "golden_raw.json").write_text(
        json.dumps({"meeting": detail, "segments": segments, "summary": summary.json() if summary.status_code == 200 else None}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("segments", len(segments), "->", OUT_DIR / "golden_raw.json")
    return 0 if detail.get("status") == "ready" else 1


if __name__ == "__main__":
    raise SystemExit(main())
