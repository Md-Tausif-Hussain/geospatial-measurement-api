
import zipfile

import pytest

from app.services.file_processor import (
    MAX_COMPONENT_SIZE,
    MAX_TOTAL_UNCOMPRESSED_SIZE,
    MAX_ZIP_ENTRIES,
    extract_shapefile_archive,
)


def create_test_zip(tmp_path, files):
    """Create a ZIP archive from filename/content pairs."""

    zip_path = tmp_path / "test.zip"

    with zipfile.ZipFile(zip_path, "w") as archive:
        for filename, content in files:
            archive.writestr(filename, content)

    return zip_path


def valid_shapefile_components():
    """Return minimal placeholder Shapefile components."""

    return [
        ("roads.shp", b"shapefile data"),
        ("roads.shx", b"index data"),
        ("roads.dbf", b"attribute data"),
    ]


def test_valid_zip_components_are_extracted(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    zip_path = create_test_zip(
        tmp_path,
        valid_shapefile_components()
    )

    result = extract_shapefile_archive(zip_path, "test-001")

    assert result.exists()
    assert result.name == "roads.shp"
    assert (result.parent / "roads.shx").exists()
    assert (result.parent / "roads.dbf").exists()


def test_multiple_shapefiles_are_rejected(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    files = valid_shapefile_components() + [
        ("buildings.shp", b"data"),
        ("buildings.shx", b"data"),
        ("buildings.dbf", b"data"),
    ]

    zip_path = create_test_zip(tmp_path, files)

    with pytest.raises(ValueError, match="exactly one Shapefile"):
        extract_shapefile_archive(zip_path, "test-002")


def test_missing_required_component_is_rejected(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    files = [
        ("roads.shp", b"data"),
        ("roads.shx", b"data"),
    ]

    zip_path = create_test_zip(tmp_path, files)

    with pytest.raises(ValueError, match="requires SHP, SHX and DBF"):
        extract_shapefile_archive(zip_path, "test-003")


def test_path_traversal_is_rejected(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    files = [
        ("../roads.shp", b"data"),
        ("../roads.shx", b"data"),
        ("../roads.dbf", b"data"),
    ]

    zip_path = create_test_zip(tmp_path, files)

    with pytest.raises(ValueError, match="Unsafe ZIP"):
        extract_shapefile_archive(zip_path, "test-004")


def test_duplicate_archive_entries_are_rejected(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    zip_path = tmp_path / "duplicate.zip"

    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr("roads.shp", b"first")
        archive.writestr("roads.shp", b"second")
        archive.writestr("roads.shx", b"index")
        archive.writestr("roads.dbf", b"attributes")

    with pytest.raises(ValueError, match="duplicate entries"):
        extract_shapefile_archive(zip_path, "test-005")


def test_excessive_zip_entries_are_rejected(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    files = [
        (f"folder/file_{i}.txt", b"data")
        for i in range(MAX_ZIP_ENTRIES + 1)
    ]

    zip_path = create_test_zip(tmp_path, files)

    with pytest.raises(ValueError, match="too many files"):
        extract_shapefile_archive(zip_path, "test-006")


def test_oversized_component_is_rejected(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    zip_path = create_test_zip(
        tmp_path,
        [
            ("roads.shp", b"x" * (MAX_COMPONENT_SIZE + 1)),
            ("roads.shx", b"index"),
            ("roads.dbf", b"attributes"),
        ]
    )

    with pytest.raises(ValueError, match="100 MB"):
        extract_shapefile_archive(zip_path, "test-007")


def test_oversized_total_archive_is_rejected(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    zip_path = create_test_zip(
        tmp_path,
        [
            ("roads.shp", b"x" * (MAX_TOTAL_UNCOMPRESSED_SIZE + 1)),
            ("roads.shx", b"index"),
            ("roads.dbf", b"attributes"),
        ]
    )

    with pytest.raises(ValueError, match="200 MB"):
        extract_shapefile_archive(zip_path, "test-008")
