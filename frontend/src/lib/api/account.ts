import type {
  AuthSession,
  ChangePasswordResult,
  DeleteAccountPreview,
  LoginHistoryEntry,
  TokenPair,
} from "@/types/api";
import { fetchApi } from "./client";

/**
 * Tell the backend to end the session of the current device.
 *
 * Best effort: a failure must not stop the local sign-out.
 */
export async function logoutRequest(): Promise<void> {
  try {
    await fetchApi("/auth/logout", { method: "POST" });
  } catch {
    // The token may already be revoked or expired; the browser forgets it either way.
  }
}

/** @returns The devices signed in to the account, the current one flagged. */
export function listSessions(): Promise<AuthSession[]> {
  return fetchApi<AuthSession[]>("/auth/sessions");
}

/**
 * Sign one device out.
 *
 * @param sessionId - Session identifier.
 */
export async function revokeSession(sessionId: string): Promise<void> {
  await fetchApi(`/auth/sessions/${sessionId}`, { method: "DELETE" });
}

/** @returns How many other devices were signed out. */
export function revokeOtherSessions(): Promise<{ revoked: number }> {
  return fetchApi<{ revoked: number }>("/auth/sessions", { method: "DELETE" });
}

/** @returns The latest sign-in attempts of the account. */
export function listLoginHistory(): Promise<LoginHistoryEntry[]> {
  return fetchApi<LoginHistoryEntry[]>("/auth/login-history");
}

/**
 * Ask for a password reset code by email.
 *
 * @param email - Account email; the answer is the same whether or not it exists.
 */
export async function requestPasswordReset(email: string): Promise<void> {
  await fetchApi("/auth/password/forgot", { method: "POST", body: JSON.stringify({ email }) });
}

/**
 * Set a new password with the emailed code.
 *
 * @param email - Account email.
 * @param code - Six-digit code.
 * @param newPassword - The new password.
 */
export async function resetPassword(email: string, code: string, newPassword: string): Promise<void> {
  await fetchApi("/auth/password/reset", {
    method: "POST",
    body: JSON.stringify({ email, code, new_password: newPassword }),
  });
}

/**
 * Create the first password of an account that signed up with Google.
 *
 * @param newPassword - The password to set.
 * @returns A fresh token pair for this device.
 */
export function setPassword(newPassword: string): Promise<ChangePasswordResult> {
  return fetchApi<ChangePasswordResult>("/users/me/set-password", {
    method: "POST",
    body: JSON.stringify({ new_password: newPassword }),
  });
}

/** @returns What closing the account would affect. */
export function getDeletePreview(): Promise<DeleteAccountPreview> {
  return fetchApi<DeleteAccountPreview>("/users/me/delete-preview");
}

/**
 * Close the account.
 *
 * @param confirmation - The password, or the email for an account without a password.
 */
export async function deleteAccount(confirmation: { password?: string; confirm_email?: string }): Promise<void> {
  await fetchApi("/users/me", { method: "DELETE", body: JSON.stringify(confirmation) });
}

/** @returns Which third-party sign-in methods the deployment offers. */
export function getAuthProviders(): Promise<{ google: boolean }> {
  return fetchApi<{ google: boolean }>("/auth/providers");
}

/** @returns The Google consent URL to send the browser to. */
export async function getGoogleAuthorizeUrl(): Promise<string> {
  return (await fetchApi<{ url: string }>("/auth/google")).url;
}

/**
 * Trade the one-time code from the Google redirect for tokens.
 *
 * @param code - Code from the URL fragment.
 * @returns The token pair of the new session.
 */
export function exchangeGoogleCode(code: string): Promise<TokenPair> {
  return fetchApi<TokenPair>("/auth/google/exchange", { method: "POST", body: JSON.stringify({ code }) });
}
