# A. HƯỚNG DẪN VIẾT ĐỒ ÁN TỐT NGHIỆP

<!--
Phụ lục này giữ nguyên nội dung hướng dẫn của file mẫu SOICT để đúng cấu trúc quyển.
Phần cú pháp LaTeX của mẫu được trình bày song song với cú pháp Markdown tương đương dùng trong thư mục này.
Nếu GVHD yêu cầu bỏ phụ lục hướng dẫn khỏi bản nộp, xóa file này và cập nhật Mục lục.
-->

### Quy định chung

Dưới đây là một số quy định và hướng dẫn viết đồ án tốt nghiệp mà bắt buộc sinh viên phải đọc kỹ và tuân thủ nghiêm ngặt.

Sinh viên cần đảm bảo tính thống nhất toàn báo cáo (font chữ, căn dòng hai bên, hình ảnh, bảng, margin trang, đánh số trang, v.v.). Để làm được như vậy, sinh viên chỉ cần sử dụng các định dạng theo đúng template ĐATN này. Khi paste nội dung văn bản từ tài liệu khác của mình, sinh viên cần chọn kiểu Copy là "Text Only" để định dạng văn bản của template không bị phá vỡ/vi phạm.

Tuyệt đối cấm sinh viên đạo văn. Sinh viên cần ghi rõ nguồn cho tất cả những gì không tự mình viết/vẽ lên, bao gồm các câu trích dẫn, các hình ảnh, bảng biểu, v.v. Khi bị phát hiện, sinh viên sẽ không được phép bảo vệ ĐATN.

Tất cả các hình vẽ, bảng biểu, công thức, và tài liệu tham khảo trong ĐATN nhất thiết phải được SV giải thích và tham chiếu tới ít nhất một lần. Không chấp nhận các trường hợp sinh viên đưa ra hình ảnh, bảng biểu tùy hứng và không có lời mô tả/giải thích nào.

Sinh viên tuyệt đối không trình bày ĐATN theo kiểu viết ý hoặc gạch đầu dòng. ĐATN không phải là một slide thuyết trình; khi người đọc không hiểu sẽ không có ai giải thích hộ. Sinh viên cần viết thành các đoạn văn và phân tích, diễn giải đầy đủ, rõ ràng. Câu văn cần đúng ngữ pháp, đầy đủ chủ ngữ, vị ngữ và các thành phần câu. Khi thực sự cần liệt kê, sinh viên nên liệt kê theo phong cách khoa học với các ký tự La Mã. Ví dụ, nhiều sinh viên luôn cảm thấy hối hận vì (i) chưa cố gắng hết mình, (ii) chưa sắp xếp thời gian học/chơi một cách hợp lý, (iii) chưa tìm được người yêu để chia sẻ quãng đời sinh viên vất vả, và (iv) viết ĐATN một cách cẩu thả.

Trong một số trường hợp nhất thiết phải dùng các bullet để liệt kê, sinh viên cần thống nhất Style cho toàn bộ các bullet các cấp mà mình sử dụng đến trong báo cáo. Nếu dùng bullet cấp 1 là hình tròn đen, toàn bộ báo cáo cần thống nhất cách dùng như vậy; ví dụ như sau:

- Đây là mục 1 – Thực sự không còn cách nào khác tôi mới dùng đến việc bullet trong báo cáo.
- Đây là mục 2 – Nghĩ lại thì tôi có thể không cần dùng bullet cũng được. Nên tôi sẽ xóa bullet và tổ chức lại hai mục này trong báo cáo của mình cho khoa học hơn. Tôi muốn thầy cô và người đọc cảm nhận được tâm huyết của tôi trong từng trang báo cáo ĐATN.

## A.1 Ngành học

Sinh viên lưu ý viết đúng ngành/chuyên ngành trên bìa và trên gáy theo đúng quy định của Trường. Ngành học hay chuyên ngành học phụ thuộc vào ngành học mà sinh viên đăng ký. Sinh viên có thể đăng nhập trên trang quản lý học tập của mình để xem lại chính xác ngành học của mình.

Một số ví dụ sinh viên có thể tham khảo dưới đây, trong trường hợp có chuyên ngành thì sinh viên không cần ghi chuyên ngành:

| Đối tượng | Ngành ghi trên bìa |
|---|---|
| Kỹ sư chính quy, từ K61 trở về trước | Ngành Kỹ thuật phần mềm |
| Kỹ sư chính quy, từ K62 trở về sau | Ngành Khoa học máy tính |
| Cử nhân | Ngành Công nghệ thông tin |
| Chương trình EliteTech: Việt Nhật/KSTN | Ngành Công nghệ thông tin |
| Chương trình ICT Global | Ngành Information Technology |
| Chương trình DS&AI | Ngành Khoa học dữ liệu |

## A.2 Đánh dấu (bullet) và đánh số (numering)

Mẫu LaTeX cung cấp hai môi trường liệt kê `itemize` (không thứ tự) và `enumerate` (có thứ tự), khai báo bằng `\begin{itemize} \item ... \end{itemize}` và `\begin{enumerate} \item ... \end{enumerate}`; tham khảo thêm tại `https://www.overleaf.com/learn/latex/Lists`. Trong bản Markdown này, hai kiểu liệt kê tương ứng được viết như sau.

Đánh dấu (bullet) là kiểu liệt kê không có thứ tự, mỗi mục bắt đầu bằng dấu `-` và một khoảng trắng:

```markdown
- Nội dung thứ nhất được viết ở đây.
- Nội dung thứ hai được viết ở đây.
```

Đánh số (numering) là kiểu liệt kê có thứ tự, mỗi mục bắt đầu bằng số và dấu chấm:

```markdown
1. Nội dung thứ nhất được viết ở đây.
2. Nội dung thứ hai được viết ở đây.
```

Chú ý các nội dung trình bày trong cả hai kiểu liệt kê theo sau ký hiệu đầu dòng. Theo quy định chung ở trên, chỉ dùng liệt kê khi thực sự cần thiết.

| Col1 | Col2 | Col2 | Col3 |
|---:|---:|---:|---:|
| 1 | 6 | 87837 | 787 |
| 2 | 7 | 78 | 5415 |
| 3 | 545 | 778 | 7507 |
| 4 | 545 | 18744 | 7560 |
| 5 | 88 | 788 | 6344 |

*Bảng A.1: Table to test captions and labels.*

![Hình A.1: Internet vạn vật](images/phu-luc-a/hA-01-vi-du-chen-hinh-mau.png)

*Hình A.1: Internet vạn vật (hình ví dụ của file mẫu)*

## A.3 Cách thêm bảng

Bảng A.1 là ví dụ về cách tạo bảng. Tất cả các bảng biểu phải được đề cập đến trong phần nội dung và phải được phân tích và bình luận. Trong mẫu LaTeX, sinh viên có thể dùng công cụ hỗ trợ tạo bảng như `https://www.tablesgenerator.com/` và tham khảo `https://www.overleaf.com/learn/latex/Tables`. Trong bản Markdown, bảng được viết bằng các dấu `|`, hàng thứ hai gồm các dấu `-` phân cách tiêu đề; dấu `:` đặt bên phải để căn phải cột số. Chú thích bảng đặt ngay dưới bảng theo dạng `*Bảng X.Y: Tên bảng*`, đánh số theo chương và cập nhật vào Danh mục bảng biểu.

## A.4 Chèn hình ảnh

Hình A.1 là ví dụ về cách chèn ảnh. Lưu ý chú thích của hình vẽ được đặt ngay dưới hình vẽ. Trong mẫu LaTeX, tham khảo `https://www.overleaf.com/learn/latex/Inserting_Images`. Trong bản Markdown, hình được chèn bằng cú pháp `![Hình X.Y: Tên hình](đường/dẫn/ảnh.png)` và dòng chú thích `*Hình X.Y: Tên hình*` ngay bên dưới. Với biểu đồ UML, sinh viên sửa tệp `.puml` trong `diagrams/src/`, chạy `scripts/render-diagrams.sh` để sinh lại ảnh trong `diagrams/out/`, không sửa trực tiếp ảnh.

Chú ý, tất cả các hình vẽ phải được đề cập đến trong phần nội dung và phải được phân tích và bình luận.

## A.5 Tài liệu tham khảo

### Cách liệt kê

Áp dụng cách liệt kê theo quy định của IEEE. Trong mẫu LaTeX, sinh viên dùng lệnh `\cite{}` với khóa của tài liệu trong tệp BibTeX. Trong bản Markdown, trích dẫn được viết bằng số thứ tự trong ngoặc vuông, ví dụ `[7]`, trùng với số thứ tự trong danh sách Tài liệu tham khảo; tài liệu được đánh số theo thứ tự xuất hiện lần đầu trong văn bản. Chỉ những tài liệu được trích dẫn thì mới xuất hiện trong phần Tài liệu tham khảo. Tài liệu tham khảo cần có nguồn gốc rõ ràng và phải từ nguồn đáng tin cậy. Hạn chế trích dẫn tài liệu tham khảo từ các website, từ wikipedia.

### Các loại tài liệu tham khảo

Các nguồn tài liệu tham khảo chính là sách, bài báo trong các tạp chí, bài báo trong các hội nghị khoa học và các tài liệu tham khảo khác trên internet.

## A.6 Cách viết phương trình và công thức toán học

Trong mẫu LaTeX, các gói `amsmath`, `amssymb`, `amsfonts` hỗ trợ viết phương trình/công thức toán học đã được bổ sung sẵn ở phần đầu của file `main.tex`. Trong bản Markdown, công thức được viết bằng cú pháp LaTeX đặt giữa hai cặp `$$`; lệnh `\tag{}` gán nhãn đánh số. Một ví dụ về tạo phương trình (A.1) như sau

$$F(x) = \int_{b}^{a} \frac{1}{3}x^3 \tag{A.1}$$

Phương trình A.1 là ví dụ về phương trình tích phân. Một phương trình khác không được đánh số thứ tự (gán nhãn)

$$x[t_n] = \frac{1}{\sqrt{N}} \sum_{k=0}^{N-1} X[f_k] e^{j 2\pi n k / N}$$

Phương trình này thể hiện phép biến đổi Fourier rời rạc ngược (IDFT).

## A.7 Qui cách đóng quyển

Phần bìa trước chế bản theo qui định; bìa trước và bìa sau là giấy liền khổ. Sử dụng keo nhiệt để dán gáy khi đóng quyển thay vì sử dụng băng dính và dập ghim như mô tả ở Hình A.2. Phần gáy ĐATN cần ghi các thông tin tóm tắt sau: Kỳ làm ĐATN - Ngành đào tạo - Họ và tên sinh viên - Mã số sinh viên. Ví dụ:

<!-- TODO: thay bằng thông tin thật, ví dụ: [Kỳ] - [NGÀNH] - NGUYỄN PHƯƠNG LINH - 20224871 -->
<div align="center">

2022.1 - KỸ THUẬT MÁY TÍNH - NGUYỄN VĂN A - 20221234

</div>

Qui cách ghi chữ phần gáy như Hình A.3.

![Hình A.2: Qui cách đóng quyển đồ án](images/phu-luc-a/hA-02-qui-cach-dong-quyen.png)

*Hình A.2: Qui cách đóng quyển đồ án*

![Hình A.3: Qui cách đóng quyển đồ án](images/phu-luc-a/hA-03-qui-cach-gay-quyen.png)

*Hình A.3: Qui cách đóng quyển đồ án*

---

[Trang trước: Phụ lục](80-phu-luc.md) | [Trang sau: Phụ lục B](82-phu-luc-b-dac-ta-use-case.md)
