"""Renumber IEEE citations of the thesis and regenerate the reference list.

Citations are written in the chapters either as placeholder keys ``[@key]`` or as
numbers ``[n]`` that were produced by an earlier run. The script numbers sources by
order of first appearance across the book files (IEEE rule), rewrites every
citation in place and regenerates ``70-tai-lieu-tham-khao.md``.

Usage:
    python3 -I docs/template-datn/scripts/references.py

To add a source: add an entry to ``REFERENCES`` with a new key, cite it as
``[@key]`` in the text, and run the script again.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

BOOK_DIR = Path(__file__).resolve().parent.parent
STATE_FILE = BOOK_DIR / "scripts" / "citation-numbers.json"
VISITED = "(visited on 11/25/2026)"

REFERENCES: dict[str, str] = {
    "teams": 'Microsoft, "Recap in Microsoft Teams," Microsoft Support. [Online]. Available: `https://support.microsoft.com/en-us/teams/meetings/recap-in-microsoft-teams` ' + VISITED + ".",
    "fireflies": 'Fireflies.ai, "Learn about Fireflies supported languages," Fireflies Guide. [Online]. Available: `https://guide.fireflies.ai/articles/2973706448-learn-about-fireflies-supported-languages` ' + VISITED + ".",
    "otter": 'Otter.ai, "Transcribe conversations in different languages with Otter," Otter.ai Help Center. [Online]. Available: `https://help.otter.ai/hc/en-us/articles/26660468516631` ' + VISITED + ".",
    "cockburn": "A. Cockburn, *Writing Effective Use Cases*. Addison-Wesley, 2000.",
    "iso25010": "ISO/IEC 25010:2023, *Systems and software engineering — Systems and software Quality Requirements and Evaluation (SQuaRE) — Product quality model*. International Organization for Standardization, 2023.",
    "uml": 'Object Management Group, "OMG Unified Modeling Language (OMG UML), Version 2.5.1," formal/17-12-05, Dec. 2017. [Online]. Available: `https://www.omg.org/spec/UML/2.5.1` ' + VISITED + ".",
    "phowhisper": 'T.-T. Le, L. T. Nguyen, and D. Q. Nguyen, "PhoWhisper: Automatic speech recognition for Vietnamese," in *Proc. ICLR 2024 Tiny Papers Track*, Vienna, Austria, 2024. arXiv:2406.02555.',
    "pyannote": 'H. Bredin, R. Yin, J. M. Coria, G. Gelly, P. Korshunov, M. Lavechin, D. Fustes, H. Titeux, W. Bouaziz, and M.-P. Gill, "pyannote.audio: Neural building blocks for speaker diarization," in *Proc. IEEE Int. Conf. Acoustics, Speech and Signal Processing (ICASSP)*, Barcelona, Spain, 2020, pp. 7124–7128.',
    "gladia-lang": 'Gladia, "Supported languages," Gladia API Documentation. [Online]. Available: `https://docs.gladia.io/chapters/language/supported-languages` ' + VISITED + ".",
    "gladia-diar": 'Gladia, "Speaker diarization," Gladia API Documentation. [Online]. Available: `https://docs.gladia.io/chapters/audio-intelligence/speaker-diarization` ' + VISITED + ".",
    "rfc8187": 'J. Reschke, "Indicating character encoding and language for HTTP header field parameters," RFC 8187, Internet Engineering Task Force, Sep. 2017.',
    "iso29148": "ISO/IEC/IEEE 29148:2018, *Systems and software engineering — Life cycle processes — Requirements engineering*. International Organization for Standardization, 2018.",
    "vaswani": 'A. Vaswani, N. Shazeer, N. Parmar, J. Uszkoreit, L. Jones, A. N. Gomez, Ł. Kaiser, and I. Polosukhin, "Attention is all you need," in *Advances in Neural Information Processing Systems 30 (NIPS 2017)*, Long Beach, CA, USA, 2017, pp. 5998–6008.',
    "whisper": 'A. Radford, J. W. Kim, T. Xu, G. Brockman, C. McLeavey, and I. Sutskever, "Robust speech recognition via large-scale weak supervision," in *Proc. 40th Int. Conf. Machine Learning (ICML)*, PMLR vol. 202, Honolulu, HI, USA, 2023, pp. 28492–28518.',
    "jurafsky": 'D. Jurafsky and J. H. Martin, *Speech and Language Processing*, 3rd ed. draft. [Online]. Available: `https://web.stanford.edu/~jurafsky/slp3/` ' + VISITED + ".",
    "xvector": 'D. Snyder, D. Garcia-Romero, G. Sell, D. Povey, and S. Khudanpur, "X-vectors: Robust DNN embeddings for speaker recognition," in *Proc. IEEE Int. Conf. Acoustics, Speech and Signal Processing (ICASSP)*, Calgary, Canada, 2018, pp. 5329–5333.',
    "fiscus": 'J. G. Fiscus, J. Ajot, M. Michel, and J. S. Garofolo, "The Rich Transcription 2006 Spring Meeting Recognition Evaluation," in *Machine Learning for Multimodal Interaction (MLMI 2006)*, Lecture Notes in Computer Science, vol. 4299. Springer, 2006, pp. 309–322.',
    "rag": 'P. Lewis, E. Perez, A. Piktus, F. Petroni, V. Karpukhin, N. Goyal, H. Küttler, M. Lewis, W. Yih, T. Rocktäschel, S. Riedel, and D. Kiela, "Retrieval-augmented generation for knowledge-intensive NLP tasks," in *Advances in Neural Information Processing Systems 33 (NeurIPS 2020)*, 2020, pp. 9459–9474.',
    "e5": 'L. Wang, N. Yang, X. Huang, B. Jiao, L. Yang, D. Jiang, R. Majumder, and F. Wei, "Text embeddings by weakly-supervised contrastive pre-training," arXiv:2212.03533, 2022.',
    "me5": 'L. Wang, N. Yang, X. Huang, L. Yang, R. Majumder, and F. Wei, "Multilingual E5 text embeddings: A technical report," arXiv:2402.05672, 2024.',
    "hnsw": 'Y. A. Malkov and D. A. Yashunin, "Efficient and robust approximate nearest neighbor search using hierarchical navigable small world graphs," *IEEE Transactions on Pattern Analysis and Machine Intelligence*, vol. 42, no. 4, pp. 824–836, 2020.',
    "pgvector": 'pgvector contributors, "pgvector: Open-source vector similarity search for Postgres." [Online]. Available: `https://github.com/pgvector/pgvector` ' + VISITED + ".",
    "bm25": 'S. Robertson and H. Zaragoza, "The probabilistic relevance framework: BM25 and beyond," *Foundations and Trends in Information Retrieval*, vol. 3, no. 4, pp. 333–389, 2009.',
    "pg-fts": 'The PostgreSQL Global Development Group, "PostgreSQL 16 Documentation, Chapter 12: Full Text Search." [Online]. Available: `https://www.postgresql.org/docs/16/textsearch.html` ' + VISITED + ".",
    "rrf": 'G. V. Cormack, C. L. A. Clarke, and S. Büttcher, "Reciprocal rank fusion outperforms Condorcet and individual rank learning methods," in *Proc. 32nd Int. ACM SIGIR Conf. Research and Development in Information Retrieval*, Boston, MA, USA, 2009, pp. 758–759.',
    "ragas": 'S. Es, J. James, L. Espinosa-Anke, and S. Schockaert, "RAGAS: Automated evaluation of retrieval augmented generation," in *Proc. 18th Conf. European Chapter of the Association for Computational Linguistics: System Demonstrations (EACL)*, St. Julians, Malta, 2024, pp. 150–158.',
    "react": 'S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, and Y. Cao, "ReAct: Synergizing reasoning and acting in language models," in *Proc. 11th Int. Conf. Learning Representations (ICLR)*, Kigali, Rwanda, 2023.',
    "langgraph": 'LangChain, "LangGraph." [Online]. Available: `https://github.com/langchain-ai/langgraph` ' + VISITED + ".",
    "greshake": 'K. Greshake, S. Abdelnabi, S. Mishra, C. Endres, T. Holz, and M. Fritz, "Not what you\'ve signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection," in *Proc. 16th ACM Workshop on Artificial Intelligence and Security (AISec)*, Copenhagen, Denmark, 2023, pp. 79–90.',
    "owasp-llm": 'OWASP Foundation, "OWASP Top 10 for Large Language Model Applications, version 2025." [Online]. Available: `https://genai.owasp.org/llm-top-10/` ' + VISITED + ".",
    "kung": 'H. T. Kung and J. T. Robinson, "On optimistic methods for concurrency control," *ACM Transactions on Database Systems*, vol. 6, no. 2, pp. 213–226, 1981.',
    "gof": "E. Gamma, R. Helm, R. Johnson, and J. Vlissides, *Design Patterns: Elements of Reusable Object-Oriented Software*. Addison-Wesley, 1994.",
    "harel": 'D. Harel, "Statecharts: A visual formalism for complex systems," *Science of Computer Programming*, vol. 8, no. 3, pp. 231–274, 1987.',
    "richardson": "C. Richardson, *Microservices Patterns: With Examples in Java*. Manning Publications, 2018.",
    "kleppmann": "M. Kleppmann, *Designing Data-Intensive Applications*. O'Reilly Media, 2017.",
    "fowler": "M. Fowler, *Patterns of Enterprise Application Architecture*. Addison-Wesley, 2002.",
    "evans": "E. Evans, *Domain-Driven Design: Tackling Complexity in the Heart of Software*. Addison-Wesley, 2003.",
    "fastapi": 'S. Ramírez, "FastAPI." [Online]. Available: `https://fastapi.tiangolo.com` ' + VISITED + ".",
    "nextjs": 'Vercel, "Next.js Documentation." [Online]. Available: `https://nextjs.org/docs` ' + VISITED + ".",
    "react-docs": 'Meta Open Source, "React." [Online]. Available: `https://react.dev` ' + VISITED + ".",
    "sqlalchemy": 'SQLAlchemy authors and contributors, "SQLAlchemy 2.1 Documentation." [Online]. Available: `https://docs.sqlalchemy.org/en/21/` ' + VISITED + ".",
    "redis": 'Redis Ltd., "Redis Documentation." [Online]. Available: `https://redis.io/docs/latest/` ' + VISITED + ".",
    "celery": 'Celery Project, "Celery — Distributed Task Queue." [Online]. Available: `https://docs.celeryq.dev/en/stable/` ' + VISITED + ".",
    "gemini": 'Google, "Gemini API documentation." [Online]. Available: `https://ai.google.dev/gemini-api/docs` ' + VISITED + ".",
    "openai": 'OpenAI, "OpenAI API documentation." [Online]. Available: `https://platform.openai.com/docs` ' + VISITED + ".",
    "sse": 'WHATWG, "HTML Living Standard, Section 9.2: Server-sent events." [Online]. Available: `https://html.spec.whatwg.org/multipage/server-sent-events.html` ' + VISITED + ".",
    "mediarecorder": 'W3C, "MediaStream Recording," W3C Working Draft. [Online]. Available: `https://www.w3.org/TR/mediastream-recording/` ' + VISITED + ".",
    "jwt": 'M. Jones, J. Bradley, and N. Sakimura, "JSON Web Token (JWT)," RFC 7519, Internet Engineering Task Force, May 2015.',
    "bcrypt": 'N. Provos and D. Mazières, "A future-adaptable password scheme," in *Proc. 1999 USENIX Annual Technical Conference, FREENIX Track*, Monterey, CA, USA, 1999, pp. 81–91.',
    "compose": 'Docker Inc., "Docker Compose Documentation." [Online]. Available: `https://docs.docker.com/compose/` ' + VISITED + ".",
    "nginx": 'NGINX, "nginx documentation." [Online]. Available: `https://nginx.org/en/docs/` ' + VISITED + ".",
    "chen": 'P. P.-S. Chen, "The entity-relationship model — toward a unified view of data," *ACM Transactions on Database Systems*, vol. 1, no. 1, pp. 9–36, 1976.',
    "myers": "G. J. Myers, C. Sandler, and T. Badgett, *The Art of Software Testing*, 3rd ed. John Wiley & Sons, 2011.",
    "iso29119": "ISO/IEC/IEEE 29119-3:2021, *Software and systems engineering — Software testing — Part 3: Test documentation*. International Organization for Standardization, 2021.",
}

CITE_RE = re.compile(r"\[@([a-z0-9-]+)\]|(?<![\\\w`])\[(\d+)\](?![(`])")
EXCLUDED = {"65-mot-so-luu-y-ve-tai-lieu-tham-khao.md", "70-tai-lieu-tham-khao.md"}


def book_files() -> list[Path]:
    """Return the book chapters in reading order, excluding non-cited pages.

    Returns:
        Markdown files whose name starts with a digit, sorted by name.
    """
    return [p for p in sorted(BOOK_DIR.glob("[0-9]*.md")) if p.name not in EXCLUDED]


def load_previous_numbers() -> dict[int, str]:
    """Load the number-to-key map written by the previous run.

    Returns:
        Mapping from a printed citation number to its reference key.
    """
    if not STATE_FILE.exists():
        return {}
    data: dict[str, str] = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {int(number): key for number, key in data.items()}


def main() -> int:
    """Renumber citations by first appearance and rewrite the reference list.

    Returns:
        Process exit code: 0 on success, 1 when a citation has no reference entry.

    Raises:
        KeyError: Never; unknown keys are reported and produce exit code 1.
    """
    previous = load_previous_numbers()
    order: list[str] = []
    unknown: set[str] = set()
    texts = {path: path.read_text(encoding="utf-8") for path in book_files()}

    def key_of(match: re.Match[str]) -> str | None:
        if match.group(1):
            return match.group(1)
        return previous.get(int(match.group(2)))

    for text in texts.values():
        for match in CITE_RE.finditer(text):
            key = key_of(match)
            if key is None:
                continue
            if key not in REFERENCES:
                unknown.add(key)
            elif key not in order:
                order.append(key)

    if unknown:
        print("Unknown citation keys: " + ", ".join(sorted(unknown)), file=sys.stderr)
        return 1

    number = {key: index + 1 for index, key in enumerate(order)}
    for path, text in texts.items():
        def replace(match: re.Match[str]) -> str:
            key = key_of(match)
            return match.group(0) if key is None else f"[{number[key]}]"

        path.write_text(CITE_RE.sub(replace, text), encoding="utf-8")

    unused = sorted(set(REFERENCES) - set(order))
    lines = [
        '<div align="center">',
        "",
        "# TÀI LIỆU THAM KHẢO",
        "",
        "</div>",
        "",
        "<!-- Sinh tự động bởi scripts/references.py theo thứ tự trích dẫn đầu tiên (IEEE). Không sửa tay; sửa REFERENCES trong script rồi chạy lại. -->",
        "",
    ]
    lines += [f"\\[{number[key]}\\] {REFERENCES[key]}\n" for key in order]
    lines += [
        "---",
        "",
        "[Trang trước: Một số lưu ý về tài liệu tham khảo](65-mot-so-luu-y-ve-tai-lieu-tham-khao.md) | [Trang sau: Phụ lục](80-phu-luc.md)",
        "",
    ]
    (BOOK_DIR / "70-tai-lieu-tham-khao.md").write_text("\n".join(lines), encoding="utf-8")
    STATE_FILE.write_text(
        json.dumps({str(n): k for k, n in number.items()}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"{len(order)} references numbered; unused entries: {', '.join(unused) or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
