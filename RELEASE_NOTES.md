# Release Notes — Version 1.0.0 (Initial Release)

We are proud to announce the initial release of the **AI CAD Engineering Design Agent** platform! This release introduces a modular backend architecture to reconstruct engineering drawings into editable solid CAD files.

---

## What's in this Release

### 1. Unified Computer Vision Pipeline
*   Preprocesses drawings using adapt thresholds and morphological filtering.
*   Corrects rotated or skewed blueprint images automatically.
*   Extracts lines, concentric circles, slots, and arc shapes.

### 2. Parameter Snapping & Annotation Parsing
*   Dual OCR wrapper for PaddleOCR and PyTesseract.
*   Automatic regex parsing of engineering drawing tags (tolerances, diameters, chamfers, metric threads).

### 3. Asynchronous Task Execution & Persistent Storage
*   SQLite-backed job storage with Write-Ahead Logging (WAL) enabled.
*   FastAPI backend routing with separate static Web dashboard UI.
*   Client rate limiting and path traversal mitigations.

### 4. Desktop CAD Synchronization
*   WebSocket protocol bridging updates directly to AutoCAD and SolidWorks workspaces.
