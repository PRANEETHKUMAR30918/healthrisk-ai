"""Legacy startup seeding is intentionally disabled.

Clinician and administrator accounts must be provisioned by an operator through
a trusted, authenticated process. Never create a shared default account.
"""


async def seed_doctor_account(db) -> None:
    """Compatibility no-op; default clinician seeding is disabled."""
    return None
