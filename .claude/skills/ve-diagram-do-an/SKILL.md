---
name: ve-diagram-do-an
description: Vẽ lại 30 biểu đồ của đồ án Meeting Voice Assistant (use case, activity, sequence, class, package, state, component, deployment, ERD) bằng Visual Paradigm Online trong Chrome, xuất PNG và đưa vào quyển LaTeX. Dùng khi người dùng nhờ vẽ, sửa, vẽ tiếp hoặc xuất diagram đồ án, hoặc nhắc tới Visual Paradigm.
---

# Vẽ biểu đồ đồ án bằng Visual Paradigm Online

Trả lời người dùng bằng tiếng Việt có dấu, ngắn gọn. Mọi đường dẫn dưới đây tính từ thư mục gốc của repo.

| Cần gì | Đọc tệp |
|---|---|
| Thao tác chuột, phím trên VP Online | `references/thao-tac-vp.md` (đọc trước khi vẽ hình đầu tiên) |
| Ký hiệu và quy tắc của từng loại biểu đồ | `references/quy-tac-uml.md` (chỉ đọc mục của loại đang vẽ) |
| Danh sách 30 hình, cỡ hình, gợi ý bố cục | `references/danh-muc-hinh.md` |
| Nội dung chính xác của một hình | `docs/do-an-nguon/so-do/src/<tên>.puml` |

## Luật bắt buộc

1. **Giữ nguyên màu mặc định của Visual Paradigm.** Không đổi màu nền, màu chữ, màu viền, gradient hay bóng của bất kỳ hình, nhãn hoặc đường nào. Cụ thể: không bấm ô màu mẫu trong tab Style; không đụng `Fill`, `Gradient`, `Shadow`, `Sketch`; không đụng `Font Color`, `Background Color`, `Border Color` trong tab Text; không dùng `Set as Default Style`, `Paste Style`, `Edit Style`. ERD mặc định màu cam, các loại khác màu xanh nhạt: cứ để vậy.
2. **Được chỉnh** cỡ hình, vị trí, cỡ chữ, ngắt dòng, kiểu đường (thẳng hoặc gấp khúc), điểm nối, thứ tự lớp, để hình đẹp, dễ đọc và vừa quyển.
3. **Chỉ dùng hình chuẩn trong bảng hình của đúng loại biểu đồ.** Không ghép hình chữ nhật, đường kẻ rời hay chữ rời để giả một ký hiệu UML.
4. **Nội dung lấy từ tệp `.puml`, không tự thêm, bớt, dịch hoặc đổi tên.** Nếu thấy nguồn sai thì báo người dùng, không tự sửa. Các dòng `[hidden]`, `skinparam`, `!include`, `!pragma` và chuỗi `<U+00A0>` chỉ phục vụ dàn trang PlantUML: bỏ qua.
5. **Chữ nằm trọn trong hình**, không tràn, không bị đường kẻ xuyên qua, không chồng lên nhau.
6. **Không xoay ngang hình trên trang.** Hình quá rộng thì xếp lại bố cục.
7. Hình phân tích (use case, activity ở Chương 2 và Phụ lục B) dùng tiếng Việt; hình thiết kế dùng tiếng Anh. Tệp `.puml` đã đúng sẵn.
8. Không xóa hoặc che nhãn "Made with VisualParadigm". Chừa trống góc trên bên phải cho nó.
9. Vẽ trong tài khoản người dùng đã đăng nhập sẵn, lưu mỗi hình vào project `Draft` (tên file = tên hình), không xóa biểu đồ nào. Nếu chưa đăng nhập thì nhờ người dùng tự đăng nhập. Không tạo tài khoản, không bấm mua gói, không dùng `Create with AI`.

## Quy trình cho mỗi hình

1. Mở `docs/do-an-nguon/so-do/vp/TIEN-DO.md` để biết hình tiếp theo (chưa có thì tạo, xem cuối tệp này).
2. Đọc `.puml` của hình, rồi xem PNG hiện có `docs/SOICT_DATN_Application_VIE_Template/Hinhve/so-do/<tên>.png` để hiểu bố cục.
3. Liệt kê số hình và số đường cần có. Lập lưới tọa độ (x, y, rộng, cao theo đơn vị canvas) nằm trong **cỡ đích** của danh mục. Lập trước khi bấm chuột.
4. Mở tab mới đúng `type`, vẽ theo thứ tự: khung chứa (nếu có) → hình → tên → cỡ và vị trí → đường nối → nhãn.
5. Chụp màn hình toàn hình, đối chiếu từng mục với danh sách ở bước 3 và mục "Tự kiểm" bên dưới. Sửa xong mới xuất.
6. Xuất PNG 300%, chuyển thành `docs/do-an-nguon/so-do/vp/<tên>.png`, chạy `python3 -I .claude/skills/ve-diagram-do-an/scripts/kiem_tra_hinh.py <tên>`, rồi mở ảnh ra xem.
7. Ghi kết quả vào `TIEN-DO.md`.

Vẽ `uc-cuoc-hop` trước, đưa ảnh cho người dùng xem và chờ duyệt. Được duyệt rồi mới vẽ tiếp, theo thứ tự trong danh mục. Khi một thao tác lỗi hai ba lần, dừng lại chụp màn hình và đổi cách; vẫn không được thì báo người dùng.

## Tự kiểm trước khi xuất

- Đủ số hình, số đường; đúng từng nhãn, dấu tiếng Việt, bội số, guard.
- Đúng chiều mũi tên và đúng nét liền hoặc nét đứt.
- Mỗi đầu đường chạm mép hình; đường không đi xuyên qua hình hay chữ khác; ít cắt nhau nhất có thể.
- Các hình cùng loại cùng cỡ, thẳng hàng, cách đều.
- Màu vẫn là mặc định.
- Góc trên bên phải còn trống chừng 110 x 45 đơn vị.
- Không còn hình thừa hoặc hình rớt ngoài vùng vẽ (chúng làm ảnh xuất ra rộng thêm).

## Đưa vào quyển (chỉ khi người dùng đã duyệt)

```bash
python3 -I .claude/skills/ve-diagram-do-an/scripts/kiem_tra_hinh.py --install <tên> [<tên> ...]
cd docs/SOICT_DATN_Application_VIE_Template && tectonic DoAn.tex && pdfinfo DoAn.pdf | grep Pages
```

- `--install` ghi đè ảnh cũ trong `Hinhve/so-do`. Ảnh PlantUML cũ có thể sinh lại bằng `docs/do-an-nguon/so-do/render.sh`. Vì vậy **không chạy `render.sh` sau khi đã đưa ảnh VP vào**, nó sẽ ghi đè ngược lại.
- Muốn đổi độ rộng hình trong quyển thì sửa trong `docs/do-an-nguon/noi-dung/*.md` rồi chạy `python3 -I docs/do-an-nguon/scripts/md2tex.py`; sửa thẳng `Chuong/*.tex` sẽ bị ghi đè.
- Quyển phải còn trong khoảng 80 đến 90 trang (trước khi thay hình là 89). Mở trang PDF chứa hình để xem lại.
- Cuối cùng chạy `python3 -I docs/do-an-nguon/scripts/pack.py`. Không commit hay push khi chưa được yêu cầu.

## Mẫu `TIEN-DO.md`

```markdown
| Hình | Trạng thái | Ghi chú |
|---|---|---|
| uc-cuoc-hop | chờ duyệt | |
```

Trạng thái: chưa vẽ, đang vẽ, chờ duyệt, đã duyệt, đã vào quyển.
