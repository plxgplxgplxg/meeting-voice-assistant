"""API-level cases for requirements that have no UI yet, plus access control and error contracts.

The suite is a UI suite, so these rows run through the runner's HTTP verbs. They cover the
`Partial (API)` requirements of the SRS and the permission matrix; the full backend contract lives in
`docs/05-testing/test-cases-functional.md`.
"""

from __future__ import annotations

from .dsl import Case, tc

OPS_NOOP = '{"operations":[{"op":"replace_text","find":"zzzkhongcodau","replace":"x"}]}'
NEW_REG = 'api@none POST /auth/register {"email":"$NEW","full_name":"UAT API","password":"$PW"}'
NEW_LOGIN = 'api@none POST /auth/login {"email":"$NEW","password":"$PW"}'

API: list[Case] = [
    tc("API-01", "FR-AUTH-01", "Đăng ký email trùng trả 409", "FREE",
       'api@none POST /auth/register {"email":"$U.FREE.email","full_name":"Trùng Email","password":"$PW"}',
       "st 409; json error.code=EMAIL_ALREADY_REGISTERED", "H", "EP"),
    tc("API-02", "FR-AUTH-02;NFR-SEC-09", "Sai mật khẩu và email lạ cho cùng mã lỗi và thông điệp", "FREE,NEW",
       '''api@none POST /auth/login {"email":"$U.FREE.email","password":"SaiMatKhau1!"}; rec E1 "last.json.error.message";
          api@none POST /auth/login {"email":"$NEW","password":"SaiMatKhau1!"}''',
       "st 401; json error.code=INVALID_CREDENTIALS; json error.message=$E1", "H", "SEC"),
    tc("API-03", "FR-AUTH-03", "Refresh token dùng một lần, dùng lại thu hồi cả chuỗi", "NEW",
       f'''{NEW_REG}; {NEW_LOGIN}; rec R1 "last.cookie.refresh_token"; api@none POST /auth/refresh H:Cookie=refresh_token=$R1; rec R2 "last.cookie.refresh_token";
           api@none POST /auth/refresh H:Cookie=refresh_token=$R1''',
       'st 401; json error.code=REFRESH_TOKEN_REUSED; after api@none POST /auth/refresh H:Cookie=refresh_token=$R2: st 401', "H", "ST"),
    tc("API-04", "FR-AUTH-04;FR-AUTH-07", "auth/me cần access token; refresh token không dùng thay được", "NEW",
       f'''{NEW_REG}; {NEW_LOGIN}; rec R1 "last.cookie.refresh_token"; rec A1 "last.json.access_token"; api@none GET /auth/me''',
       'st 401; after api@none GET /auth/me H:Authorization=Bearer $R1: st 401; after api@none GET /auth/me H:Authorization=Bearer $A1: st 200; json email=$NEW', "H", "SEC"),
    tc("API-05", "FR-USER-01", "Avatar URL biên 2048 và 2049 ký tự", "NEW",
       f'''{NEW_REG}; {NEW_LOGIN}; rec A1 "last.json.access_token"; api@none PATCH /users/me {{"avatar_url":"https://x.test/{{a*2033}}"}} H:Authorization=Bearer $A1''',
       'st 200; after api@none PATCH /users/me {"avatar_url":"https://x.test/{a*2034}"} H:Authorization=Bearer $A1: st 422', "M", "BVA"),
    tc("API-06", "FR-PROJ-01", "Dự án: sửa, xóa, danh sách chỉ của tôi", "PRO,OTHER",
       '''api@PRO POST /projects {"name":"UAT tạm $RUN"}; rec P0 "last.json.id"; api@PRO PATCH /projects/$P0 {"name":"UAT đã sửa $RUN"}''',
       '''st 200; json name=UAT đã sửa $RUN; after api@OTHER GET /projects: judge "list does not contain P0";
          after api@PRO DELETE /projects/$P0: st 204; after api@PRO GET /projects/$P0: st ~"^40[34]"''', "M", "SC"),
    tc("API-07", "FR-PROJ-02", "Mời thành viên: email lạ và thành viên trùng bị từ chối", "PRO,VIEW,PROJ",
       'api@PRO POST /projects/$PROJ.id/members {"email":"khongton.$RUN@e2e-mail.com","role":"viewer"}',
       'st ~"^4"; after api@PRO POST /projects/$PROJ.id/members {"email":"$U.VIEW.email","role":"viewer"}: st ~"^4"; after api@VIEW POST /projects/$PROJ.id/members {"email":"$U.OTHER.email","role":"viewer"}: st 403', "M", "EP"),
    tc("API-08", "FR-PROJ-03", "Đổi vai trò, xóa thành viên, owner không tự rời dự án", "PRO,OTHER",
       '''api@PRO POST /projects {"name":"UAT thành viên $RUN"}; rec P0 "last.json.id"; api@PRO POST /projects/$P0/members {"email":"$U.OTHER.email","role":"viewer"};
          api@PRO PATCH /projects/$P0/members/$U.OTHER.id {"role":"editor"}''',
       'st 200; after api@PRO DELETE /projects/$P0/members/$U.OTHER.id: st 204; after api@PRO DELETE /projects/$P0/members/$U.PRO.id: st ~"^4"', "M", "ST"),
    tc("API-09", "FR-PROJ-04", "Liên kết meeting vào dự án cần quyền sửa meeting", "VIEW,PROJ,M_VIEW",
       'api@VIEW POST /projects/$PROJ.id/meetings/$M.M_VIEW.id',
       "st ~\"^40[34]\"", "H", "DT"),
    tc("API-10", "FR-MTG-01;NFR-SEC-08", "Danh sách meeting: cách ly người dùng, tìm kiếm, lọc trạng thái", "PRO,OTHER,M_VIEW",
       'api@OTHER GET /meetings',
       '''st 200; json length=0; after api@PRO GET /meetings?search=Hop xem: judge "every item title contains Hop xem and M_VIEW is present";
          after api@PRO GET /meetings?status=failed: judge "every item has status failed"''', "H", "EP"),
    tc("API-11", "FR-MTG-02", "Đổi tên và xóa mềm meeting, biên tiêu đề", "PRO,PEDIT",
       'api@PRO POST /meetings {"title":"UAT tạm $RUN"}; rec T0 "last.json.id"; api@PRO PATCH /meetings/$T0 {"title":"UAT đổi tên $RUN"}',
       '''st 200; json title=UAT đổi tên $RUN; after api@PRO PATCH /meetings/$T0 {"title":""}: st 422;
          after api@PRO PATCH /meetings/$T0 {"title":"{D*256}"}: st 422; after api@PEDIT PATCH /meetings/$T0 {"title":"x"}: st ~"^40[34]";
          after api@PRO DELETE /meetings/$T0: st 204; after api@PRO GET /meetings/$T0: st 404''', "M", "BVA"),
    tc("API-12", "FR-MTG-03;FR-AGENT-08;FR-UI-MTG-02", "Quyền hiệu lực theo vai trò (bảng quyết định)", "PRO,PEDIT,VIEW,OTHER,SH_V,SH_E,M_PROJ,M_SHARE",
       'api@PRO GET /meetings/$M.M_PROJ.id',
       '''json my_permission=manage; json can_use_agent_tools=true;
          after api@PEDIT GET /meetings/$M.M_PROJ.id: json my_permission=edit; json can_use_agent_tools=false;
          after api@VIEW GET /meetings/$M.M_PROJ.id: json my_permission=view;
          after api@none GET /meetings/$M.M_SHARE.id?share=$SH.SH_V.token: json my_permission=view; json can_use_agent_tools=false;
          after api@none GET /meetings/$M.M_SHARE.id?share=$SH.SH_E.token: json my_permission=edit; json can_use_agent_tools=false;
          after api@OTHER GET /meetings/$M.M_PROJ.id: st ~"^40[34]"''', "H", "DT"),
    tc("API-13", "FR-PROC-05;FR-PROC-01", "Reindex: ready 202, nháp 409, viewer 403", "PRO,VIEW,M_VIEW,M_DRAFT,M_PROJ",
       'api@PRO POST /meetings/$M.M_VIEW.id/reindex',
       'st 202; after api@PRO POST /meetings/$M.M_DRAFT.id/reindex: st 409; json error.code=INVALID_MEETING_STATE; after api@VIEW POST /meetings/$M.M_PROJ.id/reindex: st 403', "M", "ST"),
    tc("API-14", "FR-PROC-01;FR-PROC-02", "Xử lý lại meeting nháp không có audio trả 404", "PRO,M_DRAFT",
       'api@PRO POST /meetings/$M.M_DRAFT.id/reprocess',
       "st 404; json error.code=AUDIO_NOT_FOUND", "M", "ST"),
    tc("API-15", "FR-SUM-04;FR-SUM-06;FR-SUM-02", "Cập nhật việc cần làm: editor được, viewer bị từ chối", "PRO,PEDIT,VIEW,M_PROJ",
       'api@PRO GET /meetings/$M.M_PROJ.id/action-items',
       '''st 200; after api@PEDIT PATCH /meetings/$M.M_PROJ.id/action-items/$last.json[0].id {"status":"completed","assignee":"UAT"}: st 200; json status=completed; json assignee=UAT;
          after api@VIEW PATCH /meetings/$M.M_PROJ.id/action-items/$last.json[0].id {"status":"pending"}: st 403''', "M", "DT"),
    tc("API-16", "FR-TR-07;FR-REV-02", "Operations: preview không ghi, NO_CHANGES, quá 200 thao tác, revision cũ", "PRO,M_VIEW",
       'api@PRO GET /meetings/$M.M_VIEW.id; rec V0 "last.json.transcript_revision"; api@PRO POST /meetings/$M.M_VIEW.id/transcript/operations:preview {"operations":[{"op":"replace_text","find":"a","replace":"b"}]}',
       f'''st 200; json has changes; after api@PRO POST /meetings/$M.M_VIEW.id/transcript/operations {OPS_NOOP}: st 422; json error.code=NO_CHANGES;
           after api@PRO POST /meetings/$M.M_VIEW.id/transcript/operations {{"operations":[201 times {{"op":"replace_text","find":"a","replace":"b"}}]}}: st 422;
           after api@PRO POST /meetings/$M.M_VIEW.id/transcript/operations {{"operations":[{{"op":"replace_text","find":"a","replace":"b"}}],"expected_revision":0}}: st 409; json error.code=TRANSCRIPT_REVISION_CONFLICT;
           after api@PRO GET /meetings/$M.M_VIEW.id: json transcript_revision=$V0''', "M", "BVA"),
    tc("API-17", "FR-SHARE-04", "Hạn link chia sẻ biên 0, 1, 365, 366 ngày", "PRO,M_SHARE",
       'api@PRO POST /meetings/$M.M_SHARE.id/share?permission=viewer&expires_in_days=0',
       'st 422; after api@PRO POST /meetings/$M.M_SHARE.id/share?permission=viewer&expires_in_days=1: st 200; after api@PRO POST /meetings/$M.M_SHARE.id/share?permission=viewer&expires_in_days=365: st 200; after api@PRO POST /meetings/$M.M_SHARE.id/share?permission=viewer&expires_in_days=366: st 422', "M", "BVA"),
    tc("API-18", "FR-SHARE-04;FR-SHARE-01", "Danh sách và thu hồi link chỉ dành cho creator", "PRO,PEDIT,M_SHARE",
       'api@PRO GET /meetings/$M.M_SHARE.id/share-links',
       'st 200; judge "list has id, permission, created_at, revoked_at and no token field"; after api@PEDIT GET /meetings/$M.M_PROJ.id/share-links: st 403; after api@PEDIT POST /meetings/$M.M_PROJ.id/share: st 403', "H", "DT"),
    tc("API-19", "FR-SHARE-03;NFR-SEC-08", "Token xem không sửa được, token sửa không chia sẻ hay xóa tài liệu", "SH_V,SH_E,M_SHARE",
       'api@none GET /meetings/$M.M_SHARE.id/transcript?share=$SH.SH_V.token',
       '''st 200; after api@none PATCH /meetings/$M.M_SHARE.id/transcript/segments/$last.json[1].id?share=$SH.SH_V.token {"content":"x"}: st 403;
          after api@none POST /meetings/$M.M_SHARE.id/share?share=$SH.SH_E.token: st ~"^40[13]";
          after api@none DELETE /meetings/$M.M_SHARE.id?share=$SH.SH_E.token: st ~"^40[13]"''', "H", "DT"),
    tc("API-20", "FR-AGENT-10;FR-AGENT-08", "Tạo tài liệu qua REST: Free 402, thiếu nội dung 422, quá lớn 422", "FREE,PRO,M_FREE,M_VIEW",
       'api@FREE POST /meetings/$M.M_FREE.id/artifacts {"kind":"custom_md","title":"x","content_markdown":"y"}',
       '''st 402; json error.code=PLAN_FEATURE_REQUIRED;
          after api@PRO POST /meetings/$M.M_VIEW.id/artifacts {"kind":"email_draft","title":"x"}: st 422; json error.code=ARTIFACT_CONTENT_REQUIRED;
          after api@PRO POST /meetings/$M.M_VIEW.id/artifacts {"kind":"custom_md","title":"x","content_markdown":"{a*200001}"}: st 422; json error.code=ARTIFACT_TOO_LARGE''', "M", "BVA"),
    tc("API-21", "FR-EXP-01;NFR-SEC-08", "Xuất định dạng lạ 422, không đăng nhập bị từ chối", "PRO,M_VIEW",
       'api@PRO GET /meetings/$M.M_VIEW.id/exports/pdf',
       'st 422; json error.code=UNSUPPORTED_EXPORT_FORMAT; after api@none GET /meetings/$M.M_VIEW.id/exports/txt: st ~"^40[13]"', "M", "EP"),
    tc("API-22", "FR-PLAN-03", "Checkout gói Free hoặc gói lạ trả 422", "FREE",
       'api@FREE POST /payments/checkout {"plan_slug":"free"}',
       'st 422; json error.code=INVALID_PLAN; after api@FREE POST /payments/checkout {"plan_slug":"khong-co"}: st 422', "M", "EP"),
    tc("API-23", "FR-PLAN-08", "Webhook thiếu transaction id 400, không có mã đơn thì ignored", "",
       'api@none POST /payments/sepay/webhook {"transferAmount":99000,"content":"MVA0000000000"} H:Authorization=Apikey $SEPAY',
       'st 400; json error.code=INVALID_WEBHOOK_PAYLOAD; after api@none POST /payments/sepay/webhook {"id":$EPOCH,"transferAmount":1000,"content":"khong co ma"} H:Authorization=Apikey $SEPAY: st 200; json status=ignored', "M", "EP"),
    tc("API-24", "FR-AUD-01;FR-UI-UPL-04", "Upload tệp giả và tệp .txt trả 400 đúng mã", "PRO",
       'apiup@PRO POST /audio/upload file=$F.A_FAKE title=UAT giả',
       'st 400; json error.code=INVALID_AUDIO_CONTENT; after apiup@PRO POST /audio/upload file=$F.A_TXT title=UAT txt: st 400; json error.code=UNSUPPORTED_AUDIO_TYPE', "H", "EP"),
    tc("API-25", "FR-AUD-02;NFR-SEC-08", "Gắn audio vào meeting cần quyền sửa", "VIEW,M_PROJ",
       'apiup@VIEW POST /audio/upload file=$F.A_SHORT meeting_id=$M.M_PROJ.id',
       'st 403', "H", "DT"),
    tc("API-26", "FR-AUD-04", "URL âm thanh ký: Range trả 206, sai chữ ký bị từ chối", "PRO,M_VIEW",
       'api@PRO GET /meetings/$M.M_VIEW.id/audio/stream-url',
       '''st 200; after sh curl -s -o /dev/null -w "%{http_code}" -H "Range: bytes=0-99" "$API$last.json.url": out 206;
          after sh curl -s -o /dev/null -w "%{http_code}" "$API$last.json.url"xx: out ~"^4"''', "H", "SEC"),
    tc("API-27", "FR-OPS-02", "Lỗi API theo envelope code, message, path, request_id", "PRO",
       'api@PRO GET /meetings/00000000-0000-4000-8000-000000000000',
       'st 404; json has error.code; json has error.message; json has error.path; json has error.request_id; after api@PRO PATCH /users/me {"full_name":"A"}: st 422; json has error.request_id', "M", "EP"),
    tc("API-28", "FR-OPS-01;NFR-REL-01", "Health và readiness", "",
       'api@none GET /health',
       'st 200; after api@none GET /health/ready: st 200; json status=ready; json checks.database.status=ok; json checks.redis.status=ok; json checks.ai_service.status=ok', "H", "EP"),
    tc("API-29", "NFR-SEC-08;FR-SHARE-03", "Người ngoài bị chặn ở mọi route con của meeting", "OTHER,M_VIEW",
       '''api@OTHER GET /meetings/$M.M_VIEW.id/transcript''',
       '''st ~"^40[34]"; after api@OTHER GET /meetings/$M.M_VIEW.id/summary: st ~"^40[34]"; after api@OTHER GET /meetings/$M.M_VIEW.id/exports/txt: st ~"^40[34]";
          after api@OTHER GET /meetings/$M.M_VIEW.id/artifacts: st ~"^40[34]"; after api@OTHER GET /meetings/$M.M_VIEW.id/transcript/change-sets: st ~"^40[34]";
          after api@OTHER GET /meetings/$M.M_VIEW.id/audio/stream-url: st ~"^40[34]"; after api@OTHER GET /meetings/$M.M_VIEW.id/agent-actions: st ~"^40[34]"''', "H", "DT"),
    tc("API-30", "FR-PLAN-02;FR-PLAN-01", "Subscription và danh sách gói", "FREE,PRO",
       'api@FREE GET /plans/my-subscription',
       '''json plan_slug=free; json total_duration_limit_minutes=$PLAN.FREE.limit_minutes; after api@PRO GET /plans/my-subscription: json plan_slug=pro; json total_duration_limit_minutes=600;
          after api@FREE GET /plans: judge "three plans free, pro, business with prices 0, 99000, 299000"''', "M", "EP"),
    tc("API-31", "FR-RAG-08", "Hỏi đáp khi chưa có chỉ mục trả 409 INDEX_NOT_READY", "PRO,M_DRAFT",
       'api@PRO POST /meetings/$M.M_DRAFT.id/chat {"query":"xin chào"}',
       "st 409; json error.code=INDEX_NOT_READY", "M", "ST"),
    tc("API-32", "FR-TR-03", "Đổi tên người nói không tồn tại trả SPEAKER_NOT_FOUND", "PRO,M_VIEW",
       'api@PRO POST /meetings/$M.M_VIEW.id/transcript/rename-speaker {"old_speaker_label":"KHONG_CO","new_speaker_label":"X"}',
       "st ~\"^4\"; json error.code=SPEAKER_NOT_FOUND", "M", "EG"),
    tc("API-33", "FR-AGENT-09;FR-AGENT-03", "Danh sách đề xuất chỉ cho người có quyền xem", "PRO,OTHER,M_AGENT",
       'api@PRO GET /meetings/$M.M_AGENT.id/agent-actions',
       'st 200; after api@OTHER GET /meetings/$M.M_AGENT.id/agent-actions: st ~"^40[34]"', "M", "DT"),
    tc("API-34", "FR-AUD-07", "Metadata phát lại gồm tên tệp, thời lượng, MIME và URL", "PRO,M_VIEW",
       'api@PRO GET /meetings/$M.M_VIEW.id/audio/playback',
       'st 200; judge "response has a file name, a duration, a MIME type and a stream URL"', "L", "EP"),
    tc("API-35", "NFR-SEC-09", "Đăng nhập sai liên tục bị giới hạn tần suất 429", "FREE",
       'api@none POST /auth/login {"email":"$U.FREE.email","password":"SaiMatKhau1!"} x15',
       'st 429; judge "response has a Retry-After header"', "M", "SEC"),
    tc("API-36", "NFR-SEC-12", "Header bảo mật của trang web", "",
       'sh curl -sI $WEB/login',
       'out has ~"(?i)x-content-type-options: nosniff"; out has ~"(?i)x-frame-options"; out has ~"(?i)referrer-policy"; out has ~"(?i)content-security-policy"; out has ~"(?i)strict-transport-security"', "M", "SEC", "prod"),
    tc("API-37", "NFR-SEC-09", "Giới hạn đăng ký", "",
       'api@none POST /auth/register {} x11', 'st 429; judge "response has a Retry-After header"',
       "M", "SEC", "ops", "needs-ops: use an isolated client address or reset its registration rate key"),
    tc("API-38", "NFR-SEC-09", "Giới hạn refresh", "",
       'api@none POST /auth/refresh {} x31', 'st 429; judge "response has a Retry-After header"',
       "M", "SEC", "ops", "needs-ops: use an isolated client address or reset its refresh rate key"),
    tc("API-39", "NFR-SEC-09", "Giới hạn trợ lý", "M_VIEW",
       'api@none POST /meetings/$M.M_VIEW.id/assistant/turns {} x31',
       'st 429; judge "response has a Retry-After header"',
       "M", "SEC", "ops", "needs-ops: use an isolated client address or reset its assistant rate key"),
    tc("API-40", "NFR-SEC-09", "Giới hạn upload", "",
       'api@none POST /audio/upload {} x11', 'st 429; judge "response has a Retry-After header"',
       "M", "SEC", "ops", "needs-ops: use an isolated client address or reset its upload rate key"),
    tc("API-41", "FR-SHARE-05", "Access log Nginx không ghi query của link chia sẻ", "",
       'sh curl -ksS -o /dev/null "$WEB/login?share=uat-log-probe-$RUN"; sh docker logs mva-nginx-e2e',
       'judge "the logged request path has no query token or Referer"',
       "M", "SEC", "prod", "needs-ops: isolated Nginx container named mva-nginx-e2e; WEB points to it"),
]

CASES: list[Case] = API
