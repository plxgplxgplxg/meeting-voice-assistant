---
name: ve-uml-vp
description: Vẽ biểu đồ UML và ERD (use case, activity, sequence, class, package, state, component, deployment, ERD) bằng Visual Paradigm Online trong Chrome, xuất PNG và kiểm tra cỡ chữ khi in vào báo cáo hoặc đồ án. Dùng khi người dùng nhờ vẽ, vẽ lại, sửa hoặc xuất biểu đồ bằng Visual Paradigm.
---

# Vẽ biểu đồ bằng Visual Paradigm Online

Trả lời người dùng bằng ngôn ngữ của họ, ngắn gọn. `<skill>` dưới đây là thư mục chứa tệp này. Chạy mọi lệnh từ thư mục gốc của project.

| Cần gì | Đọc tệp |
|---|---|
| Thao tác trên VP Online | `references/thao-tac-vp.md` (đọc trước khi vẽ hình đầu tiên) |
| Ký hiệu và quy tắc từng loại biểu đồ | `references/quy-tac-uml.md` (chỉ đọc mục của loại đang vẽ) |
| Danh sách hình, thư mục, cỡ trang | `ve-uml-vp.json` ở gốc project |

Cần có: Claude in Chrome đang kết nối và Python 3.10 trở lên. Lệnh `stitch` cần thêm Pillow. Không có Claude in Chrome thì báo người dùng, không vẽ thay bằng công cụ khác.

## Lần đầu trong một project

Chưa có `ve-uml-vp.json` thì:

1. Tìm nguồn nội dung: tệp `.puml` có sẵn, tài liệu hoặc mã nguồn. Hỏi gọn những gì không tự suy ra được: cần vẽ hình nào, ảnh cuối đặt ở đâu, chữ trong hình dùng tiếng gì, có quy định riêng của trường hay không.
2. Chạy lệnh sau. Nó tạo cấu hình, thư mục xuất và liệt kê sẵn các `.puml` tìm thấy; không ghi đè cấu hình đã có.

```bash
python3 -I <skill>/scripts/hinh.py init --source docs/diagrams/src --export docs/diagrams/vp --install docs/images
```

3. Sửa `figures`: bỏ hình không cần, điền `type`, `title`, và thứ tự vẽ. Đưa danh sách cho người dùng xác nhận.
4. Hình chưa có `.puml`: viết `.puml` từ tài liệu hoặc mã nguồn, rồi nhờ người dùng duyệt nội dung **trước khi vẽ**.

| Khóa | Ý nghĩa |
|---|---|
| `source_dir`, `export_dir`, `install_dir` | Nơi chứa `.puml`, ảnh vừa xuất, ảnh dùng trong báo cáo. Đường dẫn tính từ tệp cấu hình |
| `text_width_pt`, `text_height_pt` | Vùng chữ của trang, 1 cm = 28,35 pt. Mặc định 425 x 731 (15 x 25,8 cm) |
| `font_size` | Cỡ chữ dùng trên canvas VP |
| `min_printed_pt`, `min_dpi` | Ngưỡng cỡ chữ và độ phân giải khi in |
| `figures.<tên>.width_ratio`, `height_ratio` | Phần bề rộng, bề cao vùng chữ dành cho hình, từ 0 đến 1 |

## Luật bắt buộc

1. **Giữ màu mặc định của Visual Paradigm**, trừ khi người dùng yêu cầu màu khác. Không bấm ô màu mẫu trong tab Style, không đụng `Fill`, `Gradient`, `Shadow`, `Sketch`, `Font Color`, `Background Color`, `Border Color`, `Set as Default Style`, `Paste Style`.
2. **Được chỉnh** cỡ hình, vị trí, cỡ chữ, ngắt dòng, kiểu đường, điểm nối, thứ tự lớp.
3. **Chỉ dùng hình chuẩn của đúng loại biểu đồ.** Không ghép chữ nhật, đường kẻ hay chữ rời để giả một ký hiệu UML.
4. **Nội dung lấy từ `.puml`, không tự thêm, bớt, dịch hoặc đổi tên.** Thấy nguồn sai thì báo người dùng. Bỏ qua `[hidden]`, `skinparam`, `!include`, `!pragma`: chúng chỉ phục vụ dàn trang.
5. **Chữ nằm trọn trong hình**, không bị đường kẻ xuyên qua, không chồng nhau.
6. **Không xoay ngang hình trên trang.** Hình quá rộng thì xếp lại bố cục.
7. Không xóa hoặc che nhãn "Made with VisualParadigm" trong ảnh xuất ra. Chừa trống góc trên bên phải cho nó.
8. Không tạo tài khoản, không nhập mật khẩu, không mua gói, không dùng `Create with AI`. Muốn lưu bản vẽ thì người dùng tự đăng nhập.
9. Không xóa hay ghi đè biểu đồ có sẵn trong tài khoản của người dùng.

## Quy trình cho mỗi hình

1. Đọc `TIEN-DO.md` trong `export_dir` để biết hình tiếp theo.
2. Đọc `.puml`, và ảnh cũ nếu có, để hiểu bố cục.
3. Liệt kê số hình, số đường. Lập lưới tọa độ (x, y, rộng, cao) trước khi vẽ. Xem bề rộng tối đa của từng hình bằng `python3 -I <skill>/scripts/hinh.py limits`.
4. Mở tab mới đúng loại, vẽ theo thứ tự: khung chứa → hình → tên → cỡ và vị trí → đường nối → nhãn.
5. Chụp toàn hình, đối chiếu với danh sách ở bước 3 và mục "Tự kiểm". Sửa xong mới xuất.
6. Xuất ảnh vào `export_dir/<tên>.png`, rồi kiểm tra và mở ảnh ra xem:

```bash
python3 -I <skill>/scripts/hinh.py check <tên> --scale 3
```

7. Cập nhật `TIEN-DO.md`: chưa vẽ, đang vẽ, chờ duyệt, đã duyệt, đã đưa vào báo cáo.

Vẽ **một hình trước**, đưa ảnh cho người dùng duyệt rồi mới vẽ tiếp. Một thao tác lỗi hai ba lần thì chụp màn hình và đổi cách; vẫn không được thì báo người dùng.

## Tự kiểm trước khi xuất

- Đủ số hình, số đường; đúng nhãn, dấu tiếng Việt, bội số, guard.
- Đúng chiều mũi tên, đúng nét liền hoặc nét đứt.
- Đầu đường chạm mép hình; đường không xuyên qua hình hay chữ khác; ít cắt nhau nhất có thể.
- Hình cùng loại cùng cỡ, thẳng hàng, cách đều.
- Góc trên bên phải còn trống chừng 110 x 45 đơn vị.
- Không còn hình thừa rớt ngoài vùng vẽ.

## Đưa vào báo cáo (chỉ khi người dùng đã duyệt)

```bash
python3 -I <skill>/scripts/hinh.py install <tên> [<tên> ...]
```

Lệnh này ghi đè ảnh cùng tên trong `install_dir` và từ chối hình chưa đạt kiểm tra. Nếu project có script sinh lại ảnh PlantUML vào cùng thư mục, nhắc người dùng đừng chạy nữa. Sau đó build lại báo cáo theo cách của project và xem trang chứa hình. Không commit hay push khi chưa được yêu cầu.
