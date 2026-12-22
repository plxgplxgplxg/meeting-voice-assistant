# Nguồn phụ trợ của quyển đồ án

Quyển nộp nằm ở `../SOICT_DATN_Application_VIE_Template` và giữ đúng cấu trúc template. Thư mục này chứa những thứ không thuộc template.

- `noi-dung/`: bản Markdown của các chương, cùng tên với tệp trong `Chuong/`.
- `scripts/md2tex.py`: sinh lại `Chuong/*.tex` từ `noi-dung/`. Chạy lệnh này sẽ **ghi đè** mọi chỉnh sửa trực tiếp trong tệp `.tex` của các chương 1 đến 6 và hai phụ lục.
- `scripts/pack.py`: đóng gói quyển thành `out/DoAn-LaTeX.zip`.
- `so-do/`: mã nguồn PlantUML và `render.sh`.
- `ban-nhap-cu/`: bản nháp và hình cũ, không dùng trong quyển.
