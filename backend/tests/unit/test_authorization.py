"""Tests for object-level patient authorization."""
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.core import authorization


class FakePatientRepository:
    def __init__(self, db):
        self.patient = db.patient

    async def get_by_id(self, patient_id):
        return self.patient if self.patient and self.patient.id == patient_id else None


@pytest.mark.asyncio
async def test_patient_can_access_own_patient_record(monkeypatch):
    patient = SimpleNamespace(id="patient-1", user_id="user-1")
    monkeypatch.setattr(authorization, "PatientRepository", FakePatientRepository)
    result = await authorization.ensure_patient_access(
        SimpleNamespace(patient=patient),
        SimpleNamespace(id="user-1", role="patient"),
        "patient-1",
    )
    assert result is patient


@pytest.mark.asyncio
async def test_patient_cannot_access_another_users_record(monkeypatch):
    patient = SimpleNamespace(id="patient-2", user_id="user-2")
    monkeypatch.setattr(authorization, "PatientRepository", FakePatientRepository)
    with pytest.raises(HTTPException) as exc:
        await authorization.ensure_patient_access(
            SimpleNamespace(patient=patient),
            SimpleNamespace(id="user-1", role="patient"),
            "patient-2",
        )
    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_unknown_role_is_denied(monkeypatch):
    patient = SimpleNamespace(id="patient-1", user_id="user-1")
    monkeypatch.setattr(authorization, "PatientRepository", FakePatientRepository)
    with pytest.raises(HTTPException) as exc:
        await authorization.ensure_patient_access(
            SimpleNamespace(patient=patient),
            SimpleNamespace(id="user-1", role="unknown"),
            "patient-1",
        )
    assert exc.value.status_code == 403
