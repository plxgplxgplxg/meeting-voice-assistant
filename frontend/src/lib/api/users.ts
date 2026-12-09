import type { ChangePasswordResult, ProfileUpdate, User } from "@/types/api";
import { fetchApi } from "./client";

/**
 * Update the profile of the signed-in user.
 *
 * Only the fields present change; ``phone_number`` and ``bio`` accept null to clear them.
 *
 * @param changes - Fields to change.
 * @returns The updated user.
 */
export function updateProfile(changes: ProfileUpdate): Promise<User> {
  return fetchApi<User>("/users/me", {
    method: "PATCH",
    body: JSON.stringify(changes),
  });
}

/**
 * Change the password and receive a fresh token pair.
 *
 * @param oldPassword - Current password.
 * @param newPassword - New password.
 * @param code - Six-digit code emailed for ``password_change``.
 * @returns New tokens; every other device is signed out.
 */
export function changePassword(
  oldPassword: string,
  newPassword: string,
  code: string
): Promise<ChangePasswordResult> {
  return fetchApi<ChangePasswordResult>("/users/me/change-password", {
    method: "POST",
    body: JSON.stringify({ old_password: oldPassword, new_password: newPassword, code }),
  });
}
