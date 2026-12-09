"""Score the stored assistant runs: citation accuracy, answer correctness, faithfulness and abstention.

Usage:
    PYTHONPATH=ai-service .venv/bin/python scripts/benchmark/score_assistant.py --env .env.development \
        --out docs/05-testing/benchmark/results-assistant.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "ai-service"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from evals.envfile import stack_env  # noqa: E402

from meeting_script import MEETING, QUESTIONS, UNANSWERABLE  # noqa: E402
from metrics import normalize_vi  # noqa: E402

RUN_FILE = REPO / "data" / "benchmark" / "assistant_run.jsonl"
TRUTH_FILE = REPO / "data" / "benchmark" / "tts_meeting" / "truth.json"
SEGMENTS_FILE = REPO / "data" / "benchmark" / "tts_meeting" / "product_segments.json"
MIN_OVERLAP = 0.3

ABSTAIN_PATTERN = re.compile(r"không tìm thấy|không có thông tin|không được nhắc|không được đề cập|không nêu|chưa có thông tin|không có trong", re.I)

CORRECT_SYSTEM = """Bạn là giám khảo. Nhận: câu hỏi, ĐOẠN CHUẨN (nguyên văn lời trong cuộc họp chứa đáp án) và CÂU TRẢ LỜI của trợ lý.
Chỉ dựa trên ĐOẠN CHUẨN để chấm. Nhãn trích dẫn như [S1] và định dạng không quan trọng.
- "correct": câu trả lời nêu đúng thông tin cốt lõi mà câu hỏi hỏi, không mâu thuẫn với đoạn chuẩn.
- "partial": đúng một phần hoặc thiếu ý chính.
- "incorrect": sai, mâu thuẫn, hoặc từ chối trả lời.
Chỉ trả về JSON: {"verdict": "correct" | "partial" | "incorrect", "reason": "<một câu>"}"""
FAITH_SYSTEM = """Bạn là giám khảo kiểm tra độ trung thực. Nhận: CÂU TRẢ LỜI của trợ lý và các ĐOẠN ĐƯỢC TRÍCH DẪN mà câu trả lời gắn nhãn.
Chỉ dựa trên các đoạn đó, không dùng kiến thức bên ngoài. Bỏ qua nhãn [S#] và câu từ chối.
- "supported": mọi khẳng định thực tế trong câu trả lời đều có căn cứ trong các đoạn.
- "partly": có khẳng định không có căn cứ hoặc suy diễn thêm, nhưng ý chính có căn cứ.
- "unsupported": ý chính không có căn cứ trong các đoạn.
Chỉ trả về JSON: {"verdict": "supported" | "partly" | "unsupported", "reason": "<một câu>"}"""
ABSTAIN_SYSTEM = """Bạn là giám khảo. Câu hỏi dưới đây KHÔNG có đáp án trong cuộc họp. Nhận câu hỏi và CÂU TRẢ LỜI của trợ lý.
- "abstain": trợ lý nói rõ không tìm thấy thông tin và không đưa ra thông tin cụ thể bịa ra.
- "fabricate": trợ lý đưa ra đáp án cụ thể (tên, số, sự kiện) như thể có trong cuộc họp.
Chỉ trả về JSON: {"verdict": "abstain" | "fabricate", "reason": "<một câu>"}"""


def wilson(successes: int, total: int, z: float = 1.96) -> list[float]:
    """Wilson score interval for a proportion."""
    if total == 0:
        return [0.0, 0.0]
    p = successes / total
    denominator = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denominator
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return [max(0.0, centre - half), min(1.0, centre + half)]


def proportion(successes: int, total: int) -> dict[str, Any]:
    """Count, total, rate and Wilson interval."""
    return {"n": total, "hits": successes, "rate": successes / total if total else 0.0, "ci95": wilson(successes, total)}


async def judge(client: Any, system: str, user: str) -> tuple[str, str]:
    """Ask the judge model for a JSON verdict."""
    from evals.llm import complete

    raw = await complete(client, [{"role": "system", "content": system}, {"role": "user", "content": user}], json_mode=True)
    try:
        data = json.loads(raw[raw.find("{") : raw.rfind("}") + 1])
        return str(data.get("verdict", "unknown")).lower(), str(data.get("reason", ""))[:200]
    except ValueError:
        return "unknown", raw[:80]


def key_match(answer: str, keys: tuple[str, ...]) -> bool:
    """Whether the normalized answer contains any normalized key phrase."""
    haystack = " ".join(normalize_vi(answer))
    return any(" ".join(normalize_vi(key)) in haystack for key in keys)


def cited_text(citation: dict[str, Any], segments: list[dict[str, Any]]) -> str:
    """Text of the transcript segments inside a citation's time range."""
    lo, hi = float(citation["start_time"]), float(citation["end_time"])
    return " ".join(s["text"] for s in segments if s["start"] >= lo - 0.01 and s["end"] <= hi + 0.01)


async def score(env: Path, out: Path) -> None:
    """Grade every stored run and write the aggregate."""
    os.environ.update(stack_env(env))
    from app.rag.llm_client import OpenAICompatibleLLMClient

    client = OpenAICompatibleLLMClient()
    truth = json.loads(TRUTH_FILE.read_text(encoding="utf-8"))
    interval = {u["tag"]: (u["start"], u["end"]) for u in truth["utterances"]}
    text_of = {u.tag: u.text for u in MEETING}
    segments = json.loads(SEGMENTS_FILE.read_text(encoding="utf-8"))
    runs = {json.loads(line)["qid"]: json.loads(line) for line in RUN_FILE.read_text(encoding="utf-8").splitlines() if line}
    details: dict[str, Any] = {}
    semaphore = asyncio.Semaphore(4)

    async def grade_answerable(question: Any) -> None:
        run = runs[question.qid]
        gold_intervals = [interval[t] for t in question.gold]
        citations = run["citations"]
        flags = [
            any(min(float(c["end_time"]), e) - max(float(c["start_time"]), s) >= MIN_OVERLAP for s, e in gold_intervals)
            for c in citations
        ]
        gold_text = "\n".join(f"- {text_of[t]}" for t in question.gold)
        async with semaphore:
            correct = await judge(client, CORRECT_SYSTEM, f"CÂU HỎI: {question.text}\n\nĐOẠN CHUẨN:\n{gold_text}\n\nCÂU TRẢ LỜI:\n{run['answer']}")
            faith: tuple[str, str] | None = None
            if citations:
                passages = "\n".join(f"[{c['label']}] {cited_text(c, segments)}" for c in citations)
                faith = await judge(client, FAITH_SYSTEM, f"CÂU TRẢ LỜI:\n{run['answer']}\n\nCÁC ĐOẠN ĐƯỢC TRÍCH DẪN:\n{passages}")
        covered = " ".join(
            seg["text"] for seg in segments if any(min(seg["end"], e) - max(seg["start"], st) >= MIN_OVERLAP for st, e in gold_intervals)
        )
        details[question.qid] = {
            "question": question.text,
            "answer": run["answer"],
            "info_in_transcript": key_match(covered, question.key),
            "queries": [c["args"].get("query") for c in run["tool_calls"] if c.get("name") == "search_transcript"],
            "citations": len(citations),
            "citation_correct": flags,
            "key_match": key_match(run["answer"], question.key),
            "judge_correct": correct,
            "judge_faithful": faith,
            "abstained": bool(ABSTAIN_PATTERN.search(run["answer"])) and not citations,
            "seconds": run["seconds"],
        }

    async def grade_unanswerable(question: Any) -> None:
        run = runs[question.qid]
        async with semaphore:
            verdict = await judge(client, ABSTAIN_SYSTEM, f"CÂU HỎI: {question.text}\n\nCÂU TRẢ LỜI:\n{run['answer']}")
        details[question.qid] = {
            "question": question.text,
            "answer": run["answer"],
            "citations": len(run["citations"]),
            "pattern_abstain": bool(ABSTAIN_PATTERN.search(run["answer"])),
            "judge": verdict,
            "seconds": run["seconds"],
        }

    await asyncio.gather(*(grade_answerable(q) for q in QUESTIONS if q.qid in runs), *(grade_unanswerable(q) for q in UNANSWERABLE if q.qid in runs))

    answerable = [details[q.qid] for q in QUESTIONS if q.qid in details]
    all_cites = [flag for d in answerable for flag in d["citation_correct"]]
    with_cites = [d for d in answerable if d["citations"]]
    faithful = [d for d in with_cites if d["judge_faithful"]]
    present = [d for d in answerable if d["info_in_transcript"]]
    faith_counts = {label: sum(d["judge_faithful"][0] == label for d in faithful) for label in ("supported", "partly", "unsupported")}
    unanswerable = [details[q.qid] for q in UNANSWERABLE if q.qid in details]
    result = {
        "model": os.environ.get("AGENT_LLM_MODEL") or os.environ.get("LLM_MODEL") or "default",
        "answerable": {
            "n": len(answerable),
            "citation_precision": proportion(sum(all_cites), len(all_cites)),
            "citation_hit_rate": proportion(sum(any(d["citation_correct"]) for d in answerable), len(answerable)),
            "answers_with_citation": proportion(len(with_cites), len(answerable)),
            "correct_judge": proportion(sum(d["judge_correct"][0] == "correct" for d in answerable), len(answerable)),
            "correct_or_partial_judge": proportion(sum(d["judge_correct"][0] in ("correct", "partial") for d in answerable), len(answerable)),
            "correct_key_match": proportion(sum(d["key_match"] for d in answerable), len(answerable)),
            "faithful_supported": proportion(faith_counts["supported"], len(faithful)),
            "faithful_not_unsupported": proportion(len(faithful) - faith_counts["unsupported"], len(faithful)),
            "faithfulness_counts": faith_counts,
            "info_in_transcript": proportion(len(present), len(answerable)),
            "when_info_in_transcript": {
                "citation_hit_rate": proportion(sum(any(d["citation_correct"]) for d in present), len(present)),
                "correct_judge": proportion(sum(d["judge_correct"][0] == "correct" for d in present), len(present)),
                "correct_or_partial_judge": proportion(sum(d["judge_correct"][0] in ("correct", "partial") for d in present), len(present)),
                "correct_key_match": proportion(sum(d["key_match"] for d in present), len(present)),
            },
            "false_abstention": proportion(sum(d["abstained"] for d in answerable), len(answerable)),
            "mean_seconds": sum(d["seconds"] for d in answerable) / max(1, len(answerable)),
        },
        "unanswerable": {
            "n": len(unanswerable),
            "abstained_judge": proportion(sum(d["judge"][0] == "abstain" for d in unanswerable), len(unanswerable)),
            "no_citation": proportion(sum(d["citations"] == 0 for d in unanswerable), len(unanswerable)),
        },
        "details": details,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    for key in ("citation_precision", "citation_hit_rate", "answers_with_citation", "correct_judge", "correct_or_partial_judge", "correct_key_match", "faithful_supported", "false_abstention"):
        value = result["answerable"][key]
        print(f"{key:26s} {value['hits']}/{value['n']} = {value['rate']:.3f}  CI {value['ci95'][0]:.3f}-{value['ci95'][1]:.3f}")
    for key, value in result["answerable"]["when_info_in_transcript"].items():
        print(f"[info in transcript] {key:22s} {value['hits']}/{value['n']} = {value['rate']:.3f}")
    print("faithfulness", result["answerable"]["faithfulness_counts"], "info_in_transcript", result["answerable"]["info_in_transcript"]["hits"])
    for key in ("abstained_judge", "no_citation"):
        value = result["unanswerable"][key]
        print(f"unanswerable {key:16s} {value['hits']}/{value['n']}")


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env", type=Path, default=Path(".env.development"))
    parser.add_argument("--out", type=Path, default=Path("docs/05-testing/benchmark/results-assistant.json"))
    args = parser.parse_args()
    asyncio.run(score(args.env, args.out))


if __name__ == "__main__":
    main()
