# Độ phủ bộ autotest UI

Sinh tự động bởi `python3 -m scripts.ui_autotest.build`; không sửa tay.

## 1. Tóm tắt

- Yêu cầu trong SRS: 415 (FR, FR-UI, NFR).
- Có ít nhất một test case: 299.
- Ngoài phạm vi bộ UI, có lý do: 114 (mục 4).
- Chưa phủ và chưa có lý do: 2 (FR-AGENT-24, FR-UI-TRS-19).
- Tổng số test case: 359.

| Nhóm | Số ca | Ưu tiên H | Ưu tiên M | Ưu tiên L |
|---|---|---|---|---|
| LGN | 12 | 5 | 5 | 2 |
| REG | 15 | 3 | 5 | 7 |
| SHL | 14 | 5 | 6 | 3 |
| PRF | 13 | 5 | 4 | 4 |
| X | 11 | 0 | 9 | 2 |
| DSH | 13 | 4 | 9 | 0 |
| PRJ | 10 | 5 | 2 | 3 |
| UPL | 14 | 5 | 4 | 5 |
| MTG | 12 | 6 | 6 | 0 |
| LIV | 23 | 11 | 9 | 3 |
| PRG | 11 | 6 | 4 | 1 |
| RED | 12 | 7 | 5 | 0 |
| PLY | 13 | 4 | 6 | 3 |
| TRS | 24 | 8 | 11 | 5 |
| SUM | 12 | 5 | 5 | 2 |
| HST | 11 | 4 | 5 | 2 |
| EXP | 13 | 7 | 4 | 2 |
| ART | 8 | 4 | 3 | 1 |
| AST | 43 | 24 | 17 | 2 |
| SHR | 15 | 8 | 6 | 1 |
| BIL | 19 | 9 | 8 | 2 |
| API | 41 | 14 | 26 | 1 |

Môi trường: any=291, heavy=1, mic=21, mock=2, ops=6, prod=3, real=35.
Kỹ thuật thiết kế: BVA=36, DT=41, EG=25, EP=99, SC=65, SEC=34, ST=59.
Ca gắn khiếm khuyết đã biết (`KD:`), kỳ vọng thất bại tới khi sửa: 0 ().

## 2. Yêu cầu tới test case

| Yêu cầu | Test case |
|---|---|
| FR-AGENT-01 | AST-10 |
| FR-AGENT-02 | AST-17, AST-25, AST-26 |
| FR-AGENT-03 | AST-11, AST-13, AST-14, AST-15, AST-16, AST-25, API-33 |
| FR-AGENT-04 | HST-09, AST-12 |
| FR-AGENT-05 | ART-02, ART-04, ART-05, ART-06, ART-08, AST-27 |
| FR-AGENT-07 | AST-03, AST-10 |
| FR-AGENT-08 | AST-01, AST-02, AST-17, AST-23, API-12, API-20 |
| FR-AGENT-09 | API-33 |
| FR-AGENT-10 | ART-02, API-20 |
| FR-AGENT-13 | AST-34, AST-35 |
| FR-AGENT-14 | RED-05, AST-40 |
| FR-AGENT-15 | AST-40 |
| FR-AGENT-16 | AST-29, AST-35, AST-41 |
| FR-AGENT-17 | AST-36 |
| FR-AGENT-18 | AST-29, AST-30, AST-37, AST-38, AST-39, AST-40 |
| FR-AGENT-19 | AST-30 |
| FR-AGENT-20 | AST-31, AST-32, AST-37, AST-39 |
| FR-AGENT-21 | AST-33 |
| FR-AGENT-23 | AST-41, AST-42, AST-43 |
| FR-AI-03 | MTG-04 |
| FR-AI-04 | MTG-04 |
| FR-AI-05 | BIL-16 |
| FR-AI-06 | MTG-05, MTG-12 |
| FR-AI-07 | MTG-11, MTG-12 |
| FR-AUD-01 | UPL-04, UPL-06, UPL-07, UPL-13, API-24 |
| FR-AUD-02 | API-25 |
| FR-AUD-03 | UPL-04 |
| FR-AUD-04 | PLY-02, API-26 |
| FR-AUD-06 | MTG-05 |
| FR-AUD-07 | API-34 |
| FR-AUTH-01 | REG-02, REG-03, REG-12, REG-15, API-01 |
| FR-AUTH-02 | LGN-02, LGN-03, LGN-04, LGN-12, API-02 |
| FR-AUTH-03 | PRF-13, API-03 |
| FR-AUTH-04 | API-04 |
| FR-AUTH-05 | SHL-08, SHL-09 |
| FR-AUTH-06 | SHL-02 |
| FR-AUTH-07 | API-04 |
| FR-AUTH-08 | SHL-03, SHL-06 |
| FR-EXP-01 | EXP-01, EXP-02, EXP-03, EXP-04, EXP-05, EXP-06, API-21 |
| FR-EXP-02 | EXP-07, EXP-08, EXP-09, EXP-11 |
| FR-EXP-03 | RED-03 |
| FR-MTG-01 | DSH-02, DSH-04, API-10 |
| FR-MTG-02 | API-11 |
| FR-MTG-03 | MTG-01, MTG-03, API-12 |
| FR-OPS-01 | API-28 |
| FR-OPS-02 | API-27 |
| FR-PLAN-01 | BIL-02, API-30 |
| FR-PLAN-02 | BIL-01, API-30 |
| FR-PLAN-03 | BIL-06, BIL-07, API-22 |
| FR-PLAN-04 | BIL-19 |
| FR-PLAN-05 | BIL-09, BIL-11 |
| FR-PLAN-06 | UPL-11 |
| FR-PLAN-07 | BIL-09 |
| FR-PLAN-08 | BIL-10, BIL-12, API-23 |
| FR-PROC-01 | MTG-04, API-13, API-14 |
| FR-PROC-02 | MTG-05, MTG-06, API-14 |
| FR-PROC-05 | API-13 |
| FR-PROC-06 | DSH-12, MTG-04 |
| FR-PROC-08 | PRG-03, PRG-07, PRG-08, PRG-09, PRG-10 |
| FR-PROC-09 | PRG-04 |
| FR-PROC-10 | LIV-19, PRG-01, PRG-06 |
| FR-PROC-11 | PRG-02, PRG-05 |
| FR-PROJ-01 | PRJ-02, PRJ-09, API-06 |
| FR-PROJ-02 | API-07 |
| FR-PROJ-03 | API-08 |
| FR-PROJ-04 | PRJ-08, TRS-19, API-09 |
| FR-PROJ-05 | PRJ-03, PRJ-10 |
| FR-RAG-01 | AST-05, AST-22, SHR-13 |
| FR-RAG-03 | AST-03, AST-04 |
| FR-RAG-04 | AST-06 |
| FR-RAG-06 | AST-18 |
| FR-RAG-07 | AST-07 |
| FR-RAG-08 | AST-19, AST-20, API-31 |
| FR-REC-01 | LIV-02 |
| FR-REC-02 | LIV-04, LIV-12 |
| FR-REC-03 | LIV-07, LIV-08 |
| FR-REC-04 | LIV-13, LIV-22 |
| FR-REC-05 | LIV-09 |
| FR-REC-06 | LIV-22 |
| FR-REC-07 | LIV-10, LIV-11, LIV-13 |
| FR-REC-08 | LIV-12 |
| FR-REC-09 | LIV-19 |
| FR-REC-10 | LIV-14, LIV-21, LIV-23 |
| FR-REC-11 | LIV-15 |
| FR-REC-12 | LIV-16, LIV-17 |
| FR-REC-13 | LIV-18, PRG-05 |
| FR-REC-14 | LIV-03 |
| FR-REV-01 | TRS-21, HST-03 |
| FR-REV-02 | TRS-17, API-16 |
| FR-REV-03 | HST-04, HST-05, HST-11 |
| FR-REV-04 | HST-03 |
| FR-SHARE-01 | SHR-01, SHR-02, SHR-04, SHR-10, SHR-15, API-18 |
| FR-SHARE-02 | SHL-07, SHR-05, SHR-07, SHR-08 |
| FR-SHARE-03 | EXP-11, SHR-05, SHR-06, SHR-12, API-19, API-29 |
| FR-SHARE-04 | SHR-09, API-17, API-18 |
| FR-SHARE-05 | SHR-14, API-41 |
| FR-SUM-01 | SUM-01 |
| FR-SUM-02 | SUM-01, API-15 |
| FR-SUM-03 | SUM-01, SUM-02 |
| FR-SUM-04 | SUM-11, SUM-12, API-15 |
| FR-SUM-05 | SUM-03, SUM-04, SUM-06, SUM-07, AST-26 |
| FR-SUM-06 | API-15 |
| FR-SUM-07 | SUM-08 |
| FR-TR-01 | TRS-01 |
| FR-TR-02 | TRS-06, TRS-09, TRS-22 |
| FR-TR-03 | TRS-10, API-32 |
| FR-TR-04 | TRS-15 |
| FR-TR-05 | PLY-03, PLY-04 |
| FR-TR-06 | TRS-21, SUM-03, HST-11 |
| FR-TR-07 | API-16 |
| FR-TR-08 | TRS-17 |
| FR-TR-09 | TRS-02 |
| FR-TR-10 | RED-01, RED-06, RED-07, RED-08, RED-09, RED-10, RED-11, RED-12 |
| FR-TR-11 | RED-02, RED-03, RED-04, RED-05 |
| FR-UI-ART-01 | ART-01, ART-02, ART-07 |
| FR-UI-ART-02 | ART-03, ART-08 |
| FR-UI-ART-03 | ART-04, ART-05, ART-06 |
| FR-UI-ART-04 | AST-27 |
| FR-UI-AST-01 | AST-01, AST-02, AST-08, AST-09 |
| FR-UI-AST-02 | AST-01, AST-02, AST-28 |
| FR-UI-AST-03 | AST-03, AST-04, AST-05, AST-28 |
| FR-UI-AST-04 | AST-03, AST-06 |
| FR-UI-AST-05 | AST-07 |
| FR-UI-AST-06 | AST-07 |
| FR-UI-AST-07 | AST-10 |
| FR-UI-AST-08 | AST-10, AST-24, AST-29, AST-38 |
| FR-UI-AST-09 | AST-11 |
| FR-UI-AST-10 | AST-12 |
| FR-UI-AST-11 | AST-13 |
| FR-UI-AST-12 | AST-14 |
| FR-UI-AST-13 | AST-15, AST-16 |
| FR-UI-AST-14 | AST-17 |
| FR-UI-AST-15 | AST-18 |
| FR-UI-AST-16 | AST-19 |
| FR-UI-AST-17 | AST-22, SHR-13 |
| FR-UI-AST-18 | AST-21 |
| FR-UI-AST-19 | AST-20 |
| FR-UI-AST-20 | AST-23 |
| FR-UI-AST-21 | AST-33 |
| FR-UI-AST-24 | AST-41, AST-42 |
| FR-UI-AST-25 | RED-12 |
| FR-UI-AST-26 | AST-36 |
| FR-UI-AST-27 | AST-34 |
| FR-UI-AST-28 | AST-31 |
| FR-UI-BIL-01 | UPL-11, BIL-01, BIL-15, BIL-17 |
| FR-UI-BIL-02 | BIL-02 |
| FR-UI-BIL-03 | BIL-02, BIL-03 |
| FR-UI-BIL-04 | BIL-04, BIL-15 |
| FR-UI-BIL-05 | BIL-05 |
| FR-UI-BIL-06 | BIL-06 |
| FR-UI-BIL-07 | BIL-08 |
| FR-UI-BIL-08 | BIL-09 |
| FR-UI-BIL-09 | BIL-13 |
| FR-UI-BIL-10 | BIL-16 |
| FR-UI-BIL-11 | BIL-14 |
| FR-UI-DSH-01 | DSH-01 |
| FR-UI-DSH-02 | DSH-02, DSH-03, DSH-04, DSH-10, MTG-11 |
| FR-UI-DSH-03 | DSH-05 |
| FR-UI-DSH-04 | DSH-06, DSH-07 |
| FR-UI-DSH-05 | DSH-08, DSH-09, DSH-10 |
| FR-UI-DSH-06 | DSH-09, DSH-11 |
| FR-UI-DSH-07 | DSH-12 |
| FR-UI-DSH-08 | DSH-13 |
| FR-UI-EXP-01 | EXP-01 |
| FR-UI-EXP-02 | EXP-02, EXP-12 |
| FR-UI-EXP-03 | EXP-07, EXP-08, EXP-10 |
| FR-UI-EXP-04 | EXP-02, EXP-03, EXP-04, EXP-05, EXP-06 |
| FR-UI-EXP-05 | EXP-13 |
| FR-UI-HST-01 | X-07, HST-01 |
| FR-UI-HST-02 | HST-02, HST-10 |
| FR-UI-HST-03 | HST-03, HST-06, HST-09 |
| FR-UI-HST-04 | HST-04, HST-06, HST-07, HST-08 |
| FR-UI-HST-05 | HST-05 |
| FR-UI-HST-06 | HST-07 |
| FR-UI-LGN-01 | LGN-01, LGN-11 |
| FR-UI-LGN-02 | LGN-10 |
| FR-UI-LGN-03 | LGN-02, LGN-07, LGN-08, LGN-09 |
| FR-UI-LGN-04 | LGN-03, LGN-04, X-01 |
| FR-UI-LGN-05 | LGN-05, LGN-06 |
| FR-UI-LIV-01 | LIV-01 |
| FR-UI-LIV-02 | LIV-02, LIV-06 |
| FR-UI-LIV-03 | LIV-03 |
| FR-UI-LIV-04 | LIV-04 |
| FR-UI-LIV-05 | LIV-05 |
| FR-UI-LIV-06 | LIV-20 |
| FR-UI-LIV-07 | LIV-07 |
| FR-UI-LIV-08 | LIV-08 |
| FR-UI-LIV-09 | LIV-09 |
| FR-UI-LIV-10 | LIV-10 |
| FR-UI-LIV-11 | LIV-11, LIV-12 |
| FR-UI-LIV-12 | LIV-23 |
| FR-UI-LIV-13 | LIV-16, LIV-17 |
| FR-UI-LIV-14 | LIV-15 |
| FR-UI-MTG-01 | MTG-01, MTG-02 |
| FR-UI-MTG-02 | MTG-03, API-12 |
| FR-UI-MTG-03 | MTG-04, PRG-01 |
| FR-UI-MTG-04 | MTG-05, MTG-06 |
| FR-UI-MTG-05 | MTG-07, MTG-08 |
| FR-UI-MTG-06 | MTG-09 |
| FR-UI-MTG-07 | MTG-10 |
| FR-UI-MTG-09 | LIV-18 |
| FR-UI-MTG-10 | LIV-18, PRG-02, PRG-03, PRG-11 |
| FR-UI-MTG-11 | LIV-18 |
| FR-UI-PLY-01 | PLY-01, PLY-03, PLY-13 |
| FR-UI-PLY-02 | PLY-02, PLY-12 |
| FR-UI-PLY-03 | PLY-04, PLY-05, PLY-06 |
| FR-UI-PLY-04 | PLY-07, PLY-08, PLY-09, AST-06 |
| FR-UI-PLY-05 | PLY-10 |
| FR-UI-PLY-06 | PLY-11 |
| FR-UI-PRF-01 | PRF-01 |
| FR-UI-PRF-02 | PRF-02 |
| FR-UI-PRF-03 | PRF-03, PRF-04, PRF-05, PRF-06, PRF-07 |
| FR-UI-PRF-04 | PRF-01 |
| FR-UI-PRF-05 | PRF-08, PRF-09 |
| FR-UI-PRF-06 | PRF-10 |
| FR-UI-PRF-07 | PRF-11, PRF-12 |
| FR-UI-PRJ-01 | PRJ-01 |
| FR-UI-PRJ-02 | PRJ-03 |
| FR-UI-PRJ-03 | PRJ-02, PRJ-04, PRJ-05 |
| FR-UI-PRJ-04 | PRJ-02 |
| FR-UI-PRJ-05 | PRJ-06, PRJ-07 |
| FR-UI-PRJ-06 | PRJ-08 |
| FR-UI-PRJ-07 | PRJ-01, PRJ-09, PRJ-10 |
| FR-UI-REG-01 | REG-01, REG-14 |
| FR-UI-REG-02 | REG-02, REG-15 |
| FR-UI-REG-03 | REG-03, REG-12, X-01 |
| FR-UI-REG-04 | REG-04, REG-05, REG-06, REG-07, REG-08, REG-09, REG-10, REG-11 |
| FR-UI-REG-05 | REG-13 |
| FR-UI-SHL-01 | LGN-02, SHL-01, SHL-10, SHL-11 |
| FR-UI-SHL-02 | SHL-02 |
| FR-UI-SHL-03 | SHL-03, SHL-04, SHL-05, SHL-06 |
| FR-UI-SHL-04 | SHL-07 |
| FR-UI-SHL-05 | SHL-03 |
| FR-UI-SHL-06 | SHL-08, SHL-13, BIL-18 |
| FR-UI-SHL-07 | SHL-14 |
| FR-UI-SHL-08 | SHL-12 |
| FR-UI-SHL-09 | SHR-05 |
| FR-UI-SHR-01 | SHR-01 |
| FR-UI-SHR-02 | SHR-02 |
| FR-UI-SHR-03 | SHR-03 |
| FR-UI-SHR-04 | SHR-04 |
| FR-UI-SHR-05 | SHR-05 |
| FR-UI-SHR-06 | SHR-06 |
| FR-UI-SHR-07 | SHR-07, SHR-08 |
| FR-UI-SHR-08 | SHR-10, SHR-11 |
| FR-UI-SHR-09 | SHR-09 |
| FR-UI-SHR-10 | MTG-03, SHR-15 |
| FR-UI-SHR-12 | RED-04 |
| FR-UI-SUM-01 | SUM-01 |
| FR-UI-SUM-02 | MTG-10 |
| FR-UI-SUM-03 | SUM-03 |
| FR-UI-SUM-04 | SUM-04, SUM-05 |
| FR-UI-SUM-05 | SUM-02 |
| FR-UI-SUM-06 | SUM-06, SUM-07 |
| FR-UI-SUM-07 | SUM-08 |
| FR-UI-SUM-08 | SUM-11, SUM-12 |
| FR-UI-SUM-09 | SUM-09, SUM-10 |
| FR-UI-TRS-01 | PLY-07, TRS-01, TRS-19 |
| FR-UI-TRS-02 | TRS-02, TRS-03, TRS-04 |
| FR-UI-TRS-03 | PLY-11, TRS-05 |
| FR-UI-TRS-04 | TRS-06, TRS-07, TRS-08 |
| FR-UI-TRS-05 | TRS-09 |
| FR-UI-TRS-06 | TRS-10, TRS-11 |
| FR-UI-TRS-07 | TRS-10, TRS-12, TRS-13, TRS-14, TRS-23 |
| FR-UI-TRS-08 | TRS-15, TRS-16, TRS-24 |
| FR-UI-TRS-09 | TRS-17 |
| FR-UI-TRS-10 | TRS-18 |
| FR-UI-TRS-11 | TRS-15 |
| FR-UI-TRS-12 | TRS-20 |
| FR-UI-UPL-01 | UPL-01 |
| FR-UI-UPL-02 | UPL-02, UPL-03 |
| FR-UI-UPL-03 | UPL-04, UPL-05, MTG-04 |
| FR-UI-UPL-04 | X-01, UPL-06, UPL-07, UPL-11, API-24 |
| FR-UI-UPL-05 | UPL-08 |
| FR-UI-UPL-06 | UPL-09, UPL-10 |
| FR-UI-UPL-07 | UPL-12, UPL-14 |
| FR-UI-X-01 | X-01 |
| FR-UI-X-02 | X-02, TRS-23, TRS-24 |
| FR-UI-X-03 | X-03, X-04, X-05, X-06, X-07 |
| FR-UI-X-04 | X-08 |
| FR-UI-X-05 | X-09 |
| FR-UI-X-06 | X-10 |
| FR-UI-X-07 | X-11 |
| FR-USER-01 | PRF-02, API-05 |
| FR-USER-02 | PRF-08, PRF-10, PRF-13 |
| NFR-AIQ-08 | AST-21 |
| NFR-CMP-01 | X-08 |
| NFR-REL-01 | API-28 |
| NFR-SEC-03 | BIL-12 |
| NFR-SEC-05 | PRG-10 |
| NFR-SEC-06 | BIL-08 |
| NFR-SEC-08 | MTG-08, PRG-09, TRS-18, SHR-12, API-10, API-19, API-21, API-25, API-29 |
| NFR-SEC-09 | API-02, API-35, API-37, API-38, API-39, API-40 |
| NFR-SEC-12 | API-36 |
| NFR-SEC-13 | TRS-22, AST-21 |
| NFR-USE-01 | X-01 |
| NFR-USE-02 | MTG-05 |
| NFR-USE-03 | X-09, X-11 |
| NFR-USE-04 | AST-11 |

## 3. Test case tới yêu cầu

| Test case | Yêu cầu |
|---|---|
| LGN-01 | FR-UI-LGN-01 |
| LGN-02 | FR-AUTH-02, FR-UI-LGN-03, FR-UI-SHL-01 |
| LGN-03 | FR-AUTH-02, FR-UI-LGN-04 |
| LGN-04 | FR-AUTH-02, FR-UI-LGN-04 |
| LGN-05 | FR-UI-LGN-05 |
| LGN-06 | FR-UI-LGN-05 |
| LGN-07 | FR-UI-LGN-03 |
| LGN-08 | FR-UI-LGN-03 |
| LGN-09 | FR-UI-LGN-03 |
| LGN-10 | FR-UI-LGN-02 |
| LGN-11 | FR-UI-LGN-01 |
| LGN-12 | FR-AUTH-02 |
| REG-01 | FR-UI-REG-01 |
| REG-02 | FR-AUTH-01, FR-UI-REG-02 |
| REG-03 | FR-AUTH-01, FR-UI-REG-03 |
| REG-04 | FR-UI-REG-04 |
| REG-05 | FR-UI-REG-04 |
| REG-06 | FR-UI-REG-04 |
| REG-07 | FR-UI-REG-04 |
| REG-08 | FR-UI-REG-04 |
| REG-09 | FR-UI-REG-04 |
| REG-10 | FR-UI-REG-04 |
| REG-11 | FR-UI-REG-04 |
| REG-12 | FR-AUTH-01, FR-UI-REG-03 |
| REG-13 | FR-UI-REG-05 |
| REG-14 | FR-UI-REG-01 |
| REG-15 | FR-AUTH-01, FR-UI-REG-02 |
| SHL-01 | FR-UI-SHL-01 |
| SHL-02 | FR-AUTH-06, FR-UI-SHL-02 |
| SHL-03 | FR-AUTH-08, FR-UI-SHL-03, FR-UI-SHL-05 |
| SHL-04 | FR-UI-SHL-03 |
| SHL-05 | FR-UI-SHL-03 |
| SHL-06 | FR-UI-SHL-03, FR-AUTH-08 |
| SHL-07 | FR-UI-SHL-04, FR-SHARE-02 |
| SHL-08 | FR-AUTH-05, FR-UI-SHL-06 |
| SHL-09 | FR-AUTH-05 |
| SHL-10 | FR-UI-SHL-01 |
| SHL-11 | FR-UI-SHL-01 |
| SHL-12 | FR-UI-SHL-08 |
| SHL-13 | FR-UI-SHL-06 |
| SHL-14 | FR-UI-SHL-07 |
| PRF-01 | FR-UI-PRF-01, FR-UI-PRF-04 |
| PRF-02 | FR-USER-01, FR-UI-PRF-02 |
| PRF-03 | FR-UI-PRF-03 |
| PRF-04 | FR-UI-PRF-03 |
| PRF-05 | FR-UI-PRF-03 |
| PRF-06 | FR-UI-PRF-03 |
| PRF-07 | FR-UI-PRF-03 |
| PRF-08 | FR-USER-02, FR-UI-PRF-05 |
| PRF-09 | FR-UI-PRF-05 |
| PRF-10 | FR-USER-02, FR-UI-PRF-06 |
| PRF-11 | FR-UI-PRF-07 |
| PRF-12 | FR-UI-PRF-07 |
| PRF-13 | FR-USER-02, FR-AUTH-03 |
| X-01 | FR-UI-X-01, FR-UI-LGN-04, FR-UI-REG-03, FR-UI-UPL-04, NFR-USE-01 |
| X-02 | FR-UI-X-02 |
| X-03 | FR-UI-X-03 |
| X-04 | FR-UI-X-03 |
| X-05 | FR-UI-X-03 |
| X-06 | FR-UI-X-03 |
| X-07 | FR-UI-X-03, FR-UI-HST-01 |
| X-08 | FR-UI-X-04, NFR-CMP-01 |
| X-09 | FR-UI-X-05, NFR-USE-03 |
| X-10 | FR-UI-X-06 |
| X-11 | FR-UI-X-07, NFR-USE-03 |
| DSH-01 | FR-UI-DSH-01 |
| DSH-02 | FR-UI-DSH-02, FR-MTG-01 |
| DSH-03 | FR-UI-DSH-02 |
| DSH-04 | FR-UI-DSH-02, FR-MTG-01 |
| DSH-05 | FR-UI-DSH-03 |
| DSH-06 | FR-UI-DSH-04 |
| DSH-07 | FR-UI-DSH-04 |
| DSH-08 | FR-UI-DSH-05 |
| DSH-09 | FR-UI-DSH-05, FR-UI-DSH-06 |
| DSH-10 | FR-UI-DSH-05, FR-UI-DSH-02 |
| DSH-11 | FR-UI-DSH-06 |
| DSH-12 | FR-UI-DSH-07, FR-PROC-06 |
| DSH-13 | FR-UI-DSH-08 |
| PRJ-01 | FR-UI-PRJ-01, FR-UI-PRJ-07 |
| PRJ-02 | FR-PROJ-01, FR-UI-PRJ-03, FR-UI-PRJ-04 |
| PRJ-03 | FR-PROJ-05, FR-UI-PRJ-02 |
| PRJ-04 | FR-UI-PRJ-03 |
| PRJ-05 | FR-UI-PRJ-03 |
| PRJ-06 | FR-UI-PRJ-05 |
| PRJ-07 | FR-UI-PRJ-05 |
| PRJ-08 | FR-PROJ-04, FR-UI-PRJ-06 |
| PRJ-09 | FR-UI-PRJ-07, FR-PROJ-01 |
| PRJ-10 | FR-PROJ-05, FR-UI-PRJ-07 |
| UPL-01 | FR-UI-UPL-01 |
| UPL-02 | FR-UI-UPL-02 |
| UPL-03 | FR-UI-UPL-02 |
| UPL-04 | FR-AUD-01, FR-AUD-03, FR-UI-UPL-03 |
| UPL-05 | FR-UI-UPL-03 |
| UPL-06 | FR-AUD-01, FR-UI-UPL-04 |
| UPL-07 | FR-AUD-01, FR-UI-UPL-04 |
| UPL-08 | FR-UI-UPL-05 |
| UPL-09 | FR-UI-UPL-06 |
| UPL-10 | FR-UI-UPL-06 |
| UPL-11 | FR-PLAN-06, FR-UI-UPL-04, FR-UI-BIL-01 |
| UPL-12 | FR-UI-UPL-07 |
| UPL-13 | FR-AUD-01 |
| UPL-14 | FR-UI-UPL-07 |
| MTG-01 | FR-UI-MTG-01, FR-MTG-03 |
| MTG-02 | FR-UI-MTG-01 |
| MTG-03 | FR-UI-MTG-02, FR-UI-SHR-10, FR-MTG-03 |
| MTG-04 | FR-PROC-06, FR-UI-MTG-03, FR-UI-UPL-03, FR-AI-03, FR-AI-04, FR-PROC-01 |
| MTG-05 | FR-PROC-02, FR-UI-MTG-04, FR-AUD-06, FR-AI-06, NFR-USE-02 |
| MTG-06 | FR-PROC-02, FR-UI-MTG-04 |
| MTG-07 | FR-UI-MTG-05 |
| MTG-08 | FR-UI-MTG-05, NFR-SEC-08 |
| MTG-09 | FR-UI-MTG-06 |
| MTG-10 | FR-UI-MTG-07, FR-UI-SUM-02 |
| MTG-11 | FR-AI-07, FR-UI-DSH-02 |
| MTG-12 | FR-AI-06, FR-AI-07 |
| LIV-01 | FR-UI-LIV-01 |
| LIV-02 | FR-REC-01, FR-UI-LIV-02 |
| LIV-03 | FR-UI-LIV-03, FR-REC-14 |
| LIV-04 | FR-REC-02, FR-UI-LIV-04 |
| LIV-05 | FR-UI-LIV-05 |
| LIV-06 | FR-UI-LIV-02 |
| LIV-07 | FR-REC-03, FR-UI-LIV-07 |
| LIV-08 | FR-REC-03, FR-UI-LIV-08 |
| LIV-09 | FR-REC-05, FR-UI-LIV-09 |
| LIV-10 | FR-REC-07, FR-UI-LIV-10 |
| LIV-11 | FR-REC-07, FR-UI-LIV-11 |
| LIV-12 | FR-REC-02, FR-REC-08, FR-UI-LIV-11 |
| LIV-13 | FR-REC-07, FR-REC-04 |
| LIV-14 | FR-REC-10 |
| LIV-15 | FR-REC-11, FR-UI-LIV-14 |
| LIV-16 | FR-REC-12, FR-UI-LIV-13 |
| LIV-17 | FR-REC-12, FR-UI-LIV-13 |
| LIV-18 | FR-REC-13, FR-UI-MTG-09, FR-UI-MTG-10, FR-UI-MTG-11 |
| LIV-19 | FR-REC-09, FR-PROC-10 |
| LIV-20 | FR-UI-LIV-06 |
| LIV-21 | FR-REC-10, BR-02 |
| LIV-22 | FR-REC-04, FR-REC-06 |
| LIV-23 | FR-REC-10, FR-UI-LIV-12 |
| PRG-01 | FR-PROC-10, FR-UI-MTG-03 |
| PRG-02 | FR-PROC-11, FR-UI-MTG-10 |
| PRG-03 | FR-PROC-08, FR-UI-MTG-10 |
| PRG-04 | FR-PROC-09 |
| PRG-05 | FR-REC-13, FR-PROC-11 |
| PRG-06 | FR-PROC-10 |
| PRG-07 | FR-PROC-08 |
| PRG-08 | FR-PROC-08 |
| PRG-09 | FR-PROC-08, NFR-SEC-08 |
| PRG-10 | FR-PROC-08, NFR-SEC-05 |
| PRG-11 | FR-UI-MTG-10, BR-10 |
| RED-01 | FR-TR-10, BR-13 |
| RED-02 | FR-TR-11, BR-13 |
| RED-03 | FR-TR-11, FR-EXP-03 |
| RED-04 | FR-UI-SHR-12, FR-TR-11 |
| RED-05 | FR-TR-11, FR-AGENT-14 |
| RED-06 | FR-TR-10, BR-13 |
| RED-07 | FR-TR-10, BR-10 |
| RED-08 | FR-TR-10 |
| RED-09 | FR-TR-10 |
| RED-10 | FR-TR-10 |
| RED-11 | FR-TR-10 |
| RED-12 | FR-TR-10, FR-UI-AST-25 |
| PLY-01 | FR-UI-PLY-01 |
| PLY-02 | FR-UI-PLY-02, FR-AUD-04 |
| PLY-03 | FR-UI-PLY-01, FR-TR-05 |
| PLY-04 | FR-UI-PLY-03, FR-TR-05 |
| PLY-05 | FR-UI-PLY-03 |
| PLY-06 | FR-UI-PLY-03 |
| PLY-07 | FR-UI-PLY-04, FR-UI-TRS-01 |
| PLY-08 | FR-UI-PLY-04 |
| PLY-09 | FR-UI-PLY-04 |
| PLY-10 | FR-UI-PLY-05 |
| PLY-11 | FR-UI-PLY-06, FR-UI-TRS-03 |
| PLY-12 | FR-UI-PLY-02 |
| PLY-13 | FR-UI-PLY-01 |
| TRS-01 | FR-UI-TRS-01, FR-TR-01 |
| TRS-02 | FR-UI-TRS-02, FR-TR-09 |
| TRS-03 | FR-UI-TRS-02 |
| TRS-04 | FR-UI-TRS-02 |
| TRS-05 | FR-UI-TRS-03 |
| TRS-06 | FR-TR-02, FR-UI-TRS-04 |
| TRS-07 | FR-UI-TRS-04 |
| TRS-08 | FR-UI-TRS-04 |
| TRS-09 | FR-UI-TRS-05, FR-TR-02 |
| TRS-10 | FR-TR-03, FR-UI-TRS-06, FR-UI-TRS-07 |
| TRS-11 | FR-UI-TRS-06 |
| TRS-12 | FR-UI-TRS-07 |
| TRS-13 | FR-UI-TRS-07 |
| TRS-14 | FR-UI-TRS-07 |
| TRS-15 | FR-TR-04, FR-UI-TRS-08, FR-UI-TRS-11 |
| TRS-16 | FR-UI-TRS-08 |
| TRS-17 | FR-UI-TRS-09, FR-TR-08, FR-REV-02 |
| TRS-18 | FR-UI-TRS-10, NFR-SEC-08 |
| TRS-19 | FR-UI-TRS-01, FR-PROJ-04 |
| TRS-20 | FR-UI-TRS-12 |
| TRS-21 | FR-TR-06, FR-REV-01 |
| TRS-22 | FR-TR-02, NFR-SEC-13 |
| TRS-23 | FR-UI-X-02, FR-UI-TRS-07 |
| TRS-24 | FR-UI-X-02, FR-UI-TRS-08 |
| SUM-01 | FR-SUM-03, FR-UI-SUM-01, FR-SUM-01, FR-SUM-02 |
| SUM-02 | FR-SUM-03, FR-UI-SUM-05 |
| SUM-03 | FR-SUM-05, FR-UI-SUM-03, FR-TR-06 |
| SUM-04 | FR-SUM-05, FR-UI-SUM-04 |
| SUM-05 | FR-UI-SUM-04 |
| SUM-06 | FR-UI-SUM-06, FR-SUM-05 |
| SUM-07 | FR-UI-SUM-06, FR-SUM-05 |
| SUM-08 | FR-UI-SUM-07, FR-SUM-07 |
| SUM-09 | FR-UI-SUM-09 |
| SUM-10 | FR-UI-SUM-09 |
| SUM-11 | FR-UI-SUM-08, FR-SUM-04 |
| SUM-12 | FR-UI-SUM-08, FR-SUM-04 |
| HST-01 | FR-UI-HST-01 |
| HST-02 | FR-UI-HST-02 |
| HST-03 | FR-REV-01, FR-REV-04, FR-UI-HST-03 |
| HST-04 | FR-REV-03, FR-UI-HST-04 |
| HST-05 | FR-REV-03, FR-UI-HST-05 |
| HST-06 | FR-UI-HST-03, FR-UI-HST-04 |
| HST-07 | FR-UI-HST-04, FR-UI-HST-06 |
| HST-08 | FR-UI-HST-04 |
| HST-09 | FR-AGENT-04, FR-UI-HST-03 |
| HST-10 | FR-UI-HST-02 |
| HST-11 | FR-REV-03, FR-TR-06 |
| EXP-01 | FR-EXP-01, FR-UI-EXP-01 |
| EXP-02 | FR-EXP-01, FR-UI-EXP-02, FR-UI-EXP-04 |
| EXP-03 | FR-EXP-01, FR-UI-EXP-04 |
| EXP-04 | FR-EXP-01, FR-UI-EXP-04 |
| EXP-05 | FR-EXP-01, FR-UI-EXP-04 |
| EXP-06 | FR-EXP-01, FR-UI-EXP-04 |
| EXP-07 | FR-EXP-02, FR-UI-EXP-03 |
| EXP-08 | FR-EXP-02, FR-UI-EXP-03 |
| EXP-09 | FR-EXP-02 |
| EXP-10 | FR-UI-EXP-03 |
| EXP-11 | FR-EXP-02, FR-SHARE-03 |
| EXP-12 | FR-UI-EXP-02 |
| EXP-13 | FR-UI-EXP-05 |
| ART-01 | FR-UI-ART-01 |
| ART-02 | FR-AGENT-05, FR-AGENT-10, FR-UI-ART-01 |
| ART-03 | FR-UI-ART-02 |
| ART-04 | FR-AGENT-05, FR-UI-ART-03 |
| ART-05 | FR-UI-ART-03, FR-AGENT-05 |
| ART-06 | FR-UI-ART-03, FR-AGENT-05 |
| ART-07 | FR-UI-ART-01 |
| ART-08 | FR-AGENT-05, FR-UI-ART-02 |
| AST-01 | FR-UI-AST-01, FR-UI-AST-02, FR-AGENT-08 |
| AST-02 | FR-UI-AST-01, FR-UI-AST-02, FR-AGENT-08 |
| AST-03 | FR-RAG-03, FR-UI-AST-03, FR-UI-AST-04, FR-AGENT-07 |
| AST-04 | FR-RAG-03, FR-UI-AST-03 |
| AST-05 | FR-RAG-01, FR-UI-AST-03 |
| AST-06 | FR-RAG-04, FR-UI-AST-04, FR-UI-PLY-04 |
| AST-07 | FR-RAG-07, FR-UI-AST-05, FR-UI-AST-06 |
| AST-08 | FR-UI-AST-01 |
| AST-09 | FR-UI-AST-01 |
| AST-10 | FR-AGENT-07, FR-UI-AST-07, FR-UI-AST-08, FR-AGENT-01 |
| AST-11 | FR-AGENT-03, FR-UI-AST-09, NFR-USE-04 |
| AST-12 | FR-AGENT-04, FR-UI-AST-10 |
| AST-13 | FR-AGENT-03, FR-UI-AST-11 |
| AST-14 | FR-AGENT-03, FR-UI-AST-12 |
| AST-15 | FR-AGENT-03, FR-UI-AST-13 |
| AST-16 | FR-AGENT-03, FR-UI-AST-13 |
| AST-17 | FR-AGENT-02, FR-UI-AST-14, FR-AGENT-08 |
| AST-18 | FR-RAG-06, FR-UI-AST-15 |
| AST-19 | FR-RAG-08, FR-UI-AST-16 |
| AST-20 | FR-RAG-08, FR-UI-AST-19 |
| AST-21 | FR-UI-AST-18, NFR-SEC-13, NFR-AIQ-08 |
| AST-22 | FR-RAG-01, FR-UI-AST-17 |
| AST-23 | FR-UI-AST-20, FR-AGENT-08 |
| AST-24 | FR-UI-AST-08 |
| AST-25 | FR-AGENT-02, FR-AGENT-03 |
| AST-26 | FR-AGENT-02, FR-SUM-05 |
| AST-27 | FR-AGENT-05, FR-UI-ART-04, UC-12 |
| AST-28 | FR-UI-AST-02, FR-UI-AST-03 |
| AST-29 | FR-AGENT-16, FR-AGENT-18, FR-UI-AST-08 |
| AST-30 | FR-AGENT-19, FR-AGENT-18 |
| AST-31 | FR-AGENT-20, FR-UI-AST-28 |
| AST-32 | FR-AGENT-20, BR-17 |
| AST-33 | FR-AGENT-21, FR-UI-AST-21 |
| AST-34 | FR-AGENT-13, FR-UI-AST-27 |
| AST-35 | FR-AGENT-13, FR-AGENT-16, BR-14 |
| AST-36 | FR-AGENT-17, FR-UI-AST-26, BR-14 |
| AST-37 | FR-AGENT-18, FR-AGENT-20 |
| AST-38 | FR-AGENT-18, FR-UI-AST-08 |
| AST-39 | FR-AGENT-18, FR-AGENT-20 |
| AST-40 | FR-AGENT-15, FR-AGENT-14, FR-AGENT-18 |
| AST-41 | FR-AGENT-23, FR-UI-AST-24, FR-AGENT-16 |
| AST-42 | FR-AGENT-23, FR-UI-AST-24 |
| AST-43 | FR-AGENT-23, BR-15 |
| SHR-01 | FR-SHARE-01, FR-UI-SHR-01 |
| SHR-02 | FR-SHARE-01, FR-UI-SHR-02 |
| SHR-03 | FR-UI-SHR-03 |
| SHR-04 | FR-SHARE-01, FR-UI-SHR-04 |
| SHR-05 | FR-SHARE-02, FR-SHARE-03, FR-UI-SHR-05, FR-UI-SHL-09 |
| SHR-06 | FR-SHARE-03, FR-UI-SHR-06 |
| SHR-07 | FR-SHARE-02, FR-UI-SHR-07 |
| SHR-08 | FR-SHARE-02, FR-UI-SHR-07 |
| SHR-09 | FR-SHARE-04, FR-UI-SHR-09 |
| SHR-10 | FR-UI-SHR-08, FR-SHARE-01 |
| SHR-11 | FR-UI-SHR-08 |
| SHR-12 | FR-SHARE-03, NFR-SEC-08 |
| SHR-13 | FR-RAG-01, FR-UI-AST-17 |
| SHR-14 | FR-SHARE-05 |
| SHR-15 | FR-SHARE-01, FR-UI-SHR-10 |
| BIL-01 | FR-PLAN-02, FR-UI-BIL-01 |
| BIL-02 | FR-PLAN-01, FR-UI-BIL-02, FR-UI-BIL-03 |
| BIL-03 | FR-UI-BIL-03 |
| BIL-04 | FR-UI-BIL-04 |
| BIL-05 | FR-UI-BIL-05 |
| BIL-06 | FR-PLAN-03, FR-UI-BIL-06 |
| BIL-07 | FR-PLAN-03 |
| BIL-08 | FR-UI-BIL-07, NFR-SEC-06 |
| BIL-09 | FR-PLAN-05, FR-PLAN-07, FR-UI-BIL-08 |
| BIL-10 | FR-PLAN-08 |
| BIL-11 | FR-PLAN-05 |
| BIL-12 | FR-PLAN-08, NFR-SEC-03 |
| BIL-13 | FR-UI-BIL-09 |
| BIL-14 | FR-UI-BIL-11 |
| BIL-15 | FR-UI-BIL-01, FR-UI-BIL-04 |
| BIL-16 | FR-UI-BIL-10, FR-AI-05 |
| BIL-17 | FR-UI-BIL-01 |
| BIL-18 | FR-UI-SHL-06 |
| BIL-19 | FR-PLAN-04 |
| API-01 | FR-AUTH-01 |
| API-02 | FR-AUTH-02, NFR-SEC-09 |
| API-03 | FR-AUTH-03 |
| API-04 | FR-AUTH-04, FR-AUTH-07 |
| API-05 | FR-USER-01 |
| API-06 | FR-PROJ-01 |
| API-07 | FR-PROJ-02 |
| API-08 | FR-PROJ-03 |
| API-09 | FR-PROJ-04 |
| API-10 | FR-MTG-01, NFR-SEC-08 |
| API-11 | FR-MTG-02 |
| API-12 | FR-MTG-03, FR-AGENT-08, FR-UI-MTG-02 |
| API-13 | FR-PROC-05, FR-PROC-01 |
| API-14 | FR-PROC-01, FR-PROC-02 |
| API-15 | FR-SUM-04, FR-SUM-06, FR-SUM-02 |
| API-16 | FR-TR-07, FR-REV-02 |
| API-17 | FR-SHARE-04 |
| API-18 | FR-SHARE-04, FR-SHARE-01 |
| API-19 | FR-SHARE-03, NFR-SEC-08 |
| API-20 | FR-AGENT-10, FR-AGENT-08 |
| API-21 | FR-EXP-01, NFR-SEC-08 |
| API-22 | FR-PLAN-03 |
| API-23 | FR-PLAN-08 |
| API-24 | FR-AUD-01, FR-UI-UPL-04 |
| API-25 | FR-AUD-02, NFR-SEC-08 |
| API-26 | FR-AUD-04 |
| API-27 | FR-OPS-02 |
| API-28 | FR-OPS-01, NFR-REL-01 |
| API-29 | NFR-SEC-08, FR-SHARE-03 |
| API-30 | FR-PLAN-02, FR-PLAN-01 |
| API-31 | FR-RAG-08 |
| API-32 | FR-TR-03 |
| API-33 | FR-AGENT-09, FR-AGENT-03 |
| API-34 | FR-AUD-07 |
| API-35 | NFR-SEC-09 |
| API-36 | NFR-SEC-12 |
| API-37 | NFR-SEC-09 |
| API-38 | NFR-SEC-09 |
| API-39 | NFR-SEC-09 |
| API-40 | NFR-SEC-09 |
| API-41 | FR-SHARE-05 |

## 4. Yêu cầu ngoài phạm vi bộ UI

| Yêu cầu | Lý do |
|---|---|
| FR-AGENT-06 | công cụ nội bộ bị Nginx chặn; test backend |
| FR-AGENT-11 | Planned (EV-03) |
| FR-AGENT-12 | Defect (EV-04), cần agent với nhiều lượt; đo ở bộ AEV |
| FR-AGENT-22 | Planned: cuộc trò chuyện mới chưa triển khai |
| FR-AI-01 | luồng nội bộ worker và AI Service, không có giao diện; test backend |
| FR-AI-02 | luồng nội bộ worker và AI Service; test backend |
| FR-AI-08 | embedding nội bộ; test ai-service |
| FR-AI-09 | Planned: chọn ngôn ngữ và từ khóa chưa triển khai |
| FR-AI-10 | AI Service nội bộ (WebSocket live ASR); test ai-service và E2E live (scripts/e2e_live_recording.py) |
| FR-AI-11 | job nội bộ draft_transcribe; test backend và E2E |
| FR-AUD-05 | cần tệp lớn hơn MAX_UPLOAD_MB (500 MB); chạy tay hoặc test backend |
| FR-AUD-08 | Planned: tải lên theo phần chưa triển khai |
| FR-AUTH-09 | Planned: cần nhà cung cấp email; chưa triển khai |
| FR-AUTH-10 | Planned: cần nhà cung cấp email; chưa triển khai |
| FR-AUTH-11 | Planned: chưa triển khai |
| FR-EXP-04 | Planned: mẫu biên bản Word đầy đủ chưa triển khai |
| FR-MTG-04 | Planned: chưa triển khai |
| FR-OPS-03 | kiểm tra tĩnh OpenAPI; test backend test_openapi_contract |
| FR-OPS-04 | route cũ ẩn sau cờ deprecated; test backend |
| FR-OPS-05 | Planned: metric ASR chưa xuất |
| FR-PLAN-09 | Planned: lịch sử giao dịch chưa triển khai |
| FR-PLAN-10 | Planned: thông báo sắp hết hạn gói chưa triển khai |
| FR-PLAN-11 | Planned: xử lý hết hạn gói chưa triển khai |
| FR-PROC-03 | outbox cần dừng Redis; test backend |
| FR-PROC-04 | retry và backoff cần mô phỏng lỗi tạm thời; test backend |
| FR-PROC-07 | Planned: hủy xử lý chưa triển khai |
| FR-PROJ-06 | Planned: chưa triển khai |
| FR-RAG-02 | truy hồi hybrid nội bộ; test backend và đo ở NFR-AIQ-03 |
| FR-RAG-05 | chỉ mục pgvector nội bộ; test backend |
| FR-RAG-09 | Planned (EV-12) |
| FR-REV-05 | Planned: hoàn tác change set cũ chưa triển khai |
| FR-SUM-08 | Planned: người phụ trách và hạn chót của action item chưa triển khai |
| FR-SUM-09 | che rồi tóm tắt lại: kiểm ở test backend test_redaction và bộ agent eval RED |
| FR-TR-12 | Planned: xóa vĩnh viễn bản gốc vùng che chưa triển khai |
| FR-UI-AST-22 | Planned: cuộc trò chuyện mới chưa triển khai |
| FR-UI-AST-23 | Planned: nút thích/không thích chưa triển khai |
| FR-UI-DSH-09 | Planned: đổi tên, xóa meeting trong danh sách chưa triển khai |
| FR-UI-LGN-06 | Planned: quên mật khẩu chưa triển khai |
| FR-UI-LGN-07 | Planned: quên mật khẩu chưa triển khai |
| FR-UI-MTG-08 | Planned: đổi tên, xóa meeting tại trang chưa triển khai |
| FR-UI-PRF-08 | Planned: chưa có UI sửa avatar |
| FR-UI-PRF-09 | Planned: tải dữ liệu cá nhân chưa triển khai |
| FR-UI-PRF-10 | Planned: xóa tài khoản chưa triển khai |
| FR-UI-PRF-11 | Planned: đăng xuất mọi thiết bị chưa triển khai |
| FR-UI-PRJ-08 | Planned: đổi tên, xóa dự án trên giao diện chưa triển khai |
| FR-UI-PRJ-09 | Planned: quản lý thành viên dự án chưa triển khai |
| FR-UI-PRJ-10 | Planned: quản lý thành viên dự án chưa triển khai |
| FR-UI-PRJ-11 | Planned: rời dự án chưa triển khai |
| FR-UI-SHR-11 | Planned: danh sách và thu hồi link chưa triển khai |
| FR-UI-SUM-10 | Planned: chưa có UI sửa người phụ trách, thêm, xóa việc cần làm |
| FR-UI-SUM-11 | banner tóm tắt cũ đã có sẵn (SUM); che làm tóm tắt cũ kiểm ở RED-02 |
| FR-UI-TRS-13 | Planned: nút Ẩn nội dung trong transcript chưa triển khai (che qua trợ lý và API) |
| FR-UI-TRS-14 | Planned: nút Ẩn đoạn này chưa triển khai |
| FR-UI-TRS-15 | Planned: giao diện vùng đã che và nút khôi phục chưa triển khai |
| FR-UI-TRS-16 | Planned: tìm và thay thế chưa triển khai |
| FR-UI-TRS-17 | Planned: tách, gộp đoạn trên giao diện chưa triển khai |
| FR-UI-TRS-18 | Planned: phím tắt khi soạn chưa triển khai |
| FR-UI-UPL-08 | Planned: tiến độ và hủy tải lên chưa triển khai |
| FR-UI-UPL-09 | Planned: không để meeting nháp mồ côi chưa triển khai |
| FR-UI-UPL-10 | Planned: chọn ngôn ngữ khi tải lên chưa triển khai |
| FR-USER-03 | Planned: chưa triển khai |
| FR-USER-04 | Planned: chưa triển khai |
| NFR-AIQ-01 | đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md |
| NFR-AIQ-02 | đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md |
| NFR-AIQ-03 | đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md |
| NFR-AIQ-04 | đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md |
| NFR-AIQ-05 | đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md |
| NFR-AIQ-06 | đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md |
| NFR-AIQ-07 | đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md |
| NFR-AIQ-09 | đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md |
| NFR-AIQ-10 | đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md |
| NFR-AIQ-11 | đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md |
| NFR-AIQ-12 | đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md |
| NFR-AIQ-13 | đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md |
| NFR-AIQ-14 | đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md |
| NFR-CMP-02 | kiểm tra phiên bản runtime |
| NFR-CMP-03 | kiểm tra cấu hình |
| NFR-MNT-01 | kiểm tra mã nguồn và CI |
| NFR-MNT-02 | kiểm tra mã nguồn và CI |
| NFR-MNT-03 | kiểm tra mã nguồn và CI |
| NFR-MNT-04 | kiểm tra mã nguồn và CI |
| NFR-MNT-05 | kiểm tra mã nguồn và CI |
| NFR-MNT-06 | kiểm tra mã nguồn và CI |
| NFR-OBS-01 | log và metric, kiểm bằng test backend |
| NFR-OBS-02 | log và metric, kiểm bằng test backend |
| NFR-OBS-03 | log và metric, kiểm bằng test backend |
| NFR-OBS-04 | log và metric, kiểm bằng test backend |
| NFR-OBS-05 | log và metric, kiểm bằng test backend |
| NFR-PERF-01 | đo tải bằng k6/Locust, không phải kiểm thử giao diện |
| NFR-PERF-02 | đo tải bằng k6/Locust, không phải kiểm thử giao diện |
| NFR-PERF-03 | đo tải bằng k6/Locust, không phải kiểm thử giao diện |
| NFR-PERF-04 | đo tải bằng k6/Locust, không phải kiểm thử giao diện |
| NFR-PERF-05 | đo tải bằng k6/Locust, không phải kiểm thử giao diện |
| NFR-PERF-06 | đo tải bằng k6/Locust, không phải kiểm thử giao diện |
| NFR-PERF-07 | đo tải bằng k6/Locust, không phải kiểm thử giao diện |
| NFR-PERF-08 | đo tải bằng k6/Locust, không phải kiểm thử giao diện |
| NFR-PRT-01 | kiểm tra triển khai tham chiếu |
| NFR-REL-02 | kiểm tra hạ tầng và vận hành |
| NFR-REL-03 | kiểm tra hạ tầng và vận hành |
| NFR-REL-04 | kiểm tra hạ tầng và vận hành |
| NFR-REL-05 | kiểm tra hạ tầng và vận hành |
| NFR-REL-06 | kiểm tra hạ tầng và vận hành |
| NFR-REL-07 | kiểm tra hạ tầng và vận hành |
| NFR-REL-08 | kiểm tra hạ tầng và vận hành |
| NFR-REL-09 | kiểm tra hạ tầng và vận hành |
| NFR-REL-10 | kiểm tra hạ tầng và vận hành |
| NFR-REL-11 | kiểm tra hạ tầng và vận hành |
| NFR-SEC-01 | quét secret trong git (gitleaks) |
| NFR-SEC-02 | kiểm tra cổng của docker compose |
| NFR-SEC-04 | cần HTTPS và micro thật trên domain staging |
| NFR-SEC-07 | chỉ ai-service, test backend |
| NFR-SEC-10 | pip-audit và pnpm audit trong CI |
| NFR-SEC-11 | kiểm tra Dockerfile |
| NFR-SEC-14 | WebSocket live: kiểm ở test backend test_live_api và scripts/e2e_live_recording.py |
