# Use case bổ sung cho trợ lý bản ghi trong hai tuần

Rà soát ngày 10/12/2026. Ước lượng theo 10 ngày làm việc của một lập trình viên full-stack, trên nền web và bộ kiểm thử hiện có.

## Quyết định phạm vi

**Các use case chính đã đủ cho bản dùng thử.** Trong hai tuần, ưu tiên để người dùng kiểm chứng câu trả lời, phục hồi khi lỗi và duyệt thay đổi an toàn. Chốt hai nhánh P0 cho luồng hiện có. Chỉ thêm chức năng chọn phạm vi theo dự án (P1) nếu các luồng P0 đã qua nghiệm thu.

| Trong sơ đồ hiện tại | Đối chiếu với hệ thống |
| --- | --- |
| Người có quyền xem, kể cả Khách, hỏi đáp có trích dẫn, chọn đoạn làm ngữ cảnh và nghe lại đoạn được trích | Giữ luồng này làm nền cho câu hỏi về một bản ghi. |
| Người dùng gói trả phí yêu cầu chỉnh sửa, duyệt hoặc từ chối, sửa đề xuất trước khi duyệt. Hai nhánh chuyên biệt là che nội dung theo yêu cầu người nói và sửa chính tả, dấu câu theo phạm vi | Khi thao tác làm thay đổi dữ liệu, còn cần quyền sửa bản ghi. Luồng duyệt, kiểm tra phiên bản và hoàn tác đã có đặc tả. |
| Người dùng gói trả phí sinh và xuất tài liệu | Mẫu tài liệu và API tải xuống đã có trong repo. Kiểm tra một đường xuất hoàn chỉnh bằng DOCX trong đợt nghiệm thu. |
| Người dùng đăng nhập tra cứu thư viện và thùng rác cá nhân | Agent thư viện đã có công cụ tra bản ghi, tìm đoạn xuyên bản ghi, tổng hợp đầu việc và đọc tóm tắt. Prompt đã có quy tắc so sánh, hỏi lại khi mơ hồ và báo khi chưa có dữ liệu. Lịch sử nhiều hội thoại đã có trong web. |

Đối chiếu [sơ đồ trợ lý](../SOICT_DATN_Application_VIE_Template/Hinhve/so-do/uc-tro-ly.png), [đặc tả Chương 2](../SOICT_DATN_Application_VIE_Template/noi-dung/20-chuong-2.md), [API tài liệu và đề xuất](../../backend-api/app/api/v1/endpoints/assistant.py), [API hội thoại](../../backend-api/app/api/v1/endpoints/conversations.py), [công cụ thư viện](../../ai-service/app/agent/workspace_tools.py) và [prompt hiện tại](../../ai-service/app/agent/prompts.py).

Otter cho mở nguồn từ câu trả lời và mở đoạn transcript từ đầu việc. Fireflies cho chọn ngữ cảnh và tra cứu đầu việc, quyết định qua nhiều cuộc họp. Với web này, hai thao tác đáng ưu tiên là **mở đúng mục từ kết quả** và **biết rõ trợ lý đang tìm trong phạm vi nào**. Quy trình hiện có đủ để triển khai các thao tác đó. [Otter AI Chat](https://help.otter.ai/hc/en-us/articles/19682180167575-Otter-AI-Chat-Overview) · [Otter Action Items](https://help.otter.ai/hc/en-us/articles/25983095114519-Action-Items-Overview) · [Fireflies AskFred](https://guide.fireflies.ai/articles/1512776728-global-askfred-get-answers-from-past-meetings-and-web-searches) · [Anthropic — Building effective AI agents](https://www.anthropic.com/research/building-effective-agents)

## P0 · Mở đúng đầu việc từ câu trả lời

*Nhánh bổ sung của “Tra cứu thư viện”. Tác nhân là người đăng nhập có quyền xem bản ghi chứa đầu việc.*

**Mục tiêu.** Từ câu hỏi như “Trong các buổi sprint tuần trước, Lan còn việc nào chưa xong?”, người dùng mở ngay đúng đầu việc và hiểu căn cứ nếu hỏi tiếp về một thay đổi.

**Luồng chính.** Trợ lý dùng dữ liệu đầu việc hiện hành và trả thẻ có nội dung, người phụ trách, hạn, trạng thái và tên bản ghi. Khi người dùng bấm thẻ, web mở tab Tóm tắt và tự cuộn đến đúng đầu việc, đánh dấu bằng `task_id`. Với câu hỏi như “Vì sao hạn bị dời?”, trợ lý dẫn đoạn transcript nếu tìm được phát biểu làm căn cứ.

**Luồng thay thế và nghiệm thu.**

- Với hai đầu việc trùng nội dung, thẻ mở đúng mục theo ID. Đầu việc thiếu hạn hiển thị “Chưa đặt”. Với câu hỏi về lý do hoặc cam kết, nếu chưa có bằng chứng thì nói rõ chưa xác minh được từ bản ghi.
- Nếu đầu việc bị xóa, thông báo “Đầu việc không còn” trong bản ghi còn được phép xem. Nếu quyền xem bị thu hồi, chặn nội dung và không chuyển sang một bản ghi khác.
- Thử trên trình duyệt với dữ liệu từ ít nhất hai bản ghi. Kiểm tra lại sau khi tải lại trang và khi bấm thẻ từ lịch sử hội thoại.

**Phần cần làm.** Thẻ đã mang `task_id` và liên kết `?task=`. Báo cáo smoke ghi nhận trang đích mới mở tab Tóm tắt. Hoàn thiện cuộn và đánh dấu trên giao diện. Đầu việc hiện không lưu liên kết tới đoạn transcript, nên dùng công cụ tra đoạn sẵn có khi người dùng hỏi bằng chứng. [Thẻ đầu việc](../../frontend/src/components/assistant/AssistantCards.tsx) · [Liên kết điều hướng](../../frontend/src/lib/deep-links.ts) · [Mô hình đầu việc](../../backend-api/app/models/summary.py) · [Báo cáo smoke](../05-testing/smoke-agent-v2/report-smoke-agent-v2.md)

## P0 · Tiếp tục khi lượt hỏi hoặc lượt duyệt bị gián đoạn

*Luồng thay thế của hỏi đáp, tạo tài liệu và duyệt đề xuất. Tác nhân giữ quyền theo từng use case gốc.*

**Mục tiêu.** Sau khi mất mạng hoặc dịch vụ AI gián đoạn, người dùng tải lại được trạng thái và biết có cần thực hiện lại thao tác hay không.

**Luồng chính.** Khi luồng trả lời bị ngắt, web đối chiếu trạng thái đã lưu trước khi cho thử lại. Nếu kết quả đã được lưu, hiển thị câu trả lời, đề xuất hoặc tài liệu đã có. Nếu lượt lỗi và có thể thử lại, giữ câu hỏi cùng ngữ cảnh đã chọn để người dùng gửi lại. Nếu mất phản hồi ngay sau khi bấm Duyệt, tải lại trạng thái đề xuất trước khi cho thao tác tiếp.

**Luồng thay thế và nghiệm thu.**

- Mô phỏng mất mạng giữa luồng trả lời và ngay sau khi máy chủ đã lưu kết quả. Sau khi nối lại hoặc tải lại trang, mỗi thao tác đã hoàn tất chỉ có một kết quả tương ứng. Gửi lại thao tác tạo hay duyệt đang chờ xác nhận phải nhận lại kết quả cũ hoặc bị chặn để tải lại trạng thái.
- Lỗi AI tạm thời có hướng thử lại. Khi bản ghi đang lập chỉ mục, hết hạn mức hoặc mất quyền, hiển thị trạng thái tương ứng cùng bước tiếp theo phù hợp. Không tự chạy lại yêu cầu thay đổi dữ liệu.
- Nếu đề xuất hết hạn hoặc xung đột với phiên bản mới, giữ nguyên dữ liệu hiện tại, cho tạo lại đề xuất từ yêu cầu cũ trên phiên bản hiện hành và yêu cầu duyệt bản mới. Hai tab bấm duyệt cùng một đề xuất chỉ tạo một lần thay đổi. Người dùng có thể hoàn tác lần sửa transcript đã áp dụng qua lịch sử hiện có.

**Phần cần làm.** Nút Dừng, Thử lại, lưu trạng thái và kiểm tra xung đột đã có các thành phần triển khai. Tập trung vào đối chiếu kết quả sau mất kết nối, bảo toàn ngữ cảnh khi thử lại và kiểm tra tác dụng thực trong DB. [Hook luồng chat](../../frontend/src/hooks/useTurnStream.ts) · [Xử lý lượt chat](../../backend-api/app/services/assistant_service.py) · [Dịch vụ đề xuất](../../backend-api/app/services/agent_actions.py)

## P1 · Tra cứu trong một dự án do người dùng chọn

*Use case mới cho trợ lý thư viện. Tác nhân là người dùng đăng nhập có quyền truy cập dự án.*

**Luồng chính.** Khi tạo hội thoại thư viện, người dùng chọn “Tất cả bản ghi có quyền xem” hoặc một dự án. Phạm vi hiển thị trên hội thoại và được giữ khi hỏi tiếp hoặc mở lại lịch sử. Ví dụ, với hai dự án cùng có bản ghi tên “Sprint Review”, người dùng chọn dự án A rồi hỏi “Hai buổi gần nhất đã chốt gì?” và nhận kết quả có nguồn trong dự án A. Muốn đổi phạm vi, người dùng mở hội thoại mới.

**Luồng thay thế và nghiệm thu.** Kết quả tìm kiếm, đầu việc, tóm tắt và trích dẫn đều thuộc giao của dự án đã chọn và quyền xem hiện tại. Với dự án trống, báo rõ phạm vi đã tra cứu. Nếu mất quyền, báo phạm vi không còn truy cập được và cho mở hội thoại mới. Dùng hai dự án có tên bản ghi giống nhau để kiểm tra cả câu hỏi tiếp theo, mở lại lịch sử và thu hồi quyền.

**Phần cần làm.** API tạo hội thoại và một số công cụ đã nhận `project_id`, trong khi giao diện hiện tạo hội thoại thư viện với phạm vi mặc định. Nối bộ chọn dự án vào luồng hiện có, kiểm quyền ở backend và xác nhận cả đường gọi công cụ đọc bản ghi theo ID cũng tuân phạm vi. Đợt này giới hạn một dự án cho mỗi hội thoại. [Giao diện trợ lý thư viện](../../frontend/src/components/assistant/WorkspaceAssistant.tsx) · [API hội thoại](../../backend-api/app/api/v1/endpoints/conversations.py) · [Dịch vụ tra cứu thư viện](../../backend-api/app/services/workspace_search/workspace_retrieval_service.py)

## Điều kiện phát hành bản dùng thử

Báo cáo smoke ngày 10/12/2026 ghi nhận **36/40 ca đạt** ở mỗi vòng r2–r4. Báo cáo chưa có nghiệm thu trực tiếp trên trình duyệt và mỗi ca chỉ chạy một lần mỗi vòng. Dùng số liệu này làm mốc so sánh. [Báo cáo smoke](../05-testing/smoke-agent-v2/report-smoke-agent-v2.md)

| Mức chặn phát hành | Điều kiện phải đạt |
| --- | --- |
| Quyền và nội dung đã che | Chạy trên tài khoản chủ bản ghi, người xem, Khách và tài khoản không có quyền. Sau khi che đoạn hoặc thu hồi quyền, kiểm tra câu hỏi mới, câu hỏi tiếp nối, lịch sử đã lưu, thẻ, trích dẫn và đường tải tài liệu liên quan. Ưu tiên lịch sử thư viện có dữ liệu từ nhiều bản ghi vì API lịch sử hiện chỉ áp dụng mốc che khi hội thoại gắn với một bản ghi. Nếu một đường đọc chưa xử lý an toàn, chặn đường đó trước khi phát hành. |
| Căn cứ | Từ web, bấm trích dẫn để đến đúng bản ghi, đoạn và mốc phát. Kiểm tra phát biểu về người phụ trách, hạn, số liệu hoặc quyết định khớp nguồn. Nếu thiếu căn cứ, chỉ rõ phần chưa xác minh. Phân biệt “chưa có dữ liệu vì đang xử lý” với “đã tìm trong phạm vi này và không thấy”. |
| Ghi dữ liệu | Tạo → xem trước → duyệt hoặc từ chối → kiểm tra dữ liệu thật → hoàn tác với sửa transcript. Thử mất mạng và hai tab, xác nhận không ghi hai lần. Luồng tải DOCX phải tạo được file mở được và phản ánh nội dung đang được phép xuất. |
| Độ ổn định | Chạy trực tiếp trên trình duyệt các luồng P0 và bộ smoke hiện có. Với mỗi kịch bản chặn phát hành có gọi LLM, yêu cầu đạt 3/3 lần với model dự kiến dùng. Kiểm tra quyền, trạng thái DB và đích trích dẫn bằng dữ liệu hoặc assertion trực tiếp. Chưa phát hành khi còn lỗi chặn, kể cả khi tỷ lệ đạt chung cao. |

Tái sử dụng [bộ test UI của trợ lý](../../scripts/ui_autotest/cases_assistant.py), [bộ đánh giá agent](../05-testing/agent-eval/README.md) và cách đo theo lượt lặp trong [Anthropic — Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents). Đối chiếu [đường API đọc lịch sử](../../backend-api/app/api/v1/endpoints/conversations.py) khi bổ sung ca kiểm tra nội dung đã che.

## Lịch 10 ngày làm việc

| Ngày | Kết quả cần có |
| --- | --- |
| 1–2 | Chạy mốc kiểm thử trên web. Tạo dữ liệu cho bản ghi trùng tên, đầu việc trùng mô tả, mất quyền, nội dung đã che và mất mạng ngay sau khi máy chủ lưu kết quả. |
| 3–5 | Hoàn thiện hai nhánh P0 và xử lý lỗi về phạm vi, quyền, căn cứ hoặc ghi lặp phát hiện khi kiểm thử. |
| 6–7 | Chạy hồi quy với LLM thật, xác nhận điều kiện chặn phát hành. |
| 8–10 | Dành ít nhất hai ngày cuối cho nghiệm thu web và sửa lỗi hồi quy. Chỉ bắt đầu P1 nếu P0 đã đạt và phần chọn dự án, kiểm quyền, kiểm thử có thể hoàn tất trong thời gian còn lại. |

Đợt này, giữ việc tra quyết định, đối chiếu nhiều bản ghi và tổng hợp đầu việc trong các luồng hỏi đáp hiện có. Tích hợp Slack, Jira, email tự động, lịch nhắc việc và tự thực thi liên bản ghi để sau bản dùng thử.
