"""Tests that public registration cannot select an account role."""
from pydantic import ValidationError
import pytest

from app.schemas.auth import UserRegister


def test_registration_payload_does_not_expose_role_assignment():
    payload = UserRegister.model_validate({
        "email": "patient@example.com",
        "password": "SecurePassphrase123",
        "full_name": "Test Patient",
        "role": "admin",
    })
    assert "role" not in payload.model_dump()
    assert not hasattr(payload, "role")


def test_registration_requires_long_password():
    with pytest.raises(ValidationError):
        UserRegister(
            email="patient@example.com",
            password="short",
            full_name="Test Patient",
        )
