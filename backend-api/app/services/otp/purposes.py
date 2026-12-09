from enum import StrEnum


class OtpPurpose(StrEnum):
    """What a one-time code authorizes; a code is only valid for the purpose it was issued for."""

    EMAIL_VERIFICATION = "email_verification"
    PASSWORD_RESET = "password_reset"
    PASSWORD_CHANGE = "password_change"
    EMAIL_CHANGE = "email_change"
    ACCOUNT_DELETION = "account_deletion"


SELF_SERVICE_PURPOSES = (OtpPurpose.PASSWORD_CHANGE, OtpPurpose.ACCOUNT_DELETION)
