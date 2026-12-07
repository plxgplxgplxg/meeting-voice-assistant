export interface LandingNavLink {
  href: string;
  label: string;
}

export interface LandingStep {
  title: string;
  description: string;
}

export interface LandingFaq {
  question: string;
  answer: string;
}

export const LANDING_NAV_LINKS: readonly LandingNavLink[] = [
  { href: "/#features", label: "Tính năng" },
  { href: "/#how", label: "Quy trình" },
  { href: "/pricing", label: "Bảng giá" },
  { href: "/#faq", label: "Hỏi đáp" },
];

export const LANDING_STEPS: readonly LandingStep[] = [
  {
    title: "Tải lên hoặc ghi âm",
    description: "Kéo file âm thanh, video vào hoặc ghi âm trực tiếp ngay trên trình duyệt.",
  },
  {
    title: "Nhận bản phiên âm",
    description: "Hệ thống phiên âm tiếng Việt, tách người nói và tóm tắt kèm việc cần làm.",
  },
  {
    title: "Chỉnh sửa và chia sẻ",
    description: "Nhờ trợ lý sửa transcript, xuất tài liệu Word hoặc gửi liên kết cho cả nhóm.",
  },
];

export const LANDING_FAQS: readonly LandingFaq[] = [
  {
    question: "Hệ thống nhận diện tiếng Việt chính xác đến mức nào?",
    answer:
      "Bản phiên âm được tối ưu cho tiếng Việt, kể cả khi pha trộn thuật ngữ tiếng Anh. Mọi đoạn đều có thể nghe lại và sửa trực tiếp, hoặc nhờ trợ lý sửa hàng loạt rồi duyệt thay đổi.",
  },
  {
    question: "Trợ lý AI có tự ý thay đổi transcript không?",
    answer:
      "Không. Trợ lý chỉ đề xuất thay đổi, bạn xem trước từng đoạn bị ảnh hưởng và bấm duyệt mới áp dụng. Mọi thay đổi đều có lịch sử để hoàn tác.",
  },
  {
    question: "Tôi dùng được những định dạng âm thanh nào?",
    answer:
      "Hỗ trợ mp3, wav, m4a, aac, flac, ogg, webm và mp4. Bạn cũng có thể ghi âm trực tiếp và xem phiên âm hiện dần theo thời gian thực.",
  },
  {
    question: "Dữ liệu cuộc họp có an toàn không?",
    answer:
      "Bản ghi chỉ hiển thị với tài khoản của bạn. Khi chia sẻ, bạn chọn quyền xem hoặc chỉnh sửa và có thể thu hồi liên kết bất cứ lúc nào.",
  },
  {
    question: "Gói miễn phí và các gói trả phí khác nhau thế nào?",
    answer:
      "Gói miễn phí giới hạn thời lượng, số bản ghi và định dạng xuất. Gói trả phí mở thêm xuất Word, phụ đề SRT/VTT, trợ lý sửa transcript và tách người nói. Thanh toán qua VietQR.",
  },
];
