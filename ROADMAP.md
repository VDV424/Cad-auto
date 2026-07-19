# Project Roadmap

This roadmap lists completed features and upcoming enhancements.

---

## 🚀 Version 1.0 (Current)

*   **Modular Pipeline**: Integrated OpenCV contour analysis, skew corrections, and annotation parsing.
*   **Dual OCR Engine**: Support for PaddleOCR with PyTesseract fallback.
*   **Pydantic Configuration**: Clean settings mapping via `pydantic-settings`.
*   **Local CI tool**: The new `python cli.py verify` script checking tests, coverage, and dependency audits.
*   **CAD Plugins**: direct COM bridges for AutoCAD and SolidWorks via WebSocket connections.

---

## 📅 Short-Term Goals (Next 3 Months)

*   [ ] **Wire up Dead Code Modules**: Integrate the `ConstraintManager`, `AssemblyManager`, `CADValidator`, and `CADAutoRepair` feedback loops into the central pipeline job runner.
*   [ ] **Upgrade Three.js Viewport**: Update frontend Three.js version and improve OrbitControls navigation.
*   [ ] **FastAPI Async client**: Migrate VLM cloud connections from synchronous `requests` to asynchronous `httpx`.

---

## 🔭 Long-Term Goals (Next 12 Months)

*   [ ] **PostgreSQL Migration**: Support migrating job store from SQLite to PostgreSQL for multi-worker production scale.
*   [ ] **Local VLM Integration**: Enable offline inference with small vision-language models (e.g. Florence-2 or Qwen2.5-VL) running locally on CUDA-capable machines.
*   [ ] **Interactive UI Parametric Editing**: Allow adjusting features and editing parameters directly in the browser feature tree.
