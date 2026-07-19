# AI CAD Engineering Design Agent

<div align="center">
  <img src="https://raw.githubusercontent.com/tomchristie/uvicorn/main/docs/uvicorn.png" alt="AI CAD Logo" width="120" height="120" style="border-radius: 20px; box-shadow: 0 4px 20px rgba(99, 102, 241, 0.15); margin-bottom: 20px;" />
  
  <p><strong>Convert natural language, blueprints, sketches, and engineering drawings into fully editable, parametric 3D CAD models.</strong></p>

  [![CI/CD Local Verification](https://github.com/your-username/your-repo-name/actions/workflows/ci.yml/badge.svg)](https://github.com/your-username/your-repo-name/actions)
  [![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
  [![Python](https://img.shields.io/badge/Python-3.9--3.11-green.svg)](docs/INSTALL.md)
  [![FastAPI](https://img.shields.io/badge/FastAPI-v0.110%2B-indigo.svg)](docs/API_REFERENCE.md)
  [![Coverage](https://img.shields.io/badge/Coverage-63%25-brightgreen.svg)](docs/TESTING.md)
</div>

---

## 📖 Table of Contents
*   [Problem Statement & Solution](#-problem-statement--solution)
*   [Key Features](#-key-features)
*   [System Architecture](#-system-architecture)
*   [Technology Stack](#-technology-stack)
*   [Directory Layout](#-directory-layout)
*   [Quick Start Setup](#-quick-start-setup)
*   [API Endpoints](#-api-endpoints)
*   [Local QA & Verification](#-local-qa--verification)
*   [Roadmap](#-roadmap)
*   [License](#-license)

---

## 🎯 Problem Statement & Solution

### The Problem
Converting 2D technical drawings, legacy paper blueprints, or mechanical layouts into solid 3D CAD models (STEP/STL) remains a manual, time-consuming task. Drafting engineers spend hours manually translating orthographic projections and snapped dimension callouts into modern parametric CAD modeling software.

### The Solution
The **AI CAD Engineering Design Agent** provides an automated, production-grade platform that parses 2D blueprints using modular computer vision, OCR text extraction, and geometric relationship constraint solving. The platform compiles these inputs into fully executable, parametric **CadQuery** models, allowing rapid rendering, solid export, and direct desktop CAD workspace synchronization.

---

## 🌟 Key Features

*   **2D Vision Pipeline:** Bilateral denoise filters, adaptive Gaussian thresholds, deskewing orientation matrices, and contour approximation loops to isolate lines, circles, concentric holes, slots, and fillets.
*   **Engineering Annotation Parsing:** Parses symmetric/asymmetric tolerances, nominal diameters, thread specifications, chamfers, and depths via PaddleOCR/Tesseract.
*   **3D Extrusion Estimation:** Integrates an orthographic view aligner that correlates front, top, and side views to estimate bounding coordinates and depths.
*   **Parametric CadQuery Compilation:** Compiles extracted features into valid python scripts invoking the CadQuery solid-modeling library.
*   **Desktop CAD Integration:** WebSocket broadcast endpoints syncing parametric update sequences directly with AutoCAD and SolidWorks workspaces using win32 COM interfaces.
*   **Asynchronous WAL Job Store:** Transactional job tracking database running SQLite with Write-Ahead Logging (WAL) enabled.

---

## 🏗️ System Architecture

```
                 ┌─────────────────────────────────┐
                 │  2D Raster Blueprint (PNG/JPEG) │
                 └────────────────┬────────────────┘
                                  │
                                  ▼
                   [ Image Enhancement & Deskew ]
                    • Morphology & Bilateral Filter
                    • Hough Line orientation rotate
                                  │
                 ┌────────────────┴────────────────┐
                 ▼                                 ▼
       [ Primitive Extractor ]           [ OCR Annotation Parser ]
       • Lines, Circles, Arcs            • PaddleOCR & PyTesseract
       • Fillets, Slots, Radii           • RegEx tag mappings
                 │                                 │
                 └────────────────┬────────────────┘
                                  │
                                  ▼
                     [ Orthographic 2D Aligner ]
                      • Group projected views
                      • Estimate 3D depths
                                  │
                                  ▼
                       [ CadQuery Generator ]
                      • Output python script
                                  │
                 ┌────────────────┴────────────────┐
                 ▼                                 ▼
        [ Solid Exporter ]              [ WebSocket Host ]
        • STEP / STL solids                    │
                                               ▼
                                   [ AutoCAD COM Bridge ]
                                   (Direct CAD draw)
```

---

## 💻 Technology Stack

*   **Backend Core:** FastAPI, Uvicorn, Python 3.9–3.11.
*   **Vision & Shape Fitting:** OpenCV (cv2), NumPy, Pillow.
*   **Text & Drafting Recognition:** PaddleOCR, PyTesseract (Tesseract OCR).
*   **CAD Solids Compiler:** CadQuery, Open CASCADE technology.
*   **Frontend UI:** HTML5, CSS Variables (Design System), Vanilla JavaScript, Three.js (r128 WebGL Viewer).
*   **Database:** SQLite (WAL mode, transactional).
*   **Deployment:** Docker, Docker Compose, NGINX Reverse Proxy, Kubernetes.

---

## 📂 Directory Layout

```
cad-automation/
├── app/
│   ├── config.py           # Settings loader (Pydantic Settings)
│   ├── main.py             # FastAPI App, REST API & WebSockets Router
│   ├── storage.py          # SQLite persistence WAL engine
│   ├── vision/             # cv2 preprocessing, deskew, and OCR engine
│   ├── geometry/           # Primitives extraction & constraints alignment
│   ├── cad/                # CadQuery solid script compiling and export
│   ├── validation/         # Dimension validations and feedback loop
│   └── static/             # Three.js 3D Viewport frontend dashboard
├── docs/                   # System manuals & developer deep-dives
│   ├── ARCHITECTURE.md     # Engineering pipelines explanation
│   ├── DATABASE.md         # Database schema and PRAGMA settings
│   ├── API_REFERENCE.md    # REST API & WebSocket specifications
│   ├── TESTING.md          # Local QA verify framework guide
│   └── DEPLOYMENT.md       # Docker, NGINX, and Kubernetes deployment
├── kubernetes/             # Production deployment manifests
│   └── deployment.yaml     # Kubernetes deployment template
├── nginx/                  # Web server configs
│   └── nginx.conf          # NGINX reverse proxy template
├── plugins/                # Standalone desktop CAD COM bridge clients
│   ├── autocad_connector.py # AutoCAD direct draw client script
│   └── solidworks_connector.py # SolidWorks direct draw client script
├── tests/                  # Unit test suites (API, vision, CAD)
├── cli.py                  # CLI controller (serve, process, verify)
├── requirements.txt        # Package dependencies
└── docker-compose.yml      # Container orchestration
```

---

## 🚀 Quick Start Setup

Detailed step-by-step setup guides can be found in the [docs/INSTALL.md](docs/INSTALL.md) guide.

### 1. Local Native Setup (Windows)
Make sure you have Python 3.9–3.11 installed, plus native [Tesseract OCR](docs/INSTALL.md).
```bash
# Initialize and activate virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Launch the Application Server
```bash
python cli.py serve
```
Open `http://localhost:8000` to interact with the modern dark web dashboard.

---

## 🔌 API Endpoints

A detailed API mapping can be found in the [docs/API_REFERENCE.md](docs/API_REFERENCE.md) specification.

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/upload` | `POST` | Upload blueprint PNG/JPEG image (returns job ID). |
| `/api/generate/{id}` | `POST` | Triggers background reconstruction job. |
| `/api/jobs/{id}` | `GET` | Fetches job outputs and execution logs. |
| `/api/export/{id}/{fmt}`| `GET` | Downloads the compiled solid model (`py`, `step`, `stl`). |
| `/ws/chat` | `WS` | Interacts with assistant and polls live metrics. |

---

## 🛡️ Local QA & Verification

The project implements a platform-independent verification CLI pipeline running on the active python environment. Run checks locally before any code commit:

```bash
python cli.py verify
```
This automatically verifies compilation, unit tests, code coverage targets, and dependency security checks. See [docs/TESTING.md](docs/TESTING.md).

---

## 🗺️ Roadmap
The complete feature plan can be found in the [ROADMAP.md](ROADMAP.md) file.
*   **V1.1:** Wire up the validation and auto-repair parameters feedback loop into active pipeline runs.
*   **V1.2:** Integrate local small vision-language models (e.g. Microsoft Florence-2) to allow complete offline execution.

---

## 📄 License
Licensed under the Apache License, Version 2.0 (the "License"). See [LICENSE](LICENSE) for details.
