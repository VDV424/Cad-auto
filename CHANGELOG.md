# Changelog

All notable changes to this project will be documented in this file. This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] - 2026-07-19

### Added
*   Initial release of the AI CAD Engineering Design Agent backend.
*   Computer vision modules for thresholding, morphological closing, and Hough contour alignment.
*   PaddleOCR & PyTesseract unified text recognition interfaces.
*   Pydantic Settings configurations.
*   SQLite WAL mode storage model.
*   WebSocket client hosts for desktop AutoCAD and SolidWorks COM synchronization.
*   Dark-themed web dashboard and Three.js 3D STL viewport.

### Changed
*   Moved Gemini API Key authentication from URL query string to HTTP headers (`x-goog-api-key`) for enhanced security traces.
*   Refactored `config.py` settings to eliminate raw `os.getenv()` calls, delegating environment validation entirely to Pydantic.
*   Added local independent verification CLI command (`python cli.py verify`) checking compilation, tests, coverage, and security audits.
*   Adjusted FastAPI upload response to `201 Created` and generate to `202 Accepted`.
