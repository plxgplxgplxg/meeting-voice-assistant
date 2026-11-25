# Quyển đồ án tốt nghiệp — bản Markdown theo mẫu SOICT

Thư mục này là bản thảo quyển ĐATN của đề tài **Hệ thống phiên âm, tóm tắt và hỏi đáp nội dung cuộc họp** (Meeting Voice Assistant), viết bằng Markdown và **giữ nguyên cấu trúc** của file mẫu `SOICT_DATN_Application_VIE_Template.pdf` (Đại học Bách khoa Hà Nội, Trường Công nghệ Thông tin và Truyền thông).

Nội dung được viết từ mã nguồn và tài liệu của repository tại thời điểm 25/11/2026 (nhánh `refactor/phase-1-security-and-processing`). Phần lý thuyết dẫn nguồn từ bài báo, sách, tiêu chuẩn hoặc tài liệu chính thống, liệt kê theo IEEE trong [70-tai-lieu-tham-khao.md](70-tai-lieu-tham-khao.md).

## 1. Thứ tự ghép quyển

Các file được đánh số theo đúng thứ tự trang của mẫu. Ghép theo thứ tự tên file là ra quyển hoàn chỉnh.

| File | Trang tương ứng trong mẫu |
|---|---|
| [00-bia-ngoai.md](00-bia-ngoai.md) | Bìa ngoài |
| [01-bia-trong.md](01-bia-trong.md) | Bìa trong (có chữ ký GVHD) |
| [02-loi-cam-on.md](02-loi-cam-on.md) | LỜI CẢM ƠN |
| [03-tom-tat-noi-dung-do-an.md](03-tom-tat-noi-dung-do-an.md) | TÓM TẮT NỘI DUNG ĐỒ ÁN |
| [04-abstract.md](04-abstract.md) | ABSTRACT |
| [05-muc-luc.md](05-muc-luc.md) | MỤC LỤC |
| [06-danh-muc-hinh-ve.md](06-danh-muc-hinh-ve.md) | DANH MỤC HÌNH VẼ |
| [07-danh-muc-bang-bieu.md](07-danh-muc-bang-bieu.md) | DANH MỤC BẢNG BIỂU |
| [08-danh-muc-thuat-ngu-va-tu-viet-tat.md](08-danh-muc-thuat-ngu-va-tu-viet-tat.md) | DANH MỤC THUẬT NGỮ VÀ TỪ VIẾT TẮT |
| [10-chuong-1-gioi-thieu-de-tai.md](10-chuong-1-gioi-thieu-de-tai.md) | CHƯƠNG 1. GIỚI THIỆU ĐỀ TÀI |
| [20-chuong-2-khao-sat-va-phan-tich-yeu-cau.md](20-chuong-2-khao-sat-va-phan-tich-yeu-cau.md) | CHƯƠNG 2. KHẢO SÁT VÀ PHÂN TÍCH YÊU CẦU |
| [30-chuong-3-nen-tang-ly-thuyet-va-cong-nghe-su-dung.md](30-chuong-3-nen-tang-ly-thuyet-va-cong-nghe-su-dung.md) | CHƯƠNG 3. NỀN TẢNG LÝ THUYẾT VÀ CÔNG NGHỆ SỬ DỤNG |
| [40-chuong-4-phan-tich-thiet-ke-trien-khai-va-danh-gia-he-thong.md](40-chuong-4-phan-tich-thiet-ke-trien-khai-va-danh-gia-he-thong.md) | CHƯƠNG 4. PHÂN TÍCH THIẾT KẾ, TRIỂN KHAI VÀ ĐÁNH GIÁ HỆ THỐNG |
| [50-chuong-5-cac-giai-phap-va-dong-gop-noi-bat.md](50-chuong-5-cac-giai-phap-va-dong-gop-noi-bat.md) | CHƯƠNG 5. CÁC GIẢI PHÁP VÀ ĐÓNG GÓP NỔI BẬT |
| [60-chuong-6-ket-luan-va-huong-phat-trien.md](60-chuong-6-ket-luan-va-huong-phat-trien.md) | CHƯƠNG 6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN |
| [65-mot-so-luu-y-ve-tai-lieu-tham-khao.md](65-mot-so-luu-y-ve-tai-lieu-tham-khao.md) | MỘT SỐ LƯU Ý VỀ TÀI LIỆU THAM KHẢO (trang hướng dẫn của mẫu) |
| [70-tai-lieu-tham-khao.md](70-tai-lieu-tham-khao.md) | TÀI LIỆU THAM KHẢO |
| [80-phu-luc.md](80-phu-luc.md) | Trang tiêu đề PHỤ LỤC |
| [81-phu-luc-a-huong-dan-viet-do-an-tot-nghiep.md](81-phu-luc-a-huong-dan-viet-do-an-tot-nghiep.md) | A. HƯỚNG DẪN VIẾT ĐỒ ÁN TỐT NGHIỆP |
| [82-phu-luc-b-dac-ta-use-case.md](82-phu-luc-b-dac-ta-use-case.md) | B. ĐẶC TẢ USE CASE |

Mỗi file có liên kết "Trang trước / Trang sau" ở cuối để đọc liền mạch.

Ghép thành một file (cần `bash`):

```bash
bash docs/template-datn/scripts/build-book.sh
```

Kết quả nằm ở `docs/template-datn/build/do-an-tot-nghiep.md`. Nếu máy có Pandoc, script tạo thêm `do-an-tot-nghiep.docx` để chuyển sang file Word/LaTeX của trường.

## 2. Biểu đồ PlantUML

Toàn bộ biểu đồ nằm trong `diagrams/src/*.puml`, mỗi hình một file, tên file trùng mã hình (ví dụ `h2-01-uc-tong-quat.puml` là Hình 2.1). Ảnh render nằm trong `diagrams/out/*.png` và được nhúng vào các chương.

Quy ước vẽ (chi tiết trong [diagrams/src/_style.iuml](diagrams/src/_style.iuml)):

- Ký hiệu theo **OMG UML 2.5.1** (xem tài liệu tham khảo): tác nhân người dùng là hình người (stick figure); hệ thống ngoài là hình người kèm stereotype `«system»`; liên kết tác nhân – use case là đường liền không mũi tên; `«include»`, `«extend»` là mũi tên nét đứt; tổng quát hóa là mũi tên tam giác rỗng.
- Biểu đồ tuần tự dùng ký hiệu Boundary – Control – Entity của Jacobson (`boundary`, `control`, `entity`, `database`), thông điệp đồng bộ là mũi tên liền đầu đặc, thông điệp trả về là nét đứt, khung `alt`/`loop`/`opt` theo UML.
- Biểu đồ hoạt động có làn (partition), nút bắt đầu/kết thúc, nút quyết định có điều kiện gác `[...]`.
- Biểu đồ thực thể liên kết dùng ký hiệu chân chim (Information Engineering), đánh dấu PK/FK.
- Phong cách đơn sắc, font Arial 11, rộng tối đa 875 px (vừa khổ A4) theo skill `plantuml-word-diagrams`.

Render lại sau khi sửa (cần Java; script tự tìm `plantuml.jar` của extension VS Code `jebbs.plantuml` hoặc dùng biến `PLANTUML_JAR`):

```bash
bash docs/template-datn/scripts/render-diagrams.sh
```

`_style.iuml` bật `!pragma layout smetana` để render được khi máy chưa cài Graphviz. Nếu đã cài Graphviz (`dot`), xóa dòng đó để bố cục use case, lớp và ERD đẹp hơn.

## 3. Tài liệu tham khảo, mục lục và danh mục

Trích dẫn trong các chương theo IEEE, đánh số theo thứ tự xuất hiện lần đầu. Danh sách nguồn được khai báo một lần trong `scripts/references.py` (từ điển `REFERENCES`); trang [70-tai-lieu-tham-khao.md](70-tai-lieu-tham-khao.md) được sinh tự động, không sửa tay. Thêm nguồn mới: khai báo khóa trong `REFERENCES`, viết `[@khoa]` vào văn bản rồi chạy:

```bash
python3 -I docs/template-datn/scripts/references.py
```

Script đổi `[@khoa]` thành số, đánh lại số toàn quyển nếu thứ tự thay đổi (bảng số – khóa lưu ở `scripts/citation-numbers.json`) và báo lỗi nếu có khóa chưa khai báo.

Mục lục, danh mục hình vẽ và danh mục bảng biểu được sinh từ tiêu đề và dòng chú thích `*Hình X.Y: ...*`, `*Bảng X.Y: ...*`:

```bash
python3 -I docs/template-datn/scripts/lists.py
```

Markdown không có số trang, nên mỗi mục liên kết tới file chứa nó; khi chuyển sang Word, dùng mục lục tự động của Word để có số trang.

## 4. Những chỗ sinh viên phải tự điền

Các chỗ còn thiếu được đánh dấu `<!-- TODO: ... -->` (không hiện khi render) và/hoặc `[cần bổ sung]`. Tìm nhanh:

```bash
grep -rn "TODO" docs/template-datn/*.md
```

Danh sách chính:

1. Bìa: email sinh viên, ngành/chương trình đào tạo đúng theo Phụ lục A.1, khoa của GVHD, tháng/năm bảo vệ.
2. Lời cảm ơn: viết lại bằng lời của chính sinh viên.
3. Mục 4.3.3: chụp màn hình các chức năng chính từ bản chạy thật, lưu đè các ảnh giữ chỗ trong `images/chuong-4/` (cùng tên tệp).
4. Mục 4.5 và Chương 6: số liệu đo thật (WER, DER, Recall@k, faithfulness, độ trễ p95, chi phí). Hiện tại repository **chưa có** số đo trên dữ liệu thật; quyển không ghi số giả.
5. Phụ lục A: thông tin gáy quyển (kỳ, ngành, MSSV). Ảnh Hình A.1–A.3 đã được trích nguyên từ file mẫu PDF của trường.
6. Bảng 2.1: các ô `[cần kiểm tra khi viết]` về sản phẩm cạnh tranh phải được kiểm tra trực tiếp, không điền theo phỏng đoán.

## 5. Nguồn dữ liệu dùng để viết

| Nội dung | Nguồn trong repository |
|---|---|
| Yêu cầu, use case | `docs/01-requirements/srs.md`, `use-cases.md`, `prd.md` |
| Kiến trúc, tuần tự | `docs/03-architecture/*.md` |
| CSDL | `backend-api/app/models`, `backend-api/alembic/versions`, `docs/04-design/database-erd.md` |
| Thiết kế lớp | `backend-api/app/services`, `ai-service/app/agent` |
| Kiểm thử | `backend-api/tests`, `ai-service/tests`, `frontend/tests`, `docs/05-testing/*.md` |
| Triển khai | `docker-compose.prod.yml`, `nginx/`, `docs/08-deployment/*.md` |
| Khảo sát mô hình ASR (lịch sử) | `docs/02-research-tech/*.md`, `research/asr-experiments/*.ipynb` |
