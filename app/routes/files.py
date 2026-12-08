
import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.services.file_processor import read_geospatial_file
from app.services.measurement import calculate_measurements
from app.storage import FEATURE_RECORDS, FILE_RECORDS

router = APIRouter()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 50 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024

ALLOWED_EXTENSIONS = {".kml", ".zip"}


def cleanup_failed_upload(file_path: Path, file_id: str):
    """
    Remove uploaded and extracted files after failed processing.
    Also remove any incomplete in-memory records.
    """

    file_path.unlink(missing_ok=True)

    extraction_dir = UPLOAD_DIR / file_id
    shutil.rmtree(extraction_dir, ignore_errors=True)

    FILE_RECORDS.pop(file_id, None)
    FEATURE_RECORDS.pop(file_id, None)


@router.post("/")
async def upload_file(file: UploadFile = File(...)):  # noqa: B008

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required.",
        )

    # Normalize the filename before checking its extension.
    original_filename = Path(
        file.filename.replace("\\", "/")
    ).name

    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only KML and ZIP files are supported.",
        )

    file_id = str(uuid.uuid4())

    stored_filename = f"{file_id}{extension}"
    file_path = UPLOAD_DIR / stored_filename

    try:
        file_size = 0

        # Save the upload in chunks to limit memory usage.
        with file_path.open("wb") as destination:
            while True:
                chunk = await file.read(CHUNK_SIZE)

                if not chunk:
                    break

                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File size exceeds 50 MB.",
                    )

                destination.write(chunk)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        # Process the uploaded geospatial file.
        result = read_geospatial_file(file_path, file_id)

        metadata = {
            "id": file_id,
            "filename": original_filename,
            "stored_filename": stored_filename,
            "file_size": file_size,
            "feature_count": result["feature_count"],
            "crs": result["crs"],
            "status": "COMPLETED",
        }

        # Store metadata and extracted features.
        FILE_RECORDS[file_id] = metadata
        FEATURE_RECORDS[file_id] = result["features"]

        return {
            **metadata,
            "message": "File uploaded and processed successfully.",
        }

    except HTTPException:
        cleanup_failed_upload(file_path, file_id)
        raise

    except Exception:  # noqa: BLE001
        cleanup_failed_upload(file_path, file_id)

        raise HTTPException(
            status_code=400,
            detail=(
                "File processing failed. "
                "Please verify that the uploaded geospatial file is valid."
            ),
        ) from None

    finally:
        await file.close()


@router.get("/{file_id}/")
def get_file_info(file_id: str):

    if file_id not in FILE_RECORDS:
        raise HTTPException(
            status_code=404,
            detail="File not found.",
        )

    return FILE_RECORDS[file_id]


@router.get("/{file_id}/measurements/")
def get_file_measurements(file_id: str):

    # Check whether the file exists.
    if file_id not in FILE_RECORDS:
        raise HTTPException(
            status_code=404,
            detail="File not found.",
        )

    if file_id not in FEATURE_RECORDS:
        raise HTTPException(
            status_code=404,
            detail="Extracted feature data not found.",
        )

    metadata = FILE_RECORDS[file_id]
    features = FEATURE_RECORDS[file_id]

    try:
        result = calculate_measurements(
            features,
            metadata["crs"],
        )

        return {
            "file_id": file_id,
            "filename": metadata["filename"],
            "feature_count": metadata["feature_count"],
            "source_crs": metadata["crs"],
            "measurement_crs": result["measurement_crs"],
            "measurements": result["measurements"],
        }

    except Exception:  # noqa: BLE001
        raise HTTPException(
            status_code=422,
            detail="Measurement calculation failed.",
        ) from None
