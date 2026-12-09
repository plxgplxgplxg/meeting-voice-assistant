from app.services.otp.purposes import OtpPurpose

_SUBJECTS: dict[OtpPurpose, str] = {
    OtpPurpose.EMAIL_VERIFICATION: "Mã xác minh email",
    OtpPurpose.PASSWORD_RESET: "Mã đặt lại mật khẩu",
    OtpPurpose.PASSWORD_CHANGE: "Mã xác nhận đổi mật khẩu",
    OtpPurpose.EMAIL_CHANGE: "Mã xác nhận đổi email",
    OtpPurpose.ACCOUNT_DELETION: "Mã xác nhận xóa tài khoản",
}
_ACTIONS: dict[OtpPurpose, str] = {
    OtpPurpose.EMAIL_VERIFICATION: "xác minh địa chỉ email",
    OtpPurpose.PASSWORD_RESET: "đặt lại mật khẩu",
    OtpPurpose.PASSWORD_CHANGE: "đổi mật khẩu",
    OtpPurpose.EMAIL_CHANGE: "đổi địa chỉ email",
    OtpPurpose.ACCOUNT_DELETION: "xóa tài khoản",
}


def compose_otp_mail(purpose: OtpPurpose, code: str, ttl_seconds: int) -> tuple[str, str]:
    """Build the subject and plain-text body of a one-time code email.

    Args:
        purpose: What the code authorizes.
        code: The numeric code.
        ttl_seconds: Lifetime of the code.

    Returns:
        Tuple of subject and body, in Vietnamese.
    """
    body = (
        f"Mã xác nhận để {_ACTIONS[purpose]} của bạn là {code}. "
        f"Mã có hiệu lực {ttl_seconds // 60} phút và chỉ dùng được một lần. "
        "Nếu bạn không yêu cầu, hãy bỏ qua email này và không chia sẻ mã cho bất kỳ ai."
    )
    return _SUBJECTS[purpose], body
