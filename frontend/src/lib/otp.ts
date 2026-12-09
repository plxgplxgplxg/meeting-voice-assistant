/** Smallest code a user can type; the backend always sends six digits. */
export const OTP_LENGTH = 6;

/**
 * Keep only the digits of what a user typed or pasted into a code field.
 *
 * @param raw - Raw field value.
 * @returns At most six digits.
 */
export function sanitizeOtp(raw: string): string {
  return raw.replace(/\D/g, "").slice(0, OTP_LENGTH);
}

/**
 * Tell whether a typed code is complete enough to submit.
 *
 * @param code - Sanitized code.
 * @returns True for exactly six digits.
 */
export function isCompleteOtp(code: string): boolean {
  return new RegExp(`^\\d{${OTP_LENGTH}}$`).test(code);
}

/**
 * Label of the send button for the seconds left before a new code can be requested.
 *
 * @param secondsLeft - Remaining cooldown; zero or less when a code may be requested.
 * @param hasSent - Whether a code was already sent in this form.
 * @returns Button text.
 */
export function otpButtonLabel(secondsLeft: number, hasSent: boolean): string {
  if (secondsLeft > 0) return `Gửi lại sau ${secondsLeft}s`;
  return hasSent ? "Gửi lại mã" : "Gửi mã";
}
