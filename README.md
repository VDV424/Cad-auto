# AI CAD Engineering Design Agent

The **AI CAD Engineering Design Agent** is a production-grade platform that converts natural language, blueprints, sketches, and engineering drawings into fully editable, parametric 3D CAD models.

---

## Key Features

- **Computer Vision Pipeline**: Custom OpenCV-based enhancement, perspective warps, deskewing, contour shapes extraction, and PaddleOCR integration.
- **AI Model Orchestration**: Decoupled interface supporting local YOLOv11 (Oriented Bounding Boxes for symbols), SAM2 segmentors, and cloud VLM (Gemini / OpenAI API) visual reasoning.
- **Parametric Reconstruction**: Extracts geometric constraints (tangency, concentricity, parallelisms) to compile robust **CadQuery** solid modeling scripts.
- **Assemblies & BOM**: Parses mechanical assembly drawings to isolate fasteners (bearings, bolts, nuts) and generate Bill of Materials (BOM) inventories.
- **Validation Loop**: Interlock feedback system that compares 3D solid coordinates against original OCR drawings labels, automatically repairing discrepancies.
- **Desktop CAD Plugins**: WebSocket bridge interface for AutoCAD, Fusion 360, SolidWorks, and Inventor.

---

## Repository Layout

```
cad-automation/
├── app/
│   ├── config.py           # Settings loader (Paths, devices, keys)
│   ├── main.py             # FastAPI App definition (REST + WebSockets)
│   ├── vision/             # OpenCV and OCR logic
│   ├── models/             # Local and cloud VLM orchestration
│   ├── geometry/           # Primitives extraction & constraints solver
│   ├── cad/                # CadQuery generation & formats export
│   ├── validation/         # Dimension validations and feedback loop
│   ├── static/             # Modern dark themed Web UI (Three.js)
│   └── plugins/            # WebSocket bridge host for desktop CAD apps
├── tests/                  # Unit and integration test suites
├── cli.py                  # Click-based CLI utility manager
├── requirements.txt        # PIP dependencies definitions
├── Dockerfile              # Containerization template
└── docker-compose.yml      # Orchestration compose template
```

---

## Quick Start Setup

### 1. Local Setup (Windows)

Ensure you have Python 3.9 - 3.11 installed. Create a virtual environment and install all packages:

```bash
# Create and activate environment
python -m venv venv
venv\Scripts\activate

# Upgrade pip and install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Starting the Server

Launch the web backend (FastAPI and Uvicorn) via CLI:

```bash
python cli.py serve
```

Open your browser and navigate to `http://localhost:8000` to interact with the modern dark web UI dashboard.

### 3. CLI Commands

Run headless reconstruction directly on drawing files:

```bash
# Execute headless process pipeline
python cli.py process path/to/drawing.png -f step -o model.step

# Run environment check
python cli.py info
```

### 4. Running Unit Tests

Run the full testing suite:

```bash
python -m unittest discover -s tests
```

---

## Integration Plugins

External desktop CAD tools connect to the platform via WebSockets. When a model is updated on the browser viewport, the backend streams the parametric features sequence to the active CAD workspace.

### Endpoint Structure:
- Plugin WebSocket Endpoint: `ws://localhost:8000/api/plugins/ws`
- REST Model Endpoint: `http://localhost:8000/api/plugins/active-model`
