# AI CAD Engineering Design Agent — Technical Manual & Project Guide

Welcome to the **AI CAD Engineering Design Agent** platform repository. This document serves as a comprehensive system guide, code-level explanation, and setup guide for developers and engineers.

---

## 1. System Architecture

The platform operates as a decoupled FastAPI service that processes 2D raster blue prints (PNG/JPEG) through a multi-stage computer vision and geometric constraints pipeline, reconstructing them into fully parametric 3D CAD scripts (CadQuery) and solid models (STEP/STL).

```
[ 2D Blueprint (PNG/JPEG) ]
           │
           ▼
[ app/vision/preprocessor.py ] ──► Grayscale, Adaptive Thresholding, Binarization
           │
           ▼
[ app/vision/deskew.py ]       ──► Hough Line Transform, Skew Angle Correction
           │
           ▼
[ app/geometry/primitives.py ] ──► HoughCircles, Contour Fits (Lines, Circles, Arcs)
           │
           ▼
[ app/geometry/features.py ]   ──► Parameter Snapping & Relationship Solver
           │
           ▼
[ app/vision/ocr_engine.py ]   ──► Text Recognition (PaddleOCR / PyTesseract)
           │
           ▼
[ app/vision/annotation_parser ]──► Regex extraction of Tolerances, Diameters, Threads
           │
           ▼
[ app/geometry/ortho_aligner.py]──► Multi-view 2D-to-3D projection (Depth Alignment)
           │
           ▼
[ app/cad/cadquery_generator.py]──► High-level parametric CadQuery script compiling
           │
           ├───────────────────────────────┐
           ▼                               ▼
[ app/cad/exporters.py ]         [ app/plugins/host.py ]
   (Faithful STEP/STL Solids)       (WebSocket active connections)
                                           │
                                           ▼
                                 [ plugins/autocad_connector.py ]
                                 (Direct Desktop CAD generation via COM)
```

---

## 2. Directory & Module Reference

### Core Application (`app/`)
*   **`main.py`**: The main entry point. Initializes the FastAPI app, manages REST API endpoints (`/api/upload`, `/api/generate`, `/api/jobs`, `/api/export`), and runs a secure WebSocket endpoint (`/ws/chat`) for assist-updates. Implements client rate-limiting with automatic TTL memory eviction and path traversal guards.
*   **`config.py`**: Settings loader using Pydantic Settings. Reads from `.env` and automatically handles data coercion, validation, and defaults without using manual environment lookups.
*   **`storage.py`**: SQLite database interface operating in Write-Ahead Logging (WAL) mode. Handles transactional job persistence (`create_job`, `update_job`, `append_log`, `list_jobs` with pagination).

### Vision Pipeline (`app/vision/`)
*   **`preprocessor.py`**: Clean, modular image filter utility applying bilateral filters, adaptive Gaussian thresholds, and morphological closing to clean drafting prints.
*   **`deskew.py`**: Automated blueprint orientation correction using Hough Line transforms to detect drafting angles and rotates the canvas to align.
*   **`ocr_engine.py`**: Unified OCR text reader utilizing PaddleOCR (if available) with PyTesseract fallback.
*   **`annotation_parser.py`**: Extraction engine that parses OCR tokens into structured engineering objects (e.g. symmetric/asymmetric tolerances, nominal thread diameters, pitches, chamfers, metric depths).

### Geometry & Solvers (`app/geometry/`)
*   **`primitives.py`**: OpenCV-based HoughCircles, HoughLinesP, and contour approximation loops to discover geometric shapes.
*   **`features.py`**: Grouping logic that aggregates primitive contours into engineering features (holes, fillet radii, slot boundaries).
*   **`ortho_aligner.py`**: Correlates different orthographic projection views (front, top, side) to align coordinates and estimate 3D bounds and extrusion depths.

### CAD Compilation (`app/cad/`)
*   **`cadquery_generator.py`**: Compiles extracted primitives, features, and depth coordinates into an executable Python script utilizing the **CadQuery** fluid API.
*   **`exporters.py`**: Solid modeling exporter. Compiles and executes the CadQuery script in-memory and writes out genuine STEP or STL solid geometries.
*   **`assemblies.py`**: Parses annotation parameters to build Bill of Materials (BOM) inventories, automatically grouping matching fastener categories and counting quantities.

### Integrations & Plugins (`app/plugins/` & `plugins/`)
*   **`app/plugins/host.py`**: WebSocket router that manages connected desktop CAD integrations, broadcasting CAD model updates to listener clients.
*   **`plugins/autocad_connector.py`**: Standalone client script utilizing Windows `pywin32` COM dispatch to programmatically draw geometries (extruded boxes, holes, cylinders) directly inside active AutoCAD desktop drawings.
*   **`plugins/solidworks_connector.py`**: Standalone client script connecting to active SolidWorks workspaces via COM APIs to build boss extrusions programmatically.

---

## 3. Database Schema

The persistence layer runs a single, lightweight SQLite database with WAL enabled.

```sql
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    status TEXT NOT NULL,       -- 'uploaded', 'processing', 'completed', 'failed'
    input_path TEXT NOT NULL,
    outputs TEXT NOT NULL,      -- JSON-encoded dict of format paths
    features TEXT NOT NULL,     -- JSON-encoded feature tree list
    logs TEXT NOT NULL,         -- JSON-encoded log lines list
    error TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_jobs_status_updated_at 
ON jobs(status, updated_at DESC);
```

---

## 4. Local Quality Assurance (CI/CD)

The project includes a self-contained local verification pipeline, eliminating remote CI dependencies. It executes inside the active python interpreter context using `sys.executable`.

### Run local checks:
```bash
python cli.py verify
```

This runs:
1.  **Compilation check** across all application source folders.
2.  **Unit tests execution** (using `coverage run -m unittest`).
3.  **Code coverage checking** (asserts overall coverage meets target threshold, default `60%`).
4.  **Security audit** scanning dependencies for known CVEs using `pip-audit`.

---

## 5. Deployment Guide

### Native Local Setup (Windows)
1.  Initialize a virtual environment:
    ```bash
    python -m venv venv
    venv\Scripts\activate
    ```
2.  Install dependencies:
    ```bash
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    ```
3.  Ensure Tesseract OCR is installed and the executable path is updated in your `.env` settings.
4.  Launch the FastAPI server:
    ```bash
    python cli.py serve
    ```

### Containerized Deployment (Docker)
1.  Build and start the container using Docker Compose:
    ```bash
    docker-compose up --build -d
    ```
2.  The container runs as a non-privileged system user (`cadagent`), exposes API port `8000`, and binds a named volume for uploads, outputs, and database cache.
