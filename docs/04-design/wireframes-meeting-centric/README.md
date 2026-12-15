# Wireframe lo-fi: thiết kế lại theo hướng meeting-centric

> Đã có bản prototype tương tác thay thế: [../prototype-meeting-centric/README.md](../prototype-meeting-centric/README.md). Wireframe này giữ lại làm tài liệu luồng và chú thích quyết định.

Ngày: 2026-12-15.

Căn cứ: [meeting-centric-redesign-scope-2026-12-15.md](../../07-improvement-plan/meeting-centric-redesign-scope-2026-12-15.md). Các mã D01–D24 là quyết định thiết kế, A1–G4 là yêu cầu chức năng theo epic.

**Cách xem:** mở `index.html` bằng trình duyệt. Thanh mục lục ở trên cùng để nhảy giữa các màn hình. Chấm cam có số trên khung tương ứng với chú thích ở khung vàng bên cạnh. Khung desktop rộng 1080px, khung mobile rộng khoảng 300px (giả lập 375pt); màn hình hẹp thì cuộn ngang.

## Danh sách màn hình

| # | Màn hình | Thiết bị | Yêu cầu / quyết định | Tham khảo |
|---|---|---|---|---|
| 0 | Luồng nghiệp vụ: trước, trong, sau họp và tra cứu | — | D01 | — |
| 1 | Trang chủ: Đang diễn ra, Sắp tới, Gần đây, Checklist, Việc của tôi, Hỏi AI | Desktop | A1, D14, D19, D23, F1 | Granola Home, Fellow |
| 2 | Trang chủ và empty state cho người mới | Mobile | D19, D20, F2 | Fathom onboarding |
| 3 | Tạo cuộc họp (Bắt đầu ngay / Lên lịch, dự án, tag, mời, agenda) | Desktop modal | A2, A3, A5, D11, D17 | Fellow, Google Calendar |
| 4 | Vào phòng: đồng ý ghi âm, lobby chờ host duyệt | Mobile | B1, D21, D22 | Granola consent, Otter share |
| 5 | **Phòng họp**: lượt ghi, live transcript chung, chat, ghi chú, việc, AI | Desktop | B2–B11, D03, D04, D05 | Otter Takeaways, Teams Loop |
| 6 | **Phòng họp**: đang giữ lượt / chờ lượt / bottom sheet và mất mạng | Mobile | B3, B10, D20, F4 | Otter mobile |
| 7 | Chi tiết sau họp: 2 panel, citation, trạng thái sync việc, cuộc họp liên quan | Desktop | C1–C5, D06, D16, D17 | Fireflies Notepad, Otter, Teams recap |
| 8 | Duyệt và gửi việc (Email + Google Calendar, Jira P2) | Desktop | D1–D5, D07, D08, D09 | Teams (task là đề xuất), Fellow |
| 9 | Email giao việc, sự kiện Google Calendar, recap email | Email/Calendar | D2–D4, D7, D10 | Fathom recap |
| 10 | Tìm kiếm Ctrl/Cmd+K: Tìm và Hỏi AI, chip filter, nhóm kết quả | Desktop + mobile | E1–E8, D13–D16 | Fireflies AskFred, Granola scope, Circleback |
| 11 | Trang dự án: KPI, timeline cuộc họp, tag, tab việc | Desktop | A6, D18 | Granola folder, Fellow series |
| 12 | Việc của tôi và chi tiết việc | Mobile | D6, D12 | Fellow Action Items |

## Nguyên tắc chung khi chuyển sang hi-fi

1. **Cuộc họp luôn là đối tượng chính.** Không còn chữ "bản ghi" ở điều hướng chính. "Thêm bản ghi có sẵn" chỉ xuất hiện như hành động phụ.
2. **Trạng thái ghi âm phải luôn nhìn thấy:** pill LIVE đỏ, banner "X đang ghi: <nhãn lượt>", presence. Trên mọi màn hình, người dùng phải trả lời được câu "ai đang ghi?".
3. **Mọi nội dung AI sinh ra đều truy được về nguồn**: nút ↗ timestamp, citation khi hover, câu gốc trong việc và email.
4. **Không có lỗi bị ẩn**: trạng thái đồng bộ của từng việc (Chờ duyệt / Đã gửi / Lỗi + Thử lại), banner mất mạng.
5. **Mobile-first cho phòng họp**: nút ghi lớn ở đáy, các tab mở dạng bottom sheet, giữ màn hình sáng.
6. **Màu trạng thái** (để đưa vào design system, xem `../ui-ux-design-system.md`): đỏ cho live/ghi âm, vàng cho đang xử lý/chờ duyệt, xanh lá cho hoàn tất/đã gửi, xanh dương cho thông tin/sự kiện lịch.

## Việc tiếp theo

* Dùng wireframe này làm đạo cụ khi phỏng vấn sâu (G2): cho người dùng xem màn 1, 5, 8, 10 và hỏi họ hiểu gì, họ sẽ bấm vào đâu.
* Sau khi chốt với GVHD, cập nhật `ui-ux-design-system.md` và bắt đầu Đợt 1 (domain model, IA mới).
