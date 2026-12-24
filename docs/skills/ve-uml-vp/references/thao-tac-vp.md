# Thao tác trên Visual Paradigm Online

Dùng công cụ Claude in Chrome (`mcp__claude-in-chrome__*`), không dùng Computer Use. Ghi chép từ lần dùng thật tháng 12/2026; giao diện VP có thể đã đổi, thấy khác thì tin ảnh chụp màn hình.

Có hai cách vẽ: bằng chuột (các mục dưới đây) và dựng hàng loạt qua mxGraph (mục "Dựng nhanh"). Hình trên khoảng 10 phần tử thì nên dựng nhanh, nhưng vẫn phải biết thao tác chuột để tạo mẫu và chỉnh sửa.

## Mở biểu đồ

`https://online.visual-paradigm.com/app/diagrams/#diagram:proj=0&type=<TYPE>`, mở bằng `navigate` với `newTab: true`, chờ khoảng 3 giây.

| Loại | TYPE | | Loại | TYPE |
|---|---|---|---|---|
| Use case | `UseCaseDiagram` | | State | `StateMachineDiagram` |
| Activity | `ActivityDiagram` | | Component | `ComponentDiagram` |
| Sequence | `SequenceDiagram` | | Deployment | `DeploymentDiagram` |
| Class | `ClassDiagram` | | Package | `PackageDiagram` |
| ERD | `ERDiagram` | | | |

- Ở chế độ khách, bản vẽ **không được lưu**: không tải lại, không điều hướng tab đang vẽ, vẽ xong hình nào xuất ngay hình đó.
- Nếu người dùng đã đăng nhập sẵn và muốn giữ bản vẽ: `File` > `Save`, tên tệp = tên hình. Lưu xong tải lại trang một lần để chắc hình còn nguyên.
- Tab còn bản vẽ chưa lưu sẽ không đóng được bằng công cụ. Cứ để đó và báo người dùng tự đóng.
- Dán XML của draw.io không hoạt động, menu File cũng không có Import. Phải vẽ bằng chuột.

## Tọa độ

- Khung ảnh chụp có thể đổi giữa hai lần chụp (đã gặp 1512x805 và 1568x782), zoom và vị trí cuộn cũng tự đổi. **Chụp lại rồi mới dùng tọa độ**, nhất là khi bắt đầu một loạt thao tác mới. Không dùng lại tọa độ pixel từ hình trước hay từ tài liệu này.
- Thước ở mép canvas cho đơn vị canvas. Lấy hai vạch thước để tính `px = gốc + tỉ lệ x đơn vị`. Ở zoom 100% tỉ lệ khoảng 0,94.
- Thả hình gần chỗ cần, rồi đặt chính xác bằng số trong tab Arrange.

## Tiết kiệm lượt gọi

- Gộp thao tác bằng `browser_batch`, mỗi loạt khoảng 15 đến 35 bước, kết thúc bằng một ảnh chụp. Tọa độ trong một loạt lấy từ ảnh chụp trước loạt đó.
- Làm thử một đường hoặc một hình của mỗi kiểu, xem đúng rồi mới làm hàng loạt.
- Ảnh kiểm tra nhanh dùng `scale: 0.6`; soi chi tiết dùng `zoom`.
- Hình giống nhau: chỉnh cỡ một hình, rồi `cmd+D` để nhân bản.

## Hình và chữ

- Thêm hình: `left_click_drag` từ biểu tượng trong bảng bên trái ra canvas. Rê chuột lên biểu tượng để xem tên.
- Đặt tên: `double_click` vào hình, `cmd+a`, `type`, rồi bấm vào vùng trống để lưu. Không bấm Escape khi đang sửa.
- Xuống dòng trong tên: `key` với `shift+Enter`. Ký tự xuống dòng trong `type` làm mất dòng đầu.
- Bấm một lần để chọn; kéo thân hình là di chuyển nó. Lỡ tay thì `cmd+z`.
- Bảng bên phải bật tắt bằng nút trên cùng của cột biểu tượng ngoài cùng bên phải. Không chọn gì thì nó hiện bảng Diagram.
- Cỡ và vị trí: tab Arrange, các ô Width, Height, Left, Top. Với **từng ô**: `triple_click`, `type`, `key Return`, `wait 1`. Sửa liền nhiều ô không chờ, hoặc xác nhận bằng Tab, làm mất tiêu điểm và các ô sau không nhận số. Chụp lại để chắc số đã vào.
- Cỡ chữ: tab Text. Mặc định 12 cho hình, 11 cho đường.
- Nhãn tác nhân bị ngắt mỗi từ một dòng: chọn tác nhân, tab Text, bỏ `Word Wrap`.
- `Send to Back` trong tab Arrange để đưa khung ra sau.

## Đường nối

1. Bấm vào vùng trống để bỏ chọn.
2. `hover` vào hình nguồn, `wait 1`. Bốn mũi tên xanh nhạt hiện ra, cách mép hình khoảng 20 đến 30 px.
3. `left_click_drag` từ **mũi tên xanh** tới mép hình đích. Kéo từ thân hình sẽ làm hình bị dời.
4. Một bảng nhỏ hiện các loại quan hệ hợp lệ. `wait 1` rồi bấm loại cần dùng. Không bấm Escape, đường sẽ bị hủy.

Vị trí trong bảng nhỏ: biểu tượng đầu tiên nằm ngay tại điểm thả, các biểu tượng sau cách nhau 50 px về bên phải, mỗi hàng 5 cái. Nếu thả gần mép dưới, bảng bị đẩy lên và không còn khớp điểm thả: phải chụp ảnh rồi mới bấm.

- Thả đúng vào **mép** hình đích, đường sẽ gắn cố định tại đó. Thả sâu bên trong thì đường đâm vào trong hình.
- Kiểu đường: chọn đường, bấm biểu tượng đường gấp khúc trên thanh công cụ. Mục đầu là thẳng, mục hai là gấp khúc vuông góc. Kiểu đã chọn được giữ cho các đường vẽ sau.
- Sửa đầu đường: chọn đường, kéo chấm tròn ở đầu. Đầu gắn vào hình elip mà lơ lửng ngoài mép thì kéo lại cho chạm mép.
- Mũi tên ngược: tab Arrange, nút `Reverse`.
- Chọn đường: bấm vào chỗ trống nhãn trên đường.

**Chiều kéo** (đầu ký hiệu nằm ở phía bắt đầu kéo với extend và generalization):

| Quan hệ | Kéo từ | Tới |
|---|---|---|
| Association | bên này | bên kia |
| Include | use case gốc | use case được include |
| Extend | use case gốc | use case mở rộng |
| Generalization | cha | con |

Sau khi kéo luôn nhìn lại đầu mũi tên; sai thì `Reverse`.

## Nhãn trên đường không bị gạch ngang

Nhãn mặc định nằm đè lên đường. Không được chữa bằng `Background Color`. Cách đã thử: `double_click` vào giữa đường, `cmd+a`, gõ nhãn, `shift+Enter`, gõ một dấu cách, bấm ra ngoài. Dòng trống phía dưới đẩy chữ lên trên đường.

Căn dọc và Spacing trong tab Text không có tác dụng với nhãn message. Kéo nhãn của message sẽ dời cả message lên xuống, tiện để chỉnh khoảng cách dọc.

## Dựng nhanh qua mxGraph

Trang VP dùng mxGraph. Chỉ dùng cách này trên tab biểu đồ mới do mình mở.

1. Lấy đối tượng graph bằng `javascript_tool`: bọc `mxGraph.prototype.getSelectionCell`, `isEnabled`, `getCellAt` để gán `window.__g = this`, rồi bấm vào canvas và `cmd+a`.
2. Kéo mỗi loại hình và mỗi loại đường một lần bằng chuột để có mẫu mặc định của VP. Dựng phần còn lại bằng `g.model.cloneCell(mẫu)`, `g.addCell`, `g.addEdge`, đổi `label` bằng `value.setAttribute`. Không đụng style màu.
3. Elip cần `perimeter=ellipsePerimeter` để đầu đường chạm mép. Nhãn include, extend thêm một dòng trống phía dưới để chữ nằm trên đường. Actor bỏ `whiteSpace=wrap`.
4. VP chỉ giữ **dòng con gốc** (thuộc tính, phương thức, cột) sau khi tải lại: thêm bằng mục menu `Add Attribute`, `Add Operation`, `Add Column` (bọc `mxPopupMenu.prototype.addItem` để lấy hàm), đặt tên bằng trình sửa tại chỗ. Tự tạo cell con thì tải lại sẽ vỡ.
5. ERD: VP không cho thả đường quan hệ rời, tạo đường bằng `g.insertEdge` với `startArrow`, `endArrow` là `ERmandOne`, `ERzeroToOne`, `ERzeroToMany`, `ERoneToMany`.
6. Association của VP không vẽ được đầu mũi tên: dùng đường thường `endArrow=open`. Không dùng ô `Line end` trên đường Association, nó làm hỏng hình.
7. Node lồng nhau (deployment): nhân bản từ mẫu **chưa có con** (`cloneCells([mẫu], false)`), nếu không số node tăng theo cấp số nhân. Waypoint của đường giữa hai node con tính tương đối theo node cha.

## Xuất ảnh

Tệp tải về nằm trong thư mục Downloads, tên thường là `Untitled`: lấy tệp mới nhất và kiểm tra giờ tạo. Nếu Chrome hỏi nơi lưu, nhờ người dùng tắt "Hỏi vị trí lưu từng tệp".

- **Chế độ khách:** `Export` > `Save as PNG`, Scale 300%, `Export`, rồi `Download`. Chép ảnh vào `export_dir/<tên>.png`. Scale 300% chưa được thử ở chế độ khách (200% thì được): không có thì dùng 200% và `check --scale 2`.
- **Đã đăng nhập:** hộp thoại PNG có thể không có Scale. Khi đó xuất SVG ở 300%, rồi chạy `python3 -I <skill>/scripts/hinh.py svg2png <tệp.svg> <tên>`.
- **Khi không xuất được:** chụp vùng chứa hình bằng `computer zoom` với `save_to_disk: true`. Hình cao hơn một khung thì cuộn và chụp nhiều phần gối nhau, giữ nguyên vùng chụp và mức zoom, rồi ghép:

```bash
python3 -I <skill>/scripts/hinh.py stitch <tên> --region-width 820 --left 40 --width 700 --height 900 a.png@20 b.png@-480
```

Các số tính bằng pixel màn hình, gốc là góc trên bên trái của vùng chụp. Số sau `@` là vị trí mép trên của hình trong ảnh đó, âm khi mép trên đã cuộn khỏi khung. Với ảnh ghép, `--scale` của lệnh `check` bằng bề rộng ảnh (pixel) chia cho bề rộng hình (đơn vị canvas).

## Chưa rõ, làm thử một lần trước

- Kéo khung System trùm lên các hình đã vẽ. Nên vẽ khung **trước**, rồi đặt use case lên trên.
- Chiều kéo của aggregation, composition, realization, reply message: vẽ một đường rồi nhìn đầu ký hiệu.
