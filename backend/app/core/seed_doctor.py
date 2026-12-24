"""Disable legacy shared demonstration accounts during application startup."""
import logging

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User

logger = logging.getLogger(__name__)

LEGACY_SHARED_ACCOUNTS = (
    "doctor@healthrisk.ai",
    "demo@healthrisk.ai",
)


async def disable_legacy_default_accounts(db: AsyncSession) -> None:
    """Deactivate accounts created by historical hard-coded demo credentials."""
    result = await db.execute(
        update(User)
        .where(User.email.in_(LEGACY_SHARED_ACCOUNTS), User.is_active.is_(True))
        .values(is_active=False)
    )
    await db.commit()
    if result.rowcount:
        logger.warning(
            "Disabled %s legacy shared demonstration account(s).",
            result.rowcount,
        )
