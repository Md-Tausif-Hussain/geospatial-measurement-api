
import json
import shutil
import stat
import zipfile
from pathlib import Path, PurePosixPath

import geopandas as gpd


# ZIP archive security limits
MAX_ZIP_ENTRIES = 1000
MAX_TOTAL_UNCOMPRESSED_SIZE = 200 * 1024 * 1024
MAX_COMPONENT_SIZE = 100 * 1024 * 1024

# Read and extract files in small chunks
CHUNK_SIZE = 1024 * 1024

ALLOWED_SHAPEFILE_EXTENSIONS = {
    ".shp",
    ".shx",
    ".dbf",
    ".prj",
    ".cpg"
}

REQUIRED_SHAPEFILE_EXTENSIONS = {
    ".shp",
    ".shx",
    ".dbf"
}


def validate_zip_member(info):
    """
    Validate a ZIP entry's path and file type.

    Prevents path traversal, absolute paths,
    symbolic links and unsupported special files.
    """

    raw_name = info.filename.replace("\\", "/")

    if "\x00" in raw_name:
        raise ValueError("ZIP contains an invalid file path.")

    member = PurePosixPath(raw_name)

    if (
        member.is_absolute()
        or ".." in member.parts
        or not member.parts
        or ":" in member.parts[0]
        or raw_name.startswith("//")
    ):
        raise ValueError("Unsafe ZIP archive path.")

    # Check Unix file type information stored in ZIP metadata
    mode = info.external_attr >> 16
    file_type = stat.S_IFMT(mode)

    if file_type == stat.S_IFLNK:
        raise ValueError(
            "Symbolic links are not allowed in ZIP archives."
        )

    if file_type not in (0, stat.S_IFREG, stat.S_IFDIR):
        raise ValueError(
            "Unsupported file type in ZIP archive."
        )

    return member


def extract_shapefile_archive(file_path, file_id):
    """
    Safely extract the components of one Shapefile
    from a ZIP archive.
    """

    file_path = Path(file_path)

    # Use the actual upload directory instead of hardcoding "uploads"
    extract_dir = (
        file_path.parent / file_id / "extracted"
    )

    extraction_started = False

    try:
        with zipfile.ZipFile(file_path, "r") as archive:

            archive_infos = archive.infolist()

            # Validate the number of archive entries
            if len(archive_infos) > MAX_ZIP_ENTRIES:
                raise ValueError(
                    "ZIP archive contains too many files."
                )

            # Validate total uncompressed size
            total_declared_size = sum(
                info.file_size for info in archive_infos
            )

            if total_declared_size > MAX_TOTAL_UNCOMPRESSED_SIZE:
                raise ValueError(
                    "ZIP archive exceeds the maximum "
                    "uncompressed size of 200 MB."
                )

            # Validate individual component sizes
            for info in archive_infos:
                if info.file_size > MAX_COMPONENT_SIZE:
                    raise ValueError(
                        "A ZIP component exceeds the "
                        "maximum allowed size of 100 MB."
                    )

            # Validate all archive paths and reject duplicate names
            validated_entries = []
            seen_names = set()

            for info in archive_infos:

                member = validate_zip_member(info)

                normalized_name = member.as_posix().casefold()

                if normalized_name in seen_names:
                    raise ValueError(
                        "ZIP archive contains duplicate entries."
                    )

                seen_names.add(normalized_name)

                validated_entries.append((info, member))

            # Identify Shapefile candidates
            shp_entries = [
                (info, member)
                for info, member in validated_entries
                if not info.is_dir()
                and member.suffix.lower() == ".shp"
            ]

            if len(shp_entries) != 1:
                raise ValueError(
                    "ZIP must contain exactly one Shapefile."
                )

            shp_info, shp_member = shp_entries[0]

            base_name = shp_member.stem.casefold()
            parent = shp_member.parent

            # Select only components belonging to this Shapefile
            selected_files = []

            for info, member in validated_entries:

                if info.is_dir():
                    continue

                if member.parent != parent:
                    continue

                if member.stem.casefold() != base_name:
                    continue

                if member.suffix.lower() in ALLOWED_SHAPEFILE_EXTENSIONS:
                    selected_files.append((info, member))

            # Reject duplicate component extensions
            component_extensions = [
                member.suffix.lower()
                for _, member in selected_files
            ]

            if len(component_extensions) != len(
                set(component_extensions)
            ):
                raise ValueError(
                    "ZIP contains duplicate Shapefile components."
                )

            available_extensions = set(component_extensions)

            if not REQUIRED_SHAPEFILE_EXTENSIONS.issubset(
                available_extensions
            ):
                raise ValueError(
                    "Shapefile requires SHP, SHX and DBF files."
                )

            # Create a fresh extraction directory
            extract_dir.mkdir(parents=True, exist_ok=False)
            extraction_started = True

            actual_total_size = 0

            # Extract selected files using bounded memory
            for info, member in selected_files:

                destination = extract_dir / member.name
                component_size = 0

                with archive.open(info, "r") as source:
                    with destination.open("xb") as target:

                        while True:
                            chunk = source.read(CHUNK_SIZE)

                            if not chunk:
                                break

                            component_size += len(chunk)
                            actual_total_size += len(chunk)

                            # Enforce actual extraction limits
                            if component_size > MAX_COMPONENT_SIZE:
                                raise ValueError(
                                    "Extracted component exceeds "
                                    "the maximum allowed size."
                                )

                            if actual_total_size > MAX_TOTAL_UNCOMPRESSED_SIZE:
                                raise ValueError(
                                    "Extracted ZIP contents exceed "
                                    "the maximum allowed size."
                                )

                            target.write(chunk)

            return extract_dir / shp_member.name

    except Exception:
        # Remove partially extracted files if extraction fails
        if extraction_started:
            shutil.rmtree(extract_dir, ignore_errors=True)

        raise


def read_geospatial_file(file_path: Path, file_id: str):
    """
    Read a KML or ZIP Shapefile and extract its features.
    """

    file_path = Path(file_path)
    extension = file_path.suffix.lower()

    try:

        # Case 1: Read KML
        if extension == ".kml":

            gdf = gpd.read_file(
                file_path,
                engine="pyogrio"
            )

        # Case 2: Read ZIP containing a Shapefile
        elif extension == ".zip":

            shp_path = extract_shapefile_archive(
                file_path,
                file_id
            )

            gdf = gpd.read_file(
                shp_path,
                engine="pyogrio"
            )

        else:
            raise ValueError("Unsupported geospatial format.")

        # Extract feature information as GeoJSON
        feature_collection = json.loads(gdf.to_json())

        features = feature_collection["features"]

        return {
            "feature_count": len(gdf),
            "crs": str(gdf.crs) if gdf.crs else None,
            "features": features
        }

    except Exception:
        # If ZIP processing fails after extraction,
        # remove the complete extraction directory.
        if extension == ".zip":
            extraction_parent = file_path.parent / file_id
            shutil.rmtree(
                extraction_parent,
                ignore_errors=True
            )

        raise
