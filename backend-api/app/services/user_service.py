from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import ConflictError, ValidationFailedError
from app.core.security import hash_password, verify_password
from app.models.auth_session import OAuthAccountModel
from app.models.project import ProjectMemberModel, ProjectModel
from app.models.user import UserModel
from app.schemas.account import DeleteAccountPreview, DeleteAccountRequest
from app.schemas.user import ChangePasswordRequest, UserUpdateRequest
from app.services.session_service import SessionService


class UserService:
    """Service handling user profile updates and account security."""

    def __init__(self, session: AsyncSession, sessions: SessionService) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            sessions: Ends sessions when credentials change or the account closes.
        """
        self.session = session
        self.sessions = sessions

    async def update_profile(self, user: UserModel, payload: UserUpdateRequest) -> UserModel:
        """Update user profile information.

        Only the fields present in the request change; ``phone_number``, ``bio`` and ``avatar_url`` may be
        set to null to clear them.

        Args:
            user: Current authenticated user.
            payload: New profile fields.

        Returns:
            Updated UserModel instance.
        """
        changes = payload.model_dump(exclude_unset=True)
        if changes.get("full_name") is not None:
            user.full_name = changes["full_name"]
        for field in ("avatar_url", "phone_number", "bio"):
            if field in changes:
                setattr(user, field, changes[field])
        await self.session.flush()
        return user

    async def change_password(self, user: UserModel, payload: ChangePasswordRequest) -> None:
        """Change a user's password and sign every device out.

        Bumping ``token_version`` makes all existing access and refresh tokens
        fail validation, and every session is revoked so none stays listed.

        Args:
            user: Current authenticated user.
            payload: Old and new password.

        Raises:
            ValidationFailedError: If the old password does not match, or the account has no password yet.
        """
        if not user.password_hash:
            raise ValidationFailedError(
                "This account has no password yet; set one first.", code="PASSWORD_NOT_SET", status_code=400
            )
        if not verify_password(payload.old_password, user.password_hash):
            raise ValidationFailedError(
                "Current password verification failed.",
                code="INVALID_CURRENT_PASSWORD",
                status_code=400,
            )
        await self._replace_password(user, payload.new_password)

    async def set_password(self, user: UserModel, new_password: str) -> None:
        """Create the first password of an account that signed up through Google.

        Args:
            user: Current authenticated user.
            new_password: The password to set.

        Raises:
            ConflictError: If the account already has a password.
        """
        if user.password_hash:
            raise ConflictError("This account already has a password.", code="PASSWORD_ALREADY_SET")
        await self._replace_password(user, new_password)

    async def reset_password(self, user: UserModel, new_password: str) -> None:
        """Replace the password after a verified email reset and sign every device out."""
        await self._replace_password(user, new_password)

    async def preview_delete(self, user: UserModel) -> DeleteAccountPreview:
        """Explain what closing the account would affect.

        Args:
            user: Current authenticated user.

        Returns:
            Owned project counts and whether deletion is allowed (not while a shared project is owned).
        """
        owned = await self.session.scalar(
            select(func.count()).select_from(ProjectModel).where(ProjectModel.owner_id == user.id)
        )
        shared = await self.session.scalar(
            select(func.count(func.distinct(ProjectModel.id)))
            .join(ProjectMemberModel, ProjectMemberModel.project_id == ProjectModel.id)
            .where(ProjectModel.owner_id == user.id, ProjectMemberModel.user_id != user.id)
        )
        return DeleteAccountPreview(
            owned_projects=owned or 0,
            owned_projects_with_members=shared or 0,
            has_password=bool(user.password_hash),
            can_delete=not shared,
        )

    async def check_delete_confirmation(self, user: UserModel, payload: DeleteAccountRequest) -> None:
        """Verify the password (or email) confirmation and that deletion is allowed now.

        Raises:
            ValidationFailedError: If the confirmation does not match.
            ConflictError: If the user still owns a project shared with other people.
        """
        if user.password_hash:
            if not payload.password or not verify_password(payload.password, user.password_hash):
                raise ValidationFailedError(
                    "Password confirmation failed.", code="INVALID_CURRENT_PASSWORD", status_code=400
                )
        elif (payload.confirm_email or "").lower() != user.email.lower():
            raise ValidationFailedError(
                "Email confirmation failed.", code="EMAIL_CONFIRMATION_MISMATCH", status_code=400
            )
        if not (await self.preview_delete(user)).can_delete:
            raise ConflictError(
                "Transfer or delete the projects you share with others first.", code="OWNS_SHARED_PROJECTS"
            )

    async def delete_account(self, user: UserModel, payload: DeleteAccountRequest) -> None:
        """Close the account: deactivate it, free its email and sign every device out.

        Args:
            user: Current authenticated user.
            payload: The password, or the email for an account without one.

        Raises:
            ValidationFailedError: If the confirmation does not match.
            ConflictError: If the user still owns a project shared with other people.
        """
        await self.check_delete_confirmation(user, payload)
        await self.sessions.revoke_others(user.id, None)
        await self.session.execute(
            delete(OAuthAccountModel).where(OAuthAccountModel.user_id == user.id)
        )
        user.is_active = False
        user.deleted_at = utc_now()
        user.token_version += 1
        user.email = f"deleted+{user.id.hex}@deleted.invalid"
        user.full_name = "Deleted user"
        user.avatar_url = user.phone_number = user.bio = None
        user.password_hash = None
        await self.session.flush()

    async def _replace_password(self, user: UserModel, new_password: str) -> None:
        user.password_hash = hash_password(new_password)
        user.token_version += 1
        await self.sessions.revoke_others(user.id, None)
        await self.session.flush()
