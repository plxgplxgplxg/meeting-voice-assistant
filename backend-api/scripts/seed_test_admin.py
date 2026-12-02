"""Idempotently create the configured local test administrator."""

import asyncio

from sqlalchemy import select

from app.core.config import settings
from app.core.database import async_session_factory
from app.core.security import hash_password
from app.models.user import UserModel
from app.services.billing.plan_service import PlanService
from app.services.billing.subscription_service import SubscriptionService


async def seed_admin() -> None:
    """Create the configured test administrator and its Free subscription.

    Raises:
        RuntimeError: If the required bootstrap account environment variables are absent.
    """
    if not settings.bootstrap_admin_email or not settings.bootstrap_admin_password:
        raise RuntimeError("BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD are required.")
    async with async_session_factory() as session:
        await PlanService(session).seed_default_plans()
        user = await session.scalar(
            select(UserModel).where(UserModel.email == settings.bootstrap_admin_email.lower())
        )
        if user is None:
            user = UserModel(
                email=settings.bootstrap_admin_email.lower(),
                full_name="Test Administrator",
                password_hash=hash_password(settings.bootstrap_admin_password),
                role="admin",
                is_active=True,
            )
            session.add(user)
            await session.flush()
            await SubscriptionService(session).create_free_subscription(user.id)
            print(f"Created test administrator: {user.email}")
        else:
            await SubscriptionService(session).get_current(user.id)
            print(f"Test administrator already exists: {user.email}")
        await session.commit()


if __name__ == "__main__":
    asyncio.run(seed_admin())
