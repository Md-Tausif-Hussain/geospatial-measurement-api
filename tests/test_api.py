
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.storage import FILE_RECORDS, FEATURE_RECORDS
from app.routes import files as files_module


client = TestClient(app)


@pytest.fixture(autouse=True)
def isolate_test_data(tmp_path, monkeypatch):
    """Keep API tests isolated from real uploaded files."""

    FILE_RECORDS.clear()
    FEATURE_RECORDS.clear()

    monkeypatch.setattr(files_module, "UPLOAD_DIR", tmp_path)

    yield

    FILE_RECORDS.clear()
    FEATURE_RECORDS.clear()


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_upload_rejects_unsupported_file():
    response = client.post(
        "/api/files/",
        files={
            "file": (
                "document.txt",
                b"Some text",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400


def test_upload_rejects_empty_file():
    response = client.post(
        "/api/files/",
        files={
            "file": (
                "empty.kml",
                b"",
                "application/vnd.google-earth.kml+xml"
            )
        }
    )

    assert response.status_code == 400


def test_upload_rejects_oversized_file(monkeypatch):
    # Use a small limit to avoid creating a 50 MB test file.
    monkeypatch.setattr(files_module, "MAX_FILE_SIZE", 10)

    response = client.post(
        "/api/files/",
        files={
            "file": (
                "large.kml",
                b"x" * 11,
                "application/vnd.google-earth.kml+xml"
            )
        }
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "File size exceeds 50 MB."


def test_failed_processing_removes_uploaded_file(monkeypatch, tmp_path):
    def fake_read_geospatial_file(file_path, file_id):
        raise ValueError("Invalid geospatial file")

    monkeypatch.setattr(
        files_module,
        "read_geospatial_file",
        fake_read_geospatial_file
    )

    response = client.post(
        "/api/files/",
        files={
            "file": (
                "invalid.kml",
                b"invalid test content",
                "application/vnd.google-earth.kml+xml"
            )
        }
    )

    assert response.status_code == 400

    # The uploaded file should be removed.
    assert list(tmp_path.iterdir()) == []

    # No incomplete records should remain.
    assert FILE_RECORDS == {}
    assert FEATURE_RECORDS == {}


def test_upload_and_retrieve_file(monkeypatch):
    sample_features = [
        {
            "type": "Feature",
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [88.40, 22.50],
                    [88.41, 22.50],
                    [88.41, 22.51],
                    [88.40, 22.51],
                    [88.40, 22.50]
                ]]
            },
            "properties": {"name": "Test Area"}
        }
    ]

    def fake_read_geospatial_file(file_path, file_id):
        return {
            "feature_count": 1,
            "crs": "EPSG:4326",
            "features": sample_features
        }

    monkeypatch.setattr(
        files_module,
        "read_geospatial_file",
        fake_read_geospatial_file
    )

    upload_response = client.post(
        "/api/files/",
        files={
            "file": (
                "sample.kml",
                b"fake test content",
                "application/vnd.google-earth.kml+xml"
            )
        }
    )

    assert upload_response.status_code == 200

    upload_data = upload_response.json()
    file_id = upload_data["id"]

    assert upload_data["filename"] == "sample.kml"
    assert upload_data["feature_count"] == 1
    assert upload_data["crs"] == "EPSG:4326"
    assert upload_data["status"] == "COMPLETED"

    info_response = client.get(f"/api/files/{file_id}/")

    assert info_response.status_code == 200
    assert info_response.json()["id"] == file_id


def test_get_nonexistent_file():
    response = client.get(
        "/api/files/nonexistent-id/"
    )

    assert response.status_code == 404


def test_get_measurements_for_uploaded_file(monkeypatch):
    sample_features = [
        {
            "type": "Feature",
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [88.40, 22.50],
                    [88.41, 22.50],
                    [88.41, 22.51],
                    [88.40, 22.51],
                    [88.40, 22.50]
                ]]
            },
            "properties": {"name": "Test Area"}
        }
    ]

    def fake_read_geospatial_file(file_path, file_id):
        return {
            "feature_count": 1,
            "crs": "EPSG:4326",
            "features": sample_features
        }

    monkeypatch.setattr(
        files_module,
        "read_geospatial_file",
        fake_read_geospatial_file
    )

    upload_response = client.post(
        "/api/files/",
        files={
            "file": (
                "sample.kml",
                b"fake test content",
                "application/vnd.google-earth.kml+xml"
            )
        }
    )

    file_id = upload_response.json()["id"]

    response = client.get(
        f"/api/files/{file_id}/measurements/"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["file_id"] == file_id
    assert data["feature_count"] == 1
    assert data["source_crs"] == "EPSG:4326"
    assert data["measurement_crs"] is not None
    assert len(data["measurements"]) == 1
    assert data["measurements"][0]["measurement_type"] == "area"
    assert data["measurements"][0]["area_sqm"] > 0


def test_measurements_for_nonexistent_file():
    response = client.get(
        "/api/files/nonexistent-id/measurements/"
    )

    assert response.status_code == 404
