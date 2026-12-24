# Quy tắc theo từng loại biểu đồ

Tên biểu tượng theo bảng hình của VP Online. Guard viết trong `[ ]`. Chữ trong một hình cùng cỡ, đường ưu tiên thẳng hoặc gấp khúc vuông góc, không trộn hai kiểu trong một nhóm quan hệ.

## Use case (tiếng Việt)

- Tác nhân ngoài khung hệ thống: người bên trái, hệ thống ngoài bên phải. Tác nhân hệ thống ghi `<<hệ thống>>` ở dòng trên tên.
- Khung là hình `System`, tên "Hệ thống Meeting Voice Assistant", chứa mọi use case.
- Use case là động từ cộng danh từ. Mọi elip cùng cỡ, đủ rộng cho nhãn dài nhất. Nhãn dài ngắt hai dòng thay vì kéo elip quá rộng.
- Tác nhân nối use case bằng Association nét liền, không mũi tên. **Không có Association giữa hai use case**; nét liền duy nhất được phép giữa hai use case là Generalization.
- `<<Include>>`: mũi tên từ use case gốc tới use case được include. `<<Extend>>`: mũi tên từ use case mở rộng về use case gốc. Trong `.puml`, `A ..> B : <<include>>` và `A <.. B : <<extend>>` đã đúng chiều này.
- Use case chính mang mã `UC-01` đến `UC-17`, tên đúng như Bảng "Danh sách use case" ở Chương 2; dùng cùng tên đó trong mọi hình, bảng và câu chữ. Tác nhân chỉ lấy trong bảng tác nhân.
- Chỉ vẽ use case là mục tiêu của người dùng. Thao tác giao diện hoặc bước bên trong (nghe đoạn trích dẫn, chọn câu hỏi soạn sẵn, kiểm tra phiên bản) thì ghi trong bảng đặc tả, không vẽ thành elip.
- Generalization giữa hai tác nhân, hoặc giữa use case cha và các trường hợp cụ thể của nó: `Con -|> Cha`, tam giác rỗng ở cha. Đường này dễ cắt qua nhãn của tác nhân phía trên: nối từ cạnh bên bằng đường gấp khúc, hoặc kéo đầu dưới ra khỏi nhãn.
- Xếp cột: use case nối với tác nhân ở cột trái, use case include hoặc extend ở cột phải, ngang hàng với use case gốc.

## Activity (tiếng Việt; riêng act-rag tiếng Anh)

- Làn `|Tên|` trong `.puml` là một cột của Vertical Swimlane. Bấm chuột phải vào tiêu đề làn để `Insert Partition After`.
- Dùng Initial Node, Action, Decision Node, Merge Node, Fork Node, Join Node, Activity Final Node và Control Flow (biểu tượng CF).
- Quyết định là hình thoi không chữ, guard đặt trên từng nhánh ra. Nhánh rẽ phải gộp lại bằng Merge Node. `repeat` là hình thoi có một nhánh quay lên.
- Fork và Join mặc định là thanh đứng. Luồng chạy từ trên xuống thì đổi Width và Height để thành thanh ngang.
- Luồng chính đi thẳng xuống, đường quay lui đi sát mép làn.

## Sequence (tiếng Anh)

- Thứ tự trái sang phải đúng như khai báo trong `.puml`. `actor` là Actor, `boundary`, `control` là lifeline Boundary, Control; `participant` và `database` là LifeLine thường.
- Tên dạng `:Class` hoặc `name:Class`, gạch chân (nút U trong tab Text).
- Các lifeline cao bằng nhau, đầu trên thẳng hàng. Kéo dài lifeline trước khi vẽ message.
- Vẽ message từ trên xuống, cách nhau đều khoảng 28 đến 34 đơn vị.
- `->` là Message đồng bộ (đầu tam giác đặc). `->>` là bất đồng bộ: chọn message rồi đánh dấu `Asynchronous` trong tab Style. `-->` và `-->>` là Reply Message nét đứt. Message tới chính nó dùng Self Message.
- Thả message vào LifeLine, VP tự tạo thanh kích hoạt. Kéo dài thanh theo `++` và `--` trong `.puml`.
- Khung: có sẵn `alt`, `loop`, `ref`. Các khung `opt`, `break`, `par` lấy khung loop rồi đổi `Operator kind` trong tab Style. Nhấp đúp vào khung để nhập điều kiện. Khung phải trùm hết các lifeline tham gia.
- Nhãn dài hơn khoảng giữa hai lifeline thì ngắt dòng.

## Class (tiếng Anh)

- Dùng Class và Interface. Bấm chuột phải để `Add Attribute`, `Add Operation`, rồi gõ luôn nội dung; xong dùng `Fit Size to Content`.
- Thành viên viết đúng như nguồn: `- name : Type`, `+ name(param : Type) : Type`. `<<entity>>` ghi ở dòng trên tên lớp.
- `-->` association có hướng, `..>` dependency, `<|..` realization (tam giác ở interface), `*--` composition (hình thoi đặc ở lớp chứa).
- Bội số đặt sát hai đầu đường, không đè đường.
- Khối `package` trong class-tro-ly vẽ bằng hình Package làm khung chứa.

## Package (tiếng Anh)

- Tên gói viết thường. Quan hệ dùng `<<import>>` (biểu tượng có chữ i), nét đứt, mũi tên chỉ vào gói được dùng.
- Xếp tầng từ trên xuống: gói gọi ở trên, gói được gọi ở dưới, mũi tên luôn đi xuống.

## State (tiếng Anh)

- Dùng State, Initial, Final State, Transition. Nhãn dạng `event [guard] / action()`.
- Trạng thái lồng (`Processing`): vẽ State lớn làm khung, đặt trạng thái con bên trong.
- `do / ...` là hoạt động trong trạng thái, ghi ở dòng dưới tên.

## Component và Deployment (tiếng Anh)

- Component dùng hình Component, stereotype ở dòng trên tên. Deployment dùng Node, node con nằm trong node `Application Server`.
- `database` trong component-kien-truc: vẽ bằng Component có stereotype `<<database>>`, vì bảng hình không có hình trụ.
- Đường nối ghi giao thức như nguồn. Đường gấp khúc, không cắt qua khối.

## ERD (tiếng Anh)

- Dùng Entity. Bấm chuột phải để `Add Column`, gõ luôn nội dung. Dòng `*` trong nguồn nghĩa là NOT NULL: bỏ dấu `*`, còn `<<PK>>`, `<<FK>>`, `<<UK>>` ghi thành ` PK`, ` FK`, ` UK` ở cuối dòng.
- Quan hệ: chọn đường rồi đặt `From end` và `To end` ở đầu tab Style theo bảng sau.

| Ký hiệu nguồn | Cardinality |
|---|---|
| `\|\|` | Exactly One |
| `o\|` hoặc `\|o` | Zero or One |
| `}o` hoặc `o{` | Zero or More |
| `}\|` hoặc `\|{` | One or More |

- From là hình bắt đầu kéo, To là hình thả vào. Đường tự quan hệ (`follows`, `reverts`) vòng ra cạnh bên và ghi nhãn.
- Đổi đường cong mặc định sang gấp khúc vuông góc. Thực thể có nhiều quan hệ nhất đặt giữa.
