/**
 * Vietnamese messages for the stable error codes returned by the backend envelope.
 *
 * The backend writes its messages in English for logs and API clients; the UI shows
 * these instead so the interface stays in one language. Codes that carry field-level
 * detail (for example ``VALIDATION_FAILED``) are intentionally absent so the backend
 * text is shown.
 */
const MESSAGES_BY_CODE: Record<string, string> = {
  AUTHENTICATION_REQUIRED: "Vui lòng đăng nhập để tiếp tục.",
  INVALID_TOKEN: "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.",
  REFRESH_TOKEN_REUSED: "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.",
  INVALID_CREDENTIALS: "Email hoặc mật khẩu không đúng.",
  RATE_LIMITED: "Quá nhiều lần thử. Vui lòng đợi rồi thử lại.",
  ACCOUNT_DISABLED: "Tài khoản đã bị vô hiệu hóa.",
  EMAIL_ALREADY_REGISTERED: "Email này đã được đăng ký.",
  INVALID_CURRENT_PASSWORD: "Mật khẩu hiện tại không đúng.",
  PASSWORD_NOT_SET: "Tài khoản này chưa có mật khẩu. Hãy tạo mật khẩu trước.",
  PASSWORD_ALREADY_SET: "Tài khoản này đã có mật khẩu.",
  SESSION_REVOKED: "Thiết bị này đã bị đăng xuất. Vui lòng đăng nhập lại.",
  SESSION_NOT_FOUND: "Không tìm thấy phiên đăng nhập.",
  RESET_CODE_INVALID: "Mã xác nhận không đúng hoặc đã hết hạn.",
  OTP_INVALID: "Mã xác nhận không đúng hoặc đã hết hạn.",
  OTP_TOO_MANY_ATTEMPTS: "Bạn đã nhập sai quá nhiều lần. Hãy yêu cầu mã mới.",
  OTP_RESEND_COOLDOWN: "Vui lòng đợi một chút trước khi yêu cầu mã mới.",
  OTP_CONFIRMATION_INVALID: "Phiên xác nhận đã hết hạn. Hãy yêu cầu mã mới.",
  EMAIL_NOT_VERIFIED: "Hãy xác thực email của bạn để dùng tính năng này.",
  EMAIL_ALREADY_VERIFIED: "Email này đã được xác thực.",
  EMAIL_UNCHANGED: "Đây đã là email hiện tại của bạn.",
  TEMPLATE_NOT_FOUND: "Không tìm thấy mẫu tài liệu.",
  CONVERSATION_NOT_FOUND: "Không tìm thấy cuộc trò chuyện.",
  EMAIL_CONFIRMATION_MISMATCH: "Email xác nhận không khớp.",
  OWNS_SHARED_PROJECTS: "Hãy chuyển quyền hoặc xóa các dự án đang chia sẻ trước khi xóa tài khoản.",
  GOOGLE_NOT_CONFIGURED: "Đăng nhập bằng Google đang gặp lỗi. Vui lòng dùng email và mật khẩu.",
  GOOGLE_AUTH_FAILED: "Đăng nhập Google không thành công. Vui lòng thử lại.",
  GOOGLE_STATE_INVALID: "Phiên đăng nhập Google đã hết hạn. Vui lòng thử lại.",
  GOOGLE_CODE_INVALID: "Mã đăng nhập Google không hợp lệ hoặc đã hết hạn.",
  GOOGLE_EMAIL_NOT_VERIFIED: "Email của tài khoản Google chưa được xác minh.",
  INVITATION_INVALID: "Lời mời không hợp lệ hoặc đã hết hạn.",
  INVITATION_EMAIL_MISMATCH: "Lời mời này được gửi tới một email khác. Hãy đăng nhập đúng tài khoản.",
  INVITE_LINK_INVALID: "Liên kết mời không hợp lệ hoặc đã bị tắt.",
  PERMISSION_DENIED: "Bạn không có quyền thực hiện thao tác này.",
  RECORDING_CONSENT_REQUIRED: "Người ghi cần đồng ý ghi âm trước khi nhận lượt.",
  MEETING_FORBIDDEN: "Bạn không có quyền thực hiện thao tác này với bản ghi.",
  MEETING_NOT_FOUND: "Không tìm thấy bản ghi.",
  SHARE_LINK_NOT_FOUND: "Liên kết chia sẻ không tồn tại hoặc đã bị thu hồi.",
  QUOTA_EXCEEDED:
    "Bạn đã dùng hết thời lượng ghi âm của tháng này. Hãy nâng cấp gói để tiếp tục.",
  RAG_QUESTION_LIMIT:
    "Bạn đã dùng hết số câu hỏi cho trợ lý của tháng này. Hãy nâng cấp gói để hỏi thêm.",
  PLAN_FEATURE_REQUIRED:
    "Tính năng này không có trong gói hiện tại. Hãy nâng cấp gói để sử dụng.",
  INVALID_PLAN: "Gói dịch vụ không hợp lệ.",
  ORDER_NOT_FOUND: "Không tìm thấy đơn thanh toán.",
  UNSUPPORTED_AUDIO_TYPE: "Định dạng âm thanh không được hỗ trợ.",
  INVALID_AUDIO_CONTENT: "Tệp tải lên không phải âm thanh hợp lệ.",
  UPLOAD_TOO_LARGE: "Tệp vượt quá dung lượng tối đa cho phép.",
  AUDIO_NOT_FOUND: "Không tìm thấy tệp âm thanh của bản ghi.",
  UNSUPPORTED_EXPORT_FORMAT: "Định dạng xuất không được hỗ trợ.",
  INVALID_MEETING_STATE: "Bản ghi đang ở trạng thái không cho phép thao tác này.",
  INDEX_NOT_READY: "Bản ghi chưa được lập chỉ mục. Vui lòng thử lại sau ít phút.",
  SEGMENT_NOT_FOUND: "Không tìm thấy đoạn phiên âm.",
  SPEAKER_NOT_FOUND: "Không tìm thấy người nói này.",
  ACTION_ITEM_NOT_FOUND: "Không tìm thấy việc cần làm.",
  ARTIFACT_NOT_FOUND: "Không tìm thấy tài liệu.",
  TRANSCRIPT_REVISION_CONFLICT:
    "Bản ghi vừa được thay đổi ở nơi khác. Hãy tải lại rồi thử lại.",
  TRANSCRIPT_REVERT_CONFLICT:
    "Không thể hoàn tác vì đoạn này đã được chỉnh sửa sau đó.",
  PROPOSAL_STALE:
    "Bản ghi đã thay đổi sau khi trợ lý đề xuất. Hãy yêu cầu trợ lý làm lại.",
  PROPOSAL_EXPIRED: "Đề xuất đã hết hạn. Hãy yêu cầu trợ lý tạo lại.",
  ASSISTANT_PROJECT_UNAVAILABLE: "Bạn không còn quyền truy cập dự án này.",
  TURN_IN_PROGRESS: "Trợ lý vẫn đang xử lý. Hãy thử lại để kiểm tra kết quả.",
  TURN_MISMATCH: "Lượt này không khớp hội thoại hiện tại.",
  ALREADY_DECIDED: "Đề xuất này đã được xử lý.",
  ALREADY_REVERTED: "Thay đổi này đã được hoàn tác.",
  AI_UNAVAILABLE: "Dịch vụ AI tạm thời không khả dụng. Vui lòng thử lại sau.",
};

/**
 * Pick the message to show for a failed request.
 *
 * @param code - Stable error code from the backend envelope, if any.
 * @param backendMessage - Message the backend sent with the error.
 * @returns The Vietnamese message for a known code, otherwise the backend message.
 */
export function localizeApiError(code: string | undefined, backendMessage: string): string {
  if (code === undefined) return backendMessage;
  return MESSAGES_BY_CODE[code] ?? backendMessage;
}
