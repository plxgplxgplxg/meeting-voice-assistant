import uuid
from typing import Any

from app.pipelines.protocols import TranscriptionResult

DEMO_TURNS: list[tuple[str, float, float, str]] = [
    ("SPEAKER_00", 0.0, 6.0, "Chào mọi người, hôm nay chúng ta rà soát tiến độ dự án trợ lý họp và thống nhất kế hoạch tuần tới."),
    ("SPEAKER_01", 6.5, 13.0, "Backend đã chuyển sang kiến trúc API-first, phần xử lý âm thanh chạy nền bằng hàng đợi và hoạt động ổn định."),
    ("SPEAKER_00", 13.5, 20.0, "Còn ngân sách thì sao? Chúng ta đã dùng bao nhiêu cho dịch vụ nhận dạng giọng nói trong tháng này?"),
    ("SPEAKER_01", 20.5, 28.0, "Ngân sách tháng này đã dùng khoảng sáu mươi phần trăm, dự kiến còn đủ đến hết tháng nếu không tăng số cuộc họp."),
    ("SPEAKER_00", 28.5, 35.0, "Tốt. Vậy hạn chót nộp báo cáo tiến độ cho giảng viên hướng dẫn là khi nào?"),
    ("SPEAKER_01", 35.5, 41.0, "Hạn chót là thứ Sáu tuần sau, mình sẽ gửi bản nháp vào thứ Tư để mọi người góp ý."),
    ("SPEAKER_00", 41.5, 48.0, "Linh phụ trách hoàn thiện tài liệu kiến trúc, còn Minh kiểm thử luồng tải lên và ghi âm trực tiếp."),
    ("SPEAKER_01", 48.5, 54.0, "Đồng ý. Mình cũng sẽ bổ sung biểu đồ tuần tự và cập nhật bảng truy vết yêu cầu."),
    ("SPEAKER_00", 54.5, 60.0, "Cuối cùng, chúng ta cần chạy thử toàn bộ hệ thống từ đầu đến cuối trước buổi demo."),
    ("SPEAKER_01", 60.5, 65.0, "Được, mình sẽ chuẩn bị dữ liệu mẫu và kịch bản demo trước thứ Năm."),
]

DEMO_SEGMENTS: list[dict[str, Any]] = [
    {
        "segment_id": index,
        "speaker": speaker,
        "start": start,
        "end": end,
        "start_ms": round(start * 1000),
        "end_ms": round(end * 1000),
        "text": text,
        "confidence": 1.0,
        "words": [],
    }
    for index, (speaker, start, end, text) in enumerate(DEMO_TURNS)
]


class FakeAudioProcessor:
    """Audio processor returning fixed demo segments.

    Only available when ``ENVIRONMENT=development`` and ``AUDIO_PIPELINE_ENGINE=mock``.
    Meetings processed this way are flagged ``is_demo`` so the UI labels them.
    """

    is_demo = True

    async def submit(
        self,
        audio_path: str,
        language: str = "vi",
        min_speakers: int = 1,
        max_speakers: int = 6,
    ) -> str:
        """Accept any file and return a job id that is immediately complete.

        Args:
            audio_path: Ignored.
            language: Ignored.
            min_speakers: Ignored.
            max_speakers: Ignored.

        Returns:
            A mock job id.
        """
        return f"mock-{uuid.uuid4().hex[:12]}"

    async def get_result(self, provider_job_id: str) -> TranscriptionResult:
        """Return the fixed demo transcript for any mock job.

        Args:
            provider_job_id: Ignored.

        Returns:
            A finished result with a copy of the demo segments.
        """
        return TranscriptionResult("done", [dict(segment) for segment in DEMO_SEGMENTS])
