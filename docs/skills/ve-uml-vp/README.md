# ve-uml-vp

Skill cho Claude Code: vẽ biểu đồ UML và ERD bằng Visual Paradigm Online, xuất PNG và kiểm tra chữ có đủ lớn khi in hay không.

## Cần có

- Claude Code, và Claude in Chrome đã kết nối
- Python 3.10 trở lên; `pip install pillow` nếu cần ghép ảnh chụp

## Cài đặt

Chép thư mục `ve-uml-vp` vào một trong hai nơi, rồi mở phiên Claude Code mới:

- `~/.claude/skills/`: dùng cho mọi project
- `<project>/.claude/skills/`: chỉ dùng cho project đó

## Sử dụng

Mở Claude Code tại project của bạn và gõ, ví dụ:

    /ve-uml-vp vẽ biểu đồ use case tổng quát từ docs/dac-ta.md

Lần đầu, Claude tạo `ve-uml-vp.json` ở gốc project để ghi danh sách hình và các thư mục. Chưa có tệp PlantUML cũng được: Claude viết từ tài liệu của bạn và chờ bạn duyệt nội dung trước khi vẽ.

Bản vẽ ở chế độ khách không được lưu. Muốn giữ lại để sửa sau, hãy tự đăng nhập Visual Paradigm Online trong Chrome trước.
