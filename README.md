
# Geospatial Measurement API

[![Python Tests](https://github.com/Md-Tausif-Hussain/geospatial-measurement-api/actions/workflows/tests.yml/badge.svg)](https://github.com/Md-Tausif-Hussain/geospatial-measurement-api/actions/workflows/tests.yml)

A REST API built with FastAPI and GeoPandas to upload, process, and calculate measurements from geospatial files.

The API supports KML files and ZIP archives containing Shapefiles. It extracts geographic features, identifies their geometry types and coordinate reference systems (CRS), and calculates area and length measurements using appropriate projected coordinate systems.

## Features

- Upload KML files and ZIP archives containing Shapefiles.
- Extract geospatial features and their properties.
- Identify geometry types and source CRS.
- Calculate area for Polygon and MultiPolygon geometries.
- Calculate length for LineString and MultiLineString geometries.
- Handle Point and MultiPoint geometries without unnecessary measurements.
- Transform geographic coordinates into a suitable projected CRS before metric calculations.
- Retrieve uploaded file metadata and measurement results.
- Validate ZIP archives against unsafe paths, duplicate entries, and excessive extraction sizes.
- Enforce a maximum upload size of 50 MB.
- Provide automated tests using pytest.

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

## Project Structure

```text
geospatial-measurement-api/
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
├── requirements.txt
├── README.md
├── .gitignore
└── main.py
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/geospatial-measurement-api.git

cd geospatial-measurement-api
```

Replace `YOUR_USERNAME` with your GitHub username.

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

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/files/` | Upload and process a geospatial file |
| GET | `/api/files/{id}/` | Retrieve uploaded file metadata |
| GET | `/api/files/{id}/measurements/` | Retrieve calculated measurements |
| GET | `/health` | Check API health |

### 1. Upload a geospatial file

**Endpoint:**

```http
POST /api/files/
```

**Supported formats:**
- `.kml`
- `.zip` containing one Shapefile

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

### 2. Retrieve file information

**Endpoint:**

```http
GET /api/files/{id}/
```

Returns metadata associated with the uploaded file.

### 3. Retrieve measurements

**Endpoint:**

```http
GET /api/files/{id}/measurements/
```

Returns calculated measurements for the extracted features.

The response includes:

- File ID and filename.
- Feature count.
- Source CRS.
- Measurement CRS.
- Individual feature measurements.

### 4. Health check

**Endpoint:**

```http
GET /health
```

Checks whether the API is running.

## Geospatial Measurement Methodology

Accurate geospatial measurements require appropriate coordinate reference systems.

Geographic coordinate systems such as EPSG:4326 represent locations using longitude and latitude in degrees. Directly calculating area or length using these coordinates does not produce reliable square-metre or metre measurements.

This project uses the following approach:

1. Read the uploaded geospatial file.
2. Extract its features and source CRS.
3. Identify the geometry type.
4. Transform geographic geometries into a suitable projected CRS.
5. Calculate measurements using projected coordinates.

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

ZIP uploads are validated before extraction.

Security measures include:

- Maximum 1,000 archive entries.
- Maximum 200 MB total uncompressed archive size.
- Maximum 100 MB per component.
- Protection against path traversal.
- Rejection of symbolic links and unsupported special files.
- Rejection of duplicate archive entries.
- Validation of required Shapefile components (`.shp`, `.shx`, `.dbf`).
- Chunk-based extraction to limit memory consumption.
- Cleanup of partially extracted files after failures.

The API also enforces a maximum uploaded file size of 50 MB.

## Running Tests

Run the complete automated test suite:

```bash
python -m pytest -v
```

The test suite covers:

- API endpoints and upload validation.
- Geospatial area and length calculations.
- Geometry edge cases.
- ZIP archive validation and extraction security.
- Failed upload cleanup.

**Current test status:** 25 tests passing.

## Design Decisions

- **FastAPI:** Provides a lightweight framework for building REST APIs and interactive documentation.
- **GeoPandas:** Simplifies reading and processing geospatial datasets.
- **Projected CRS:** Metric measurements are calculated after transforming geometries into an appropriate projected coordinate system.
- **Modular architecture:** Separates API routes, file processing, measurement calculations, and storage.
- **ZIP validation:** Reduces risks associated with untrusted archive uploads.
- **Automated testing:** Helps verify application functionality and protect against regressions.

## Current Limitations

- File metadata and extracted features are stored in memory.
- Uploaded file records are not persistent across server restarts.
- The API currently supports KML and ZIP-based Shapefiles.
- Authentication and user-level access control are not implemented.

## Future Improvements

- Persistent database integration.
- Background processing for large geospatial datasets.
- Additional formats such as GeoJSON and GeoPackage.
- Authentication and authorization.
- Docker-based deployment.
- Cloud storage integration.
- Improved logging and monitoring.

## License

This project is licensed under the MIT License.
