"""Laboratory report lifecycle and bounded file storage service."""
import os
import uuid

from fastapi import UploadFile, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.report_repository import ReportRepository
from app.repositories.patient_repository import PatientRepository
from app.extraction.file_validator import validate_upload_file
from app.utils.file_utils import generate_safe_filename, ensure_directory
from app.core.config import settings


class ReportService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.report_repo = ReportRepository(db)
        self.patient_repo = PatientRepository(db)

    async def handle_upload(
        self,
        patient_id: uuid.UUID,
        file: UploadFile,
        report_date=None,
        lab_name=None
    ):
        patient = await self.patient_repo.get_by_id(patient_id)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient record not found.")

        original_filename = file.filename or ""
        ensure_directory(settings.UPLOAD_DIR)
        safe_name = generate_safe_filename(original_filename)
        dest_path = os.path.join(settings.UPLOAD_DIR, safe_name)
        temp_path = f"{dest_path}.part"
        max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
        total_bytes = 0
        file_header = b""

        try:
            # Stream in bounded chunks; never buffer the complete upload in memory.
            with open(temp_path, "wb") as output:
                while True:
                    chunk = await file.read(1024 * 1024)
                    if not chunk:
                        break
                    if not file_header:
                        file_header = chunk[:16]
                    total_bytes += len(chunk)
                    if total_bytes > max_bytes:
                        raise HTTPException(
                            status_code=413,
                            detail=f"File exceeds the {settings.MAX_FILE_SIZE_MB} MB upload limit."
                        )
                    output.write(chunk)

            validation = validate_upload_file(
                original_filename,
                total_bytes,
                file_header=file_header,
            )
            if not validation.is_valid:
                raise HTTPException(status_code=400, detail=validation.error)

            os.replace(temp_path, dest_path)
            try:
                report = await self.report_repo.create(
                    patient_id=patient_id,
                    filename=safe_name,
                    original_filename=original_filename,
                    file_path=dest_path,
                    file_type=validation.file_type,
                    file_size_bytes=total_bytes,
                    report_date=report_date,
                    lab_name=lab_name
                )
            except Exception:
                if os.path.exists(dest_path):
                    os.remove(dest_path)
                raise
            return report
        except Exception:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise
        finally:
            await file.close()
