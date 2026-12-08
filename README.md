# Geospatial Measurement API

[![Python Tests](https://github.com/Md-Tausif-Hussain/geospatial-measurement-api/actions/workflows/tests.yml/badge.svg)](https://github.com/Md-Tausif-Hussain/geospatial-measurement-api/actions/workflows/tests.yml)

A REST API built with **FastAPI** and **GeoPandas** to upload, process, and calculate measurements from geospatial files.

The API supports KML files and ZIP archives containing Shapefiles. It extracts geographic features, identifies their geometry types and coordinate reference systems (CRS), and calculates area and length measurements using appropriate projected coordinate systems.

---

## Screenshots

### 1. API Documentation — Swagger UI

![Swagger UI](screenshots/swagger-ui.png)

### 2. File Upload — Successful Response

![File Upload](screenshots/file-upload.png)

### 3. Geospatial Measurements — API Response

![Measurements](screenshots/measurements.png)

### 4. GitHub Actions — Automated Tests

![GitHub Actions](screenshots/github-actions.png)

## Features

- Upload KML files and ZIP archives containing Shapefiles.
- Extract geospatial features, geometries, and their properties.
- Identify geometry types and source coordinate reference systems.
- Calculate area for Polygon and MultiPolygon geometries.
- Calculate length for LineString and MultiLineString geometries.
- Handle Point and MultiPoint geometries without unnecessary measurements.
- Transform geographic coordinates into suitable projected coordinate systems before metric calculations.
- Retrieve uploaded file metadata and measurement results.
- Validate ZIP archives against unsafe paths, duplicate entries, and excessive extraction sizes.
- Enforce a maximum upload size of 50 MB.
- Perform chunk-based file reading and extraction.
- Clean up uploaded and extracted files after processing failures.
- Provide automated tests using pytest.
- Run automated tests through GitHub Actions CI.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| FastAPI | REST API framework |
| GeoPandas | Geospatial data processing |
| Shapely | Geometry handling |
| PyProj | Coordinate reference system transformations |
| Pyogrio | Geospatial file reading |
| Uvicorn | ASGI development server |
| Pytest | Automated testing |
| HTTPX | API testing support |
| Ruff | Python linting and code quality |

## Project Structure

```text
geospatial-measurement-api/
│
├── .github/
│   └── workflows/
│       └── tests.yml
│
├── app/
│   ├── routes/
│   │   ├── __init__.py
│   │   └── files.py
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── file_processor.py
│   │   └── measurement.py
│   │
│   ├── __init__.py
│   ├── main.py
│   └── storage.py
│
├── tests/
│   ├── test_api.py
│   ├── test_file_processor.py
│   └── test_measurement.py
│
├── uploads/
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```

### Architecture Overview

The application follows a modular structure:

- **routes/** – Handles API requests and responses.
- **services/file_processor.py** – Validates and processes uploaded geospatial files.
- **services/measurement.py** – Calculates area and length measurements.
- **storage.py** – Maintains uploaded file metadata and extracted features in memory.
- **tests/** – Contains automated tests for API functionality, file processing, and measurement calculations.
- **.github/workflows/** – Contains the GitHub Actions CI workflow.

## Installation and Setup

### Prerequisites

- Python 3.10 or later.
- Git.
- pip.

### 1. Clone the repository

```bash
git clone https://github.com/Md-Tausif-Hussain/geospatial-measurement-api.git

cd geospatial-measurement-api
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Start the development server

```bash
uvicorn app.main:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

Alternative API documentation:

```text
http://127.0.0.1:8000/redoc
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/files/` | Upload and process a geospatial file |
| GET | `/api/files/{id}/` | Retrieve uploaded file metadata |
| GET | `/api/files/{id}/measurements/` | Retrieve calculated measurements |
| GET | `/health` | Check API health |

### 1. Upload a Geospatial File

**Endpoint:**

```http
POST /api/files/
```

**Supported formats:**

- `.kml`
- `.zip` containing one Shapefile

The ZIP archive must contain the required Shapefile components:

- `.shp`
- `.shx`
- `.dbf`

**Example using cURL:**

```bash
curl -X POST "http://127.0.0.1:8000/api/files/" \
  -F "file=@sample.kml"
```

**Example response:**

```json
{
  "id": "generated-file-id",
  "filename": "sample.kml",
  "stored_filename": "generated-file-id.kml",
  "file_size": 2048,
  "feature_count": 3,
  "crs": "EPSG:4326",
  "status": "COMPLETED",
  "message": "File uploaded and processed successfully."
}
```

The generated file ID can be used to retrieve metadata and measurement results.

### 2. Retrieve File Information

**Endpoint:**

```http
GET /api/files/{id}/
```

Returns metadata associated with the uploaded file, including:

- File ID.
- Original filename.
- Stored filename.
- File size.
- Feature count.
- Source CRS.
- Processing status.

### 3. Retrieve Measurements

**Endpoint:**

```http
GET /api/files/{id}/measurements/
```

Returns calculated measurements for the extracted geospatial features.

The response includes:

- File ID and filename.
- Feature count.
- Source CRS.
- Measurement CRS.
- Individual feature measurements.

**Example request:**

```bash
curl "http://127.0.0.1:8000/api/files/generated-file-id/measurements/"
```

The measurement endpoint uses the file ID returned by the upload endpoint.

### 4. Health Check

**Endpoint:**

```http
GET /health
```

Checks whether the API is running.

## Geospatial Measurement Methodology

Accurate geospatial measurements require appropriate coordinate reference systems.

Geographic coordinate systems such as **EPSG:4326** represent locations using longitude and latitude in degrees. Directly calculating area or length using these coordinates does not produce reliable square-metre or metre measurements.

This project follows the approach below:

1. Read the uploaded geospatial file.
2. Extract its features and source CRS.
3. Identify the geometry type.
4. Transform geographic geometries into a suitable projected CRS.
5. Calculate measurements using projected coordinates.
6. Return the measurement results along with the source and measurement CRS information.

### Supported Geometry Types

| Geometry | Measurement |
|---|---|
| Polygon | Area (m²) |
| MultiPolygon | Area (m²) |
| LineString | Length (m) |
| MultiLineString | Length (m) |
| Point | No measurement required |
| MultiPoint | No measurement required |

Unsupported geometry types and missing or empty geometries are handled gracefully.

## ZIP Archive Security

ZIP uploads are validated before extraction to reduce risks associated with untrusted archive files.

Security measures include:

- Maximum 1,000 archive entries.
- Maximum 200 MB total uncompressed archive size.
- Maximum 100 MB per Shapefile component.
- Protection against path traversal attacks.
- Rejection of symbolic links and unsupported special files.
- Rejection of duplicate archive entries.
- Validation of required Shapefile components (`.shp`, `.shx`, `.dbf`).
- Validation of supported component extensions.
- Chunk-based extraction to limit memory consumption.
- Cleanup of partially extracted files after failures.

The API also enforces a maximum uploaded file size of 50 MB.

## Running Tests

The project uses pytest for automated testing.

Run the complete test suite:

```bash
python -m pytest -v
```

The test suite covers:

- API health checks and endpoints.
- File upload validation.
- Unsupported and empty file rejection.
- Upload size restrictions.
- Geospatial area and length calculations.
- Polygon and MultiPolygon measurements.
- Point and unsupported geometry handling.
- Missing CRS and empty geometry handling.
- ZIP archive validation and extraction security.
- Path traversal and duplicate archive entry rejection.
- Failed upload cleanup.

**Current test status: 25 tests passing.**

### Code Quality

This project uses Ruff for Python linting.

Install Ruff if it is not already available:

```bash
pip install ruff
```

Run the project-wide lint check:

```bash
ruff check .
```

The project currently passes all Ruff checks.

## Continuous Integration

GitHub Actions is configured to run the automated test suite whenever code is pushed to the `main` branch or a pull request targets `main`.

Workflow configuration:

```text
.github/workflows/tests.yml
```

The CI workflow:

1. Checks out the repository.
2. Sets up Python.
3. Installs project dependencies.
4. Executes the pytest test suite.

**CI Status:** Passing

The status badge at the top of this README displays the latest workflow result.

[View GitHub Actions](https://github.com/Md-Tausif-Hussain/geospatial-measurement-api/actions)

## Design Decisions

- **FastAPI:** Provides a lightweight framework for building REST APIs and interactive documentation.
- **GeoPandas:** Simplifies reading and processing geospatial datasets.
- **Shapely:** Supports geometry operations and geometric measurements.
- **PyProj:** Handles coordinate reference system transformations.
- **Projected CRS:** Metric measurements are calculated after transforming geometries into an appropriate projected coordinate system.
- **Modular architecture:** Separates API routes, file processing, measurement calculations, and storage.
- **ZIP validation:** Reduces risks associated with untrusted archive uploads.
- **Chunk-based processing:** Helps limit memory consumption when handling uploaded files and archive extraction.
- **Automated testing:** Helps verify application functionality and protect against regressions.
- **GitHub Actions:** Automates testing whenever changes are pushed or submitted through pull requests.

## Current Limitations

- File metadata and extracted features are stored in memory.
- Uploaded file records are not persistent across server restarts.
- The API currently supports KML and ZIP-based Shapefiles.
- Authentication and user-level access control are not implemented.
- The application is currently designed as a local development project rather than a production deployment.

## Future Improvements

- Persistent database integration.
- Background processing for large geospatial datasets.
- Additional geospatial formats such as GeoJSON and GeoPackage.
- Authentication and authorization.
- Docker-based deployment.
- Cloud storage integration.
- Improved logging and monitoring.
- Production deployment and scalability improvements.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

**Developed by [Md Tausif Hussain](https://github.com/Md-Tausif-Hussain)**

[GitHub Repository](https://github.com/Md-Tausif-Hussain/geospatial-measurement-api)
