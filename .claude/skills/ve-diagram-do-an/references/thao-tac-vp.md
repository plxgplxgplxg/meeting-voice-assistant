# Thao tác trên Visual Paradigm Online

Dùng công cụ Claude in Chrome (`mcp__claude-in-chrome__*`), không dùng Computer Use. Những điều ghi ở đây đã thử thật ngày 22/12/2026, trừ mục "Chưa thử".

## Mở biểu đồ

`https://online.visual-paradigm.com/app/diagrams/#diagram:proj=0&type=<TYPE>`, mở bằng `navigate` với `newTab: true`, chờ khoảng 3 giây.

| Loại | TYPE | | Loại | TYPE |
|---|---|---|---|---|
| Use case | `UseCaseDiagram` | | State | `StateMachineDiagram` |
| Activity | `ActivityDiagram` | | Component | `ComponentDiagram` |
| Sequence | `SequenceDiagram` | | Deployment | `DeploymentDiagram` |
| Class | `ClassDiagram` | | Package | `PackageDiagram` |
| ERD | `ERDiagram` | | | |

- Bản vẽ chưa `File` > `Save` sẽ **mất** khi tải lại hoặc điều hướng tab. Vẽ xong hình nào lưu ngay hình đó.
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

## Xuất ảnh

1. Menu `Export` > `Save as PNG`. Hộp thoại có Scale (đặt 300%) và Border Width.
2. `Export`, rồi nút `Download` trong hộp thoại Save as. Tệp về `~/Downloads/Untitled.png` (hoặc `Untitled (1).png`): lấy tệp mới nhất, kiểm tra giờ tạo.
3. Nhãn "Made with VisualParadigm" nằm đè lên góc trên bên phải của ảnh.

Nếu Chrome bật hộp thoại chọn nơi lưu, nhờ người dùng tắt "Hỏi vị trí lưu từng tệp" trong phần cài đặt tải xuống.

## Chưa thử, cần làm thử một lần trước

- Scale 300% (mới thử 200%).
- Kéo khung System trùm lên các hình đã vẽ. Nên vẽ khung **trước**, rồi đặt use case lên trên.
- Vẽ aggregation, composition, realization, reply message: chưa rõ chiều kéo, vẽ một đường rồi nhìn đầu ký hiệu.

## Cách nhanh đã dùng (23/12/2026), ưu tiên hơn thao tác chuột

Tài khoản của người dùng đã đăng nhập sẵn. Người dùng yêu cầu **lưu mỗi hình** (`File` > `Save`, tên file = tên hình, project `Draft`) và **không xóa** biểu đồ nào.

1. Trang dùng mxGraph. Lấy đối tượng graph bằng `javascript_tool`: bọc `mxGraph.prototype.getSelectionCell`, `isEnabled`, `getCellAt` để gán `window.__g = this`, rồi bấm vào canvas và `cmd+a`.
2. Kéo mỗi loại hình và mỗi loại đường một lần bằng chuột để có mẫu mặc định của VP. Dựng phần còn lại bằng `g.model.cloneCell(mẫu)`, `g.addCell`, `g.addEdge`, đổi `label` bằng `value.setAttribute`. Không đụng style màu.
3. Elip cần `perimeter=ellipsePerimeter` để đầu đường chạm mép. Nhãn include, extend đặt `label` là `\n ` để chữ nằm trên đường. Actor bỏ `whiteSpace=wrap`.
4. **Lấy ảnh bằng chụp màn hình** (người dùng yêu cầu, nhanh hơn tải về): phóng hình cho vừa bề ngang vùng chụp, `computer zoom` với `save_to_disk: true`; hình cao hơn một khung thì chụp hai phần rồi ghép bằng `python3 -I scripts/ghep_anh.py <tên> <trái> <rộng> <cao> <png>@<top> ...`. Xuất SVG rồi `scripts/svg2png.py` chỉ dùng khi cần nhãn "Made with VisualParadigm".
5. VP chỉ giữ **dòng con gốc** (thuộc tính, phương thức, cột) sau khi tải lại: thêm bằng mục menu `Add Attribute`, `Add Operation`, `Add Column` (bọc `mxPopupMenu.prototype.addItem` để lấy hàm), đặt tên bằng trình sửa tại chỗ. Nạp XML hoặc tự tạo cell con thì tải lại sẽ vỡ.
6. ERD: VP không cho thả đường quan hệ rời, tạo đường bằng `g.insertEdge` với `startArrow`, `endArrow` là `ERmandOne`, `ERzeroToOne`, `ERzeroToMany`, `ERoneToMany`.
7. Association của VP không vẽ được đầu mũi tên; dùng đường thường `endArrow=open`. Không dùng ô `Line end` trên đường Association (làm hỏng hình).
8. Node lồng nhau (deployment): nhân bản từ một mẫu **chưa có con** (`cloneCells([mẫu], false)`), nếu không số node tăng theo cấp số nhân. Waypoint của đường giữa hai node con tính tương đối theo node cha.
9. Sau khi lưu luôn tải lại trang một lần để chắc hình còn nguyên.
