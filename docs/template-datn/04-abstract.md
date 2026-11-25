<div align="center">

# ABSTRACT

</div>

<!-- Mục không bắt buộc theo mẫu. Nếu giữ, phải có đủ nội dung như phần Tóm tắt và đúng ngữ pháp tiếng Anh. -->

After a meeting, participants usually replay the recording to write the minutes, collect decisions and identify action items, which is slow and error-prone. Most existing AI note-taking products are closed services with uneven support for Vietnamese, and when an AI assistant edits content directly, users can hardly verify or undo the change. This thesis builds a web application for Vietnamese meetings in which every AI answer cites the transcript passage and its timestamp, and every data change suggested by the AI must be approved by a human. The chosen approach relies on a cloud speech recognition and speaker diarization service (Gladia) and on a large language model (Gemini or OpenAI) accessed through APIs instead of self-hosted GPU models, so that the self-hosted part runs on a single CPU server. The system consists of a Next.js frontend, a FastAPI business service, a FastAPI AI service and a Celery queue; recordings are processed in the background through a transactional outbox, and transcripts are indexed in PostgreSQL with pgvector for hybrid retrieval that fuses vector and full-text ranking. The main contributions are a ReAct meeting assistant agent that can only create proposals and acts through a delegated token scoped to one meeting, a versioned transcript command layer with optimistic concurrency and undo, a background pipeline that survives broker outages, and a single authorization point shared by the user interface, background jobs and the agent. The product implements upload, transcription, summarization, editing, cited question answering, minutes export, sharing and payment, and passes 578 automated tests.

---

[Trang trước: Tóm tắt nội dung đồ án](03-tom-tat-noi-dung-do-an.md) | [Trang sau: Mục lục](05-muc-luc.md)
