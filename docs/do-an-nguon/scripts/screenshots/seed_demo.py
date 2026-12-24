"""Tạo dữ liệu hư cấu để kiểm tra giao diện và chụp ảnh cho quyển đồ án.

Chỉ chạy trên cơ sở dữ liệu ``mva_thesis_demo`` của stack cục bộ. Transcript được đặt sẵn qua
``/dev/meetings/{id}/final-script``; tóm tắt, chỉ mục và trợ lý dùng mô hình thật.

Usage:
    python seed_demo.py --password PASSWORD [--api http://127.0.0.1:8000]
"""

from __future__ import annotations

import argparse
import asyncio
import subprocess
import tempfile
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import asyncpg
import httpx

DATABASE = "mva_thesis_demo"
DB_URL = f"postgresql://postgres:postgres@127.0.0.1:55432/{DATABASE}"
OTP = "123456"
PEOPLE = {
    "Hà": ("ha.nguyen@example.com", "Nguyễn Hà"),
    "Minh": ("minh.tran@example.com", "Trần Minh"),
    "Linh": ("linh.pham@example.com", "Phạm Linh"),
}
PITCH = {"Hà": 1.0, "Minh": 0.78, "Linh": 1.14}
Line = tuple[str, str]

PLAN: list[Line] = [
    ("Hà", "Chúng ta lập kế hoạch sprint 12 cho cổng đăng ký học phần."),
    ("Minh", "Em nhận phần xuất bảng điểm ra Word, dự kiến xong ngày 18 tháng 12."),
    ("Linh", "Em chuẩn bị mẫu báo cáo và gửi phòng đào tạo góp ý."),
    ("Hà", "Mục tiêu là trang tìm kiếm phản hồi dưới hai giây khi có 500 người dùng."),
    ("Minh", "Em sẽ dựng kịch bản kiểm thử tải trong tuần này."),
    ("Hà", "Thống nhất ưu tiên xuất Word trước, tìm kiếm sau."),
]
RETRO: list[Line] = [
    ("Hà", "Ta tổng kết nhanh sprint vừa rồi."),
    ("Linh", "Phòng đào tạo đã trả lời, họ muốn báo cáo có thêm mã lớp."),
    ("Minh", "Kiểm thử tải lần một cho thấy cơ sở dữ liệu là điểm nghẽn."),
    ("Hà", "Quyết định dùng Redis làm bộ nhớ đệm cho trang tìm kiếm."),
]
WEEKLY: list[Line] = [
    ("Hà", "Hôm nay rà soát tiến độ sau một tuần của sprint 12."),
    ("Minh", "Xuất Word đã chạy được, nhưng bảng điểm dài bị vỡ dòng nên em xin lùi hạn sang ngày 20 tháng 12."),
    ("Linh", "Mẫu báo cáo em đã gửi, phòng đào tạo yêu cầu thêm cột mã học phần."),
    ("Hà", "Đồng ý lùi hạn xuất Word sang ngày 20 tháng 12 và thêm cột mã học phần."),
    ("Minh", "Kiểm thử với năm trăm người dùng đồng thời thì trang tìm kiếm phản hồi chậm, khoảng bốn giây."),
    ("Hà", "Vậy ta bổ sung bộ nhớ đệm cho trang tìm kiếm trước đợt đăng ký tín chỉ."),
    ("Minh", "Em sẽ làm bộ nhớ đệm và chạy lại kiểm thử tải trước thứ sáu."),
    ("Linh", "Em viết hướng dẫn sử dụng cho sinh viên, xong trước ngày 22 tháng 12."),
    ("Hà", "Còn câu hỏi là có cần khóa đăng ký trùng lịch ngay trong đợt này không."),
    ("Linh", "Em sẽ hỏi lại phòng đào tạo rồi báo cả nhóm."),
    ("Hà", "Tốt. Buổi sau ta rà soát toàn bộ trước ngày mở đăng ký."),
]
LIVE: list[tuple[str, list[str]]] = [
    ("Bộ nhớ đệm trang tìm kiếm", [
        "Chúng ta bắt đầu với phần bộ nhớ đệm của trang tìm kiếm.",
        "Hiện tại thời gian phản hồi còn khoảng một phẩy hai giây với năm trăm người dùng.",
        "Minh sẽ chạy lại kiểm thử tải với một nghìn người dùng vào thứ sáu.",
        "Linh sẽ gửi bản nháp hướng dẫn sử dụng cho phòng đào tạo chiều nay.",
    ]),
    ("Kiểm thử tải lần hai", [
        "Kịch bản lần này mô phỏng đúng giờ mở đăng ký.",
        "Nếu trang tìm kiếm vượt quá hai giây thì ta tăng thời gian lưu bộ nhớ đệm.",
    ]),
]


class Demo:
    """Gọi API công khai của backend thay cho từng người dùng hư cấu."""

    def __init__(self, http: httpx.AsyncClient, password: str) -> None:
        self.http = http
        self.password = password
        self.tokens: dict[str, str] = {}
        self.ids: dict[str, str] = {}

    async def call(self, method: str, path: str, who: str | None = None, **kwargs: Any) -> Any:
        """Gửi một yêu cầu và báo lỗi kèm nội dung phản hồi khi không thành công."""
        headers = {"Authorization": f"Bearer {self.tokens[who]}"} if who else {}
        response = await self.http.request(method, "/api/v1" + path, headers=headers, **kwargs)
        if response.is_error:
            raise RuntimeError(f"{method} {path}: {response.status_code} {response.text[:300]}")
        return response.json() if response.content else None

    async def accounts(self) -> None:
        """Đăng ký, xác minh email và nâng tài khoản chủ trì lên gói Pro."""
        for name, (email, full_name) in PEOPLE.items():
            created = await self.call("POST", "/auth/register", json={
                "email": email, "full_name": full_name, "password": self.password})
            self.tokens[name] = created["tokens"]["access_token"]
            self.ids[name] = created["user"]["id"]
            await self.call("POST", "/auth/email/verify", name, json={"code": OTP})
        order = await self.call("POST", "/payments/checkout", "Hà", json={"plan_slug": "pro"})
        response = await self.http.post("/api/v1/payments/sepay/webhook",
            headers={"Authorization": "Apikey development-only-sepay-key"},
            json={"id": int(time.time()), "transferAmount": order["amount"], "content": order["transfer_content"],
                  "accountNumber": order["account_number"], "referenceCode": "DEMO"})
        response.raise_for_status()

    async def recorded(self, title: str, lines: list[Line], project: str, tags: list[str],
                       follows: str | None = None) -> str:
        """Tạo một cuộc họp đã xử lý xong từ kịch bản."""
        meeting = await self.call("POST", "/meetings", "Hà", json={
            "title": title, "project_id": project, "tags": tags, "follows_meeting_id": follows, "send_invites": False,
            "participants": [{"email": PEOPLE[n][0], "role": "member"} for n in ("Minh", "Linh")]})
        with tempfile.TemporaryDirectory() as folder:
            audio, segments = synthesize(lines, Path(folder))
            await self.call("POST", f"/dev/meetings/{meeting['id']}/final-script", "Hà", json={"segments": segments})
            await self.call("POST", f"/meetings/{meeting['id']}/audio", "Hà",
                            files={"file": ("cuoc-hop.wav", audio.read_bytes(), "audio/wav")})
        for _ in range(180):
            state = await self.call("GET", f"/meetings/{meeting['id']}", "Hà")
            if state["phase"] == "ready" and state["summary_status"] == "ready" and state["index_status"] == "ready":
                print("ready:", title)
                return str(meeting["id"])
            if state["status"] == "failed":
                raise RuntimeError(f"{title}: {state['failure_reason']}")
            await asyncio.sleep(2)
        raise RuntimeError(f"{title}: quá thời gian chờ xử lý")

    async def live(self, title: str, project: str, follows: str) -> str:
        """Mở phòng họp có hai lượt ghi, chat, ghi chú và agenda."""
        meeting = await self.call("POST", "/meetings", "Hà", json={
            "title": title, "project_id": project, "start_now": True, "follows_meeting_id": follows,
            "send_invites": False, "participants": [{"email": PEOPLE[n][0], "role": "member"} for n in ("Minh", "Linh")],
            "agenda": ["Bộ nhớ đệm trang tìm kiếm", "Kiểm thử tải lần hai", "Hướng dẫn sử dụng cho sinh viên"]})
        base = f"/meetings/{meeting['id']}"
        for name in ("Minh", "Linh"):
            await self.call("POST", "/meetings/join", name, json={"code": meeting["join_code"]})
            await self.call("POST", base + "/consent", name)
        await self.call("POST", base + "/consent", "Hà")
        await self.call("POST", base + "/turns", "Hà", json={"label": LIVE[0][0]})
        for text in LIVE[0][1]:
            await self.call("POST", f"/dev{base}/utterances", "Hà", json={"text": text, "duration_seconds": 5.5})
        await self.call("POST", base + "/turns:request", "Minh")
        await self.call("POST", base + "/turns:pass", "Hà", json={"to_user_id": self.ids["Minh"], "label": LIVE[1][0]})
        for text in LIVE[1][1]:
            await self.call("POST", f"/dev{base}/utterances", "Hà", json={"text": text, "duration_seconds": 5.0})
        await self.call("POST", base + "/turns:request", "Linh")
        await self.call("POST", base + "/messages", "Linh", json={"body": "Bản nháp hướng dẫn em để trong thư mục chung.", "quote_segment_order": 3})
        await self.call("POST", base + "/messages", "Minh", json={"body": "Em đã chuẩn bị xong kịch bản một nghìn người dùng."})
        await self.call("PUT", base + "/notes", "Hà", json={"content": "Mục tiêu: trang tìm kiếm dưới hai giây.\nCần chốt: khóa đăng ký trùng lịch.", "version": 0})
        return str(meeting["id"])


def synthesize(lines: list[Line], folder: Path) -> tuple[Path, list[dict[str, Any]]]:
    """Đọc kịch bản bằng giọng tiếng Việt của macOS và trả về tệp WAV cùng mốc thời gian."""
    parts: list[Path] = []
    segments: list[dict[str, Any]] = []
    clock = 0.0
    for index, (speaker, text) in enumerate(lines):
        raw, part = folder / f"{index}.aiff", folder / f"{index}.wav"
        subprocess.run(["say", "-v", "Linh", "-o", str(raw), text], check=True)
        pitch = PITCH[speaker]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af",
                        f"aresample=22050,asetrate={int(22050 * pitch)},aresample=16000,atempo={1 / pitch:.4f},apad=pad_dur=0.6",
                        "-ac", "1", "-ar", "16000", str(part)], check=True)
        length = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                "-of", "csv=p=0", str(part)]))
        segments.append({"speaker": speaker, "text": text, "start": round(clock, 2), "end": round(clock + length - 0.6, 2)})
        clock += length
        parts.append(part)
    listing = folder / "list.txt"
    listing.write_text("".join(f"file '{part}'\n" for part in parts))
    output = folder / "meeting.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(output)], check=True)
    return output, segments


async def backdate(dates: dict[str, datetime]) -> None:
    """Đặt lại ngày tạo để danh sách trông như một dự án đã chạy vài tuần."""
    connection = await asyncpg.connect(DB_URL)
    try:
        if await connection.fetchval("SELECT current_database()") != DATABASE:
            raise RuntimeError("Sai cơ sở dữ liệu")
        for meeting_id, when in dates.items():
            await connection.execute("UPDATE meetings SET created_at = $2 WHERE id = $1::uuid", meeting_id, when)
    finally:
        await connection.close()


async def main() -> None:
    """Dựng toàn bộ dữ liệu demo."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--password", required=True)
    options = parser.parse_args()
    async with httpx.AsyncClient(base_url=options.api, timeout=120) as http:
        config = (await http.get("/api/v1/dev/config")).raise_for_status().json()
        if config["database_name"] != DATABASE or not config["database_is_local"]:
            raise RuntimeError(f"Backend phải trỏ tới {DATABASE}")
        demo = Demo(http, options.password)
        await demo.accounts()
        project = (await demo.call("POST", "/projects", "Hà", json={
            "name": "Cổng đăng ký học phần", "description": "Nhóm phát triển cổng đăng ký học phần"}))["id"]
        plan = await demo.recorded("Lập kế hoạch sprint 12", PLAN, project, ["sprint"])
        retro = await demo.recorded("Tổng kết sprint 11", RETRO, project, ["sprint"], plan)
        weekly = await demo.recorded("Giao ban tuần 50", WEEKLY, project, ["giao ban"], retro)
        now = datetime.now(UTC)
        await backdate({plan: now - timedelta(days=16), retro: now - timedelta(days=12), weekly: now - timedelta(days=5)})
        live = await demo.live("Rà soát trước đợt đăng ký tín chỉ", project, weekly)
        start = (now + timedelta(days=2)).replace(hour=2, minute=0, second=0, microsecond=0)
        upcoming = await demo.call("POST", "/meetings", "Hà", json={
            "title": "Giao ban tuần 52", "project_id": project, "scheduled_start": start.isoformat(),
            "scheduled_end": (start + timedelta(hours=1)).isoformat(), "follows_meeting_id": weekly, "send_invites": False,
            "participants": [{"email": PEOPLE[n][0], "role": "member"} for n in ("Minh", "Linh")]})
        print({"weekly": weekly, "live": live, "upcoming": upcoming["id"], "project": project})


if __name__ == "__main__":
    asyncio.run(main())
