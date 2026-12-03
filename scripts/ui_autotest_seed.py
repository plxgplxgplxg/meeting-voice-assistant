"""Seed the fixtures that the LLM-driven UI autotest suite expects.

The suite in ``docs/05-testing/ui-autotest`` references fixtures by short codes (``PRO``, ``M_EDIT``,
``SH_V``...). This script creates them through the public API of a running stack, so the LLM runner
spends its tokens on the cases instead of on setup, and writes them to ``fixtures.json``.

Usage:
    .venv/bin/python scripts/ui_autotest_seed.py [--audio /path/meeting.mp3] [--db-url postgresql://...]

The stack must already be running (``scripts/dev-local.sh up``). With ``AUDIO_PIPELINE_ENGINE=gladia``
the ready meetings go through the real providers; with ``mock`` they finish in seconds.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = Path("/tmp/mva_ui_fixtures")
DEFAULT_AUDIO = Path("/tmp/mva_e2e/meeting.mp3")
PASSWORD = "Passw0rd!"
DEV_SEPAY_KEY = "development-only-sepay-key"
EMAIL_DOMAIN = "e2e-mail.com"
POLL_INTERVAL_SECONDS = 3
TERMINAL_STATUSES = {"ready", "failed"}

ACCOUNT_DEFS: tuple[tuple[str, str], ...] = (
    ("FREE", "UAT Free"),
    ("PRO", "UAT Pro"),
    ("VIEW", "UAT Viewer"),
    ("PEDIT", "UAT Editor"),
    ("OTHER", "UAT Other"),
    ("LOWQ", "UAT Het Quota"),
)

MeetingSpec = tuple[str, str, str, str]
MEETING_DEFS: tuple[MeetingSpec, ...] = (
    ("M_VIEW", "PRO", "UAT Hop xem", "A_VI"),
    ("M_EDIT", "PRO", "UAT Hop bien tap", "A_VI"),
    ("M_AGENT", "PRO", "UAT Hop tro ly", "A_VI"),
    ("M_SHARE", "PRO", "UAT Hop chia se", "A_VI"),
    ("M_PROJ", "PRO", "UAT Hop du an", "A_VI"),
    ("M_FREE", "FREE", "UAT Hop Free", "A_VI"),
    ("M_FAIL", "PRO", "UAT Hop loi", "A_NOAUDIO"),
    ("M_REAL", "PRO", "UAT Hop that", "A_REAL"),
)


class SeedError(RuntimeError):
    """Raised when a fixture cannot be created and the suite cannot run without it."""


@dataclass
class Account:
    """A registered test user and its bearer token."""

    key: str
    email: str
    full_name: str
    password: str = PASSWORD
    user_id: str = ""
    token: str = ""

    @property
    def headers(self) -> dict[str, str]:
        """Authorization header for API calls made as this user."""
        return {"Authorization": f"Bearer {self.token}"}


@dataclass
class SeedState:
    """Everything the seeder created, serialised to ``fixtures.json``."""

    run_id: str
    accounts: dict[str, Account] = field(default_factory=dict)
    files: dict[str, str] = field(default_factory=dict)
    meetings: dict[str, dict[str, Any]] = field(default_factory=dict)
    project: dict[str, Any] = field(default_factory=dict)
    share: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def read_env_value(name: str) -> str:
    """Read a variable from the process environment or from the repository ``.env`` files.

    Args:
        name: Variable name, for example ``SEPAY_WEBHOOK_API_KEY``.

    Returns:
        The value, or an empty string when it is not defined anywhere.
    """
    if os.environ.get(name):
        return os.environ[name]
    for env_file in (REPO_ROOT / ".env.development", REPO_ROOT / ".env"):
        if not env_file.is_file():
            continue
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == name and value.strip():
                return value.strip().strip('"').strip("'")
    return ""


def run_command(arguments: list[str]) -> None:
    """Run an external command and raise ``SeedError`` with its stderr on failure.

    Args:
        arguments: Program and arguments.

    Raises:
        SeedError: If the command exits non-zero.
    """
    result = subprocess.run(arguments, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise SeedError(f"{arguments[0]} failed: {result.stderr.strip()[:300]}")


def build_fixture_files(out_dir: Path, audio: Path | None) -> dict[str, str]:
    """Create the audio and non-audio files that upload cases need.

    Args:
        out_dir: Directory that receives the files.
        audio: Real recording to use as ``A_VI``; a synthetic tone is generated when absent.

    Returns:
        Mapping from fixture code to absolute path.

    Raises:
        SeedError: If ffmpeg is needed but unavailable.
    """
    files_dir = out_dir / "files"
    files_dir.mkdir(parents=True, exist_ok=True)
    files: dict[str, str] = {}

    main_audio = files_dir / "meeting_vi.mp3"
    if audio and audio.is_file():
        shutil.copyfile(audio, main_audio)
    else:
        if shutil.which("ffmpeg") is None:
            raise SeedError("ffmpeg is required to synthesise a fallback recording.")
        run_command(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=20", str(main_audio)])
    files["A_VI"] = str(main_audio)

    real = Path(os.environ.get("MVA_TEST_AUDIO", ""))
    if real.is_file():
        real_copy = files_dir / "meeting_real.mp3"
        shutil.copyfile(real, real_copy)
        files["A_REAL"] = str(real_copy)
        if shutil.which("ffmpeg"):
            mic_wav = files_dir / "mic_real.wav"
            run_command(["ffmpeg", "-y", "-i", str(real), "-ar", "48000", "-ac", "1", str(mic_wav)])
            files["MIC_WAV"] = str(mic_wav)

    if shutil.which("ffmpeg"):
        short_wav = files_dir / "short.wav"
        run_command(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=330:duration=3", str(short_wav)])
        files["A_SHORT"] = str(short_wav)
        no_audio = files_dir / "no_audio.mp4"
        run_command(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=2", "-an", "-pix_fmt", "yuv420p", str(no_audio)]
        )
        files["A_NOAUDIO"] = str(no_audio)

    fake_mp3 = files_dir / "fake.mp3"
    fake_mp3.write_text("this is plain text renamed to mp3", encoding="utf-8")
    files["A_FAKE"] = str(fake_mp3)
    notes = files_dir / "notes.txt"
    notes.write_text("not an audio file", encoding="utf-8")
    files["A_TXT"] = str(notes)
    return files


class Seeder:
    """Creates users, plans, meetings, projects and share links through the API."""

    def __init__(self, client: httpx.Client, web_url: str, state: SeedState, sepay_key: str, db_url: str) -> None:
        """Bind the seeder to an API client.

        Args:
            client: HTTP client whose base URL is the backend root.
            web_url: Public frontend origin, used to build share URLs.
            state: Mutable result container.
            sepay_key: SePay webhook key; empty when the backend does not require one.
            db_url: Plain ``postgresql://`` URL for the quota fixture; empty to skip it.
        """
        self.client = client
        self.web_url = web_url.rstrip("/")
        self.state = state
        self.sepay_key = sepay_key
        self.db_url = db_url

    def expect(self, response: httpx.Response, status: int) -> Any:
        """Assert a status code and return the decoded JSON body.

        Args:
            response: Response to check.
            status: Expected HTTP status.

        Returns:
            JSON body, or an empty dict for an empty body.

        Raises:
            SeedError: If the status differs.
        """
        if response.status_code != status:
            raise SeedError(
                f"{response.request.method} {response.request.url.path} -> {response.status_code}: {response.text[:300]}"
            )
        return response.json() if response.content else {}

    def register_accounts(self) -> None:
        """Register every test account and keep its token."""
        for key, full_name in ACCOUNT_DEFS:
            email = f"uat.{key.lower()}.{self.state.run_id}@{EMAIL_DOMAIN}"
            self.expect(
                self._post_auth(
                    "/api/v1/auth/register", json={"email": email, "full_name": full_name, "password": PASSWORD}
                ),
                201,
            )
            tokens = self.expect(
                self._post_auth("/api/v1/auth/login", json={"email": email, "password": PASSWORD}), 200
            )
            account = Account(key=key, email=email, full_name=full_name, token=tokens["access_token"])
            profile = self.expect(self.client.get("/api/v1/auth/me", headers=account.headers), 200)
            account.user_id = profile["id"]
            self.state.accounts[key] = account

    def _post_auth(self, path: str, *, json: dict[str, str]) -> httpx.Response:
        """Respect the server's rate limit while preparing local test accounts.

        Args:
            path: Authentication endpoint.
            json: Request body.

        Returns:
            The response, including a final 429 if retries were exhausted.
        """
        for attempt in range(4):
            response = self.client.post(path, json=json)
            if response.status_code != 429 or attempt == 3:
                return response
            time.sleep(max(1, min(int(response.headers.get("Retry-After", "60")), 60)))
        raise SeedError("Authentication retries exhausted")

    def upgrade_pro(self) -> None:
        """Move the PRO account to the Pro plan through checkout and a SePay webhook."""
        pro = self.state.accounts["PRO"]
        order = self.expect(
            self.client.post("/api/v1/payments/checkout", headers=pro.headers, json={"plan_slug": "pro"}), 201
        )
        headers = {"Authorization": f"Apikey {self.sepay_key}"} if self.sepay_key else {}
        webhook = self.client.post(
            "/api/v1/payments/sepay/webhook",
            headers=headers,
            json={
                "id": int(time.time() * 1000),
                "transferAmount": order["amount"],
                "content": order["transfer_content"],
                "accountNumber": order["account_number"],
                "referenceCode": f"UAT{self.state.run_id}",
            },
        )
        self.expect(webhook, 200)
        subscription = self.expect(self.client.get("/api/v1/plans/my-subscription", headers=pro.headers), 200)
        if subscription["plan_slug"] != "pro":
            raise SeedError(f"PRO account is still on {subscription['plan_slug']} after the webhook.")

    def create_project(self) -> None:
        """Create the shared project with a viewer and an editor member."""
        pro = self.state.accounts["PRO"]
        project = self.expect(
            self.client.post(
                "/api/v1/projects",
                headers=pro.headers,
                json={"name": f"UAT Du an {self.state.run_id}", "description": "Du an dung cho autotest UI"},
            ),
            201,
        )
        for key, role in (("VIEW", "viewer"), ("PEDIT", "editor")):
            self.expect(
                self.client.post(
                    f"/api/v1/projects/{project['id']}/members",
                    headers=pro.headers,
                    json={"email": self.state.accounts[key].email, "role": role},
                ),
                201,
            )
        self.state.project = {"id": project["id"], "name": project["name"]}

    def upload(self, owner: Account, title: str, file_path: Path) -> dict[str, Any]:
        """Upload a recording and return the created meeting.

        Args:
            owner: User that owns the new meeting.
            title: Meeting title.
            file_path: Recording to upload.

        Returns:
            Upload response containing ``meeting_id`` and ``status``.
        """
        with file_path.open("rb") as handle:
            return self.expect(
                self.client.post(
                    "/api/v1/audio/upload",
                    headers=owner.headers,
                    files={"file": (file_path.name, handle)},
                    data={"title": title},
                ),
                201,
            )

    def create_meetings(self) -> None:
        """Upload every meeting fixture, link the project one, and create the draft meeting."""
        for key, owner_key, title, file_key in MEETING_DEFS:
            if file_key not in self.state.files:
                self.state.warnings.append(f"{key} skipped: {file_key} is missing (set MVA_TEST_AUDIO).")
                continue
            owner = self.state.accounts[owner_key]
            file_path = Path(self.state.files[file_key])
            created = self.upload(owner, f"{title} {self.state.run_id}", file_path)
            self.state.meetings[key] = {
                "id": created["meeting_id"],
                "id8": created["meeting_id"][:8],
                "owner": owner_key,
                "title": f"{title} {self.state.run_id}",
            }
        pro = self.state.accounts["PRO"]
        project_id = self.state.project["id"]
        self.expect(
            self.client.post(
                f"/api/v1/projects/{project_id}/meetings/{self.state.meetings['M_PROJ']['id']}", headers=pro.headers
            ),
            200,
        )
        draft = self.expect(
            self.client.post(
                "/api/v1/meetings", headers=pro.headers, json={"title": f"UAT Hop nhap {self.state.run_id}"}
            ),
            201,
        )
        self.state.meetings["M_DRAFT"] = {
            "id": draft["id"],
            "id8": draft["id"][:8],
            "owner": "PRO",
            "title": draft["title"],
            "status": draft["status"],
        }

    def wait_for_processing(self, timeout_seconds: int) -> None:
        """Poll every uploaded meeting until it is ``ready`` or ``failed``.

        Args:
            timeout_seconds: Total time allowed.

        Raises:
            SeedError: If a meeting does not end in the expected state in time.
        """
        deadline = time.monotonic() + timeout_seconds
        pending = {key for key in self.state.meetings if key != "M_DRAFT"}
        while pending and time.monotonic() < deadline:
            for key in sorted(pending):
                meta = self.state.meetings[key]
                owner = self.state.accounts[meta["owner"]]
                detail = self.expect(self.client.get(f"/api/v1/meetings/{meta['id']}", headers=owner.headers), 200)
                if detail["status"] in TERMINAL_STATUSES:
                    meta.update(
                        status=detail["status"],
                        duration_seconds=detail["duration_seconds"],
                        failure_reason=detail.get("failure_reason"),
                        summary_status=detail.get("summary_status"),
                        index_status=detail.get("index_status"),
                    )
                    pending.discard(key)
            if pending:
                time.sleep(POLL_INTERVAL_SECONDS)
        if pending:
            raise SeedError(f"Meetings still processing after {timeout_seconds}s: {sorted(pending)}")
        for key, meta in self.state.meetings.items():
            expected = "failed" if key == "M_FAIL" else "ready"
            if key != "M_DRAFT" and meta["status"] != expected:
                raise SeedError(f"{key} ended {meta['status']} ({meta.get('failure_reason')}), expected {expected}.")
            if key not in ("M_DRAFT", "M_FAIL") and meta["summary_status"] != "ready":
                self.state.warnings.append(f"{key}: summary_status={meta['summary_status']}")

    def make_multi_speaker(self) -> None:
        """Give ``M_PROJ`` a second speaker so speaker cases work with single-voice recordings.

        Every other segment is reassigned to ``SPEAKER_01`` through the operations API. The edit also
        turns the summary stale, which makes ``M_PROJ`` the fixture for stale-summary permission cases.

        Raises:
            SeedError: If the meeting has fewer than two segments.
        """
        meta = self.state.meetings["M_PROJ"]
        owner = self.state.accounts[meta["owner"]]
        segments = self.expect(self.client.get(f"/api/v1/meetings/{meta['id']}/transcript", headers=owner.headers), 200)
        if len(segments) < 2:
            raise SeedError("M_PROJ has fewer than two segments; cannot create a second speaker.")
        detail = self.expect(self.client.get(f"/api/v1/meetings/{meta['id']}", headers=owner.headers), 200)
        odd_ids = [segment["id"] for index, segment in enumerate(segments) if index % 2 == 1]
        self.expect(
            self.client.post(
                f"/api/v1/meetings/{meta['id']}/transcript/operations",
                headers=owner.headers,
                json={
                    "operations": [{"op": "reassign_speaker", "segment_ids": odd_ids, "new_label": "SPEAKER_01"}],
                    "expected_revision": detail["transcript_revision"],
                    "reason": "uat fixture: second speaker",
                },
            ),
            200,
        )
        refreshed = self.expect(self.client.get(f"/api/v1/meetings/{meta['id']}", headers=owner.headers), 200)
        meta["summary_status"] = refreshed["summary_status"]

    def describe_transcripts(self) -> None:
        """Record segment count, speakers and first text for each ready meeting."""
        for meta in self.state.meetings.values():
            if meta.get("status") != "ready":
                continue
            owner = self.state.accounts[meta["owner"]]
            segments = self.expect(
                self.client.get(f"/api/v1/meetings/{meta['id']}/transcript", headers=owner.headers), 200
            )
            meta["segments"] = len(segments)
            meta["speakers"] = sorted({s["speaker_label"] for s in segments})
            meta["first_text"] = segments[0]["content"] if segments else ""

    def create_share_links(self) -> None:
        """Create viewer, editor, revoked and wrong-meeting share links."""
        pro = self.state.accounts["PRO"]
        share_id = self.state.meetings["M_SHARE"]["id"]
        view_id = self.state.meetings["M_VIEW"]["id"]

        def issue(meeting_id: str, permission: str) -> dict[str, Any]:
            return self.expect(
                self.client.post(
                    f"/api/v1/meetings/{meeting_id}/share", headers=pro.headers, params={"permission": permission}
                ),
                200,
            )

        viewer = issue(share_id, "viewer")
        editor = issue(share_id, "editor")
        revoked = issue(share_id, "viewer")
        self.expect(self.client.delete(f"/api/v1/meetings/{share_id}/share-links/{revoked['id']}", headers=pro.headers), 204)
        other = issue(view_id, "viewer")
        self.state.share = {
            "SH_V": f"{self.web_url}/meetings/{share_id}?share={viewer['share_token']}",
            "SH_E": f"{self.web_url}/meetings/{share_id}?share={editor['share_token']}",
            "SH_REVOKED": f"{self.web_url}/meetings/{share_id}?share={revoked['share_token']}",
            "SH_WRONG_MEETING": f"{self.web_url}/meetings/{share_id}?share={other['share_token']}",
            "SH_BAD": f"{self.web_url}/meetings/{share_id}?share={viewer['share_token'][:-4]}xxxx",
        }

    def exhaust_quota(self) -> None:
        """Consume all recording minutes of the LOWQ account with a direct database insert."""
        lowq = self.state.accounts["LOWQ"]
        if not self.db_url or shutil.which("psql") is None:
            self.state.warnings.append("LOWQ quota not exhausted: --db-url or psql missing; quota cases will be BLOCKED.")
            return
        statement = (
            "insert into meeting_quota_usage_events (id, user_id, duration_seconds, usage_at) "
            f"values (gen_random_uuid(), '{lowq.user_id}', 1000000, now())"
        )
        run_command(["psql", self.db_url, "-v", "ON_ERROR_STOP=1", "-c", statement])
        subscription = self.expect(self.client.get("/api/v1/plans/my-subscription", headers=lowq.headers), 200)
        if subscription["remaining_duration_minutes"] > 0:
            raise SeedError("LOWQ still has remaining minutes after the insert.")

    def record_plan_limits(self) -> dict[str, Any]:
        """Read the effective plan limits of the FREE and PRO accounts for the runner.

        Returns:
            Mapping from account key to ``total_duration_limit_minutes``.
        """
        limits: dict[str, Any] = {}
        for key in ("FREE", "PRO"):
            account = self.state.accounts[key]
            subscription = self.expect(self.client.get("/api/v1/plans/my-subscription", headers=account.headers), 200)
            limits[key] = {"plan": subscription["plan_slug"], "limit_minutes": subscription["total_duration_limit_minutes"]}
        return limits


def to_plain_db_url(raw: str) -> str:
    """Convert an SQLAlchemy URL to one that ``psql`` accepts.

    Args:
        raw: URL such as ``postgresql+asyncpg://user@host:port/db``.

    Returns:
        The URL without the driver suffix, or an empty string.
    """
    return raw.replace("+asyncpg", "").replace("+psycopg", "") if raw else ""


def write_fixtures(
    out_dir: Path, api_url: str, web_url: str, state: SeedState, limits: dict[str, Any], sepay_key: str
) -> Path:
    """Serialise the seed result.

    Args:
        out_dir: Output directory.
        api_url: Backend origin.
        web_url: Frontend origin.
        state: Seed result.
        limits: Effective plan limits.
        sepay_key: Webhook key the payment cases send (a development-only default, not a secret).

    Returns:
        Path of the written ``fixtures.json``.
    """
    payload = {
        "run_id": state.run_id,
        "web": web_url,
        "api": api_url,
        "password": PASSWORD,
        "sepay_key": sepay_key,
        "users": {k: {"id": a.user_id, "email": a.email, "name": a.full_name} for k, a in state.accounts.items()},
        "files": state.files,
        "project": state.project,
        "meetings": state.meetings,
        "share": state.share,
        "plan_limits": limits,
        "warnings": state.warnings,
    }
    path = out_dir / "fixtures.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def main() -> int:
    """Entry point.

    Returns:
        Process exit code: 0 on success, 1 when a required fixture could not be created.
    """
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--api", default=os.environ.get("MVA_API_URL", "http://localhost:8000"), help="backend origin")
    parser.add_argument("--web", default=os.environ.get("MVA_WEB_URL", "http://localhost:3100"), help="frontend origin")
    parser.add_argument("--audio", type=Path, default=DEFAULT_AUDIO, help="recording used for ready meetings")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--db-url", default=to_plain_db_url(read_env_value("DATABASE_URL")))
    parser.add_argument(
        "--sepay-key",
        default=read_env_value("SEPAY_WEBHOOK_API_KEY") or DEV_SEPAY_KEY,
        help="webhook key; defaults to the backend's development-only default",
    )
    parser.add_argument("--timeout", type=int, default=420, help="seconds to wait for processing")
    args = parser.parse_args()

    state = SeedState(run_id=time.strftime("%m%d%H%M") + uuid.uuid4().hex[:3])
    args.out_dir.mkdir(parents=True, exist_ok=True)
    try:
        with httpx.Client(base_url=args.api, timeout=120) as client:
            health = client.get("/health/ready")
            if health.status_code != 200:
                raise SeedError(f"Backend not ready: {health.status_code} {health.text[:200]}")
            state.files = build_fixture_files(args.out_dir, args.audio)
            seeder = Seeder(client, args.web, state, args.sepay_key, args.db_url)
            for step in (
                seeder.register_accounts,
                seeder.upgrade_pro,
                seeder.create_project,
                seeder.create_meetings,
            ):
                step()
                print(f"[seed] {step.__name__} ok", flush=True)
            seeder.wait_for_processing(args.timeout)
            print("[seed] wait_for_processing ok", flush=True)
            seeder.make_multi_speaker()
            seeder.describe_transcripts()
            seeder.create_share_links()
            seeder.exhaust_quota()
            limits = seeder.record_plan_limits()
    except (SeedError, httpx.HTTPError) as error:
        print(f"[seed] FAILED: {error}", file=sys.stderr)
        return 1
    path = write_fixtures(args.out_dir, args.api, args.web, state, limits, args.sepay_key)
    print(f"[seed] fixtures written to {path}")
    for warning in state.warnings:
        print(f"[seed] warning: {warning}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
