# E2E: transcript bám theo phát audio và ghi âm trực tiếp (2026-12-07)

Phạm vi: giao diện trang bản ghi (`/meetings/[id]`) sau khi đổi sang cấu trúc giống TECHTACK-VOICE, và trang `/live`.
Môi trường: stack local qua `scripts/dev-local.sh` (backend 8300, frontend 3300), Gladia và OpenAI thật cho xử lý chính thức, trình duyệt tích hợp 1440x900.

## Thay đổi giao diện

| Thành phần | Trước | Sau |
|---|---|---|
| Danh sách transcript | Thẻ pill cho người nói, nền xám khi đang phát | Chấm màu + tên, mốc giờ nhỏ, nền hover xanh nhạt, đoạn đang phát có vạch xanh bên trái, câu đang đọc được tô nổi |
| Thanh tab bên phải | Segmented control dạng viên thuốc | Tab gạch chân (Chi Tiết, Tóm Tắt & Việc Cần Làm, Trợ Lý, Tài Liệu) trong một thẻ duy nhất |
| Tab Chi Tiết (mới) | Không có | Người nói (số thứ tự, thời gian nói, số lượt, tỉ lệ, đổi tên tại chỗ) và thông tin bản ghi (thời lượng, ngày ghi, người tạo, quyền, trạng thái, mã) |
| Màu người nói | Mỗi nơi một kiểu | Một bảng màu dùng chung cho transcript, timeline và tab Chi Tiết |
| Bản nháp ghi âm trực tiếp | Cuộn xuống đáy mỗi lần có chữ mới | Giữ ở đáy, dừng khi người dùng cuộn lên, có nút "Xuống cuối" |

Các nút (Chia Sẻ, Xuất Bản Ghi, Cuộn Tự Động, lịch sử, ẩn bảng, điều khiển phát) giữ nguyên vị trí và nhãn.

## Hành vi tự cuộn khi phát

1. Mặc định bám theo: đoạn đang nói luôn nằm trong vùng nhìn thấy, câu đang đọc được tô nổi theo tỉ lệ ký tự.
2. Người dùng cuộn tay (lăn chuột, chạm, phím mũi tên/Page/Home/End/Space, kéo thanh cuộn) thì ngừng bám. Nút "Cuộn Tự Động" chuyển sang trạng thái tắt và nút "Về đoạn đang phát" hiện ở đầu danh sách.
3. Bám lại khi: bấm "Về đoạn đang phát", bấm nút "Cuộn Tự Động", bấm mốc giờ của một đoạn, hoặc bấm Phát.
4. Tìm kiếm (Enter chuyển kết quả) cũng tắt bám theo để không bị kéo đi.

## Kết quả chạy

| # | Kiểm tra | Kết quả |
|---|---|---|
| 1 | Bấm Phát, đoạn đầu và câu đang đọc được tô | Đạt |
| 2 | Tua tới 100 giây, phát 2x, 6 lần đo mỗi 2,5 giây: đoạn đang phát luôn trong vùng nhìn, `scrollTop` tăng 388 rồi 563 | Đạt |
| 3 | Lăn chuột lên khi đang phát: `scrollTop` giữ 0 trong khi audio chạy từ 147 đến 165 giây, nút Cuộn Tự Động tắt, nút "Về đoạn đang phát" hiện | Đạt |
| 4 | Bấm "Về đoạn đang phát": bám lại, cuộn tới đoạn hiện tại | Đạt |
| 5 | Cuộn lên rồi bấm Phát: bám lại ngay | Đạt |
| 6 | Tab Chi Tiết và Tóm Tắt hiển thị đúng trong thẻ mới | Đạt |
| 7 | Ghi âm trực tiếp (micro giả phát lại đoạn mp3 4 phút): bắt đầu, đồng hồ chạy, mức âm hoạt động | Đạt |
| 8 | Tạm dừng: đồng hồ dừng ở 00:55; tiếp tục thu chạy lại | Đạt |
| 9 | Dừng & Xử Lý: chuyển sang trang bản ghi, xử lý xong "Đã Xong", 2 người nói, 7 lượt, thời lượng 1:07 (không tính đoạn tạm dừng) | Đạt |
| 10 | Bản nháp trực tiếp (engine ASR giả): chữ hiện theo thời gian, tự cuộn xuống đáy | Đạt |
| 11 | Cuộn lên giữa lúc có chữ mới: `scrollTop` giữ 38 trong khi số dòng tăng 22 lên 24, nút "Xuống cuối" hiện | Đạt |
| 12 | Bấm "Xuống cuối": về đáy, nút ẩn | Đạt |
| 13 | Bản nháp với engine sherpa thật (model `vietnote-int8`, 87 MB tải về `/tmp/mva_ui/asr_models`): chữ tiếng Việt thật hiện sau khoảng 10 giây, 3 dòng ở giây 24, 7 dòng ở giây 64 | Đạt |
| 14 | Cuộn lên bằng chuột khi đang có chữ thật: `scrollTop` giữ 0 trong khi số dòng tăng 5 lên 7, nút "Xuống cuối" hiện; bấm nút thì về đáy (154,5 + 288 = 443) | Đạt |
| 15 | Dừng & Xử Lý: chuyển sang trang bản ghi, bản nháp thật hiển thị kèm tab Chi Tiết | Đạt |

Kiểm tra tĩnh: `tsc --noEmit` sạch, `eslint src tests` sạch, `pnpm test` 70/70 (thêm 5 test trong `frontend/tests/transcript-playback.test.ts`).

## Chưa kiểm chứng

- Giao diện di động và màn hình thấp hơn 900px chưa được chụp lại sau thay đổi.
- Micro thật của trình duyệt (dùng `getUserMedia` giả phát file mp3).
