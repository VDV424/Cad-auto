# Quick Start Guide

Start processing drawing blueprints in 3 simple steps.

---

## Step 1: Start the Server

Launch the web backend (FastAPI and Uvicorn) via CLI:
```bash
python cli.py serve
```
Open your browser and navigate to `http://localhost:8000`. You will see the dark-themed CAD Agent viewport dashboard.

---

## Step 2: Process a Drawing (Web UI)

1.  Drag and drop an engineering drawing image (PNG or JPEG) onto the **2D Blueprint / Drawing Viewer** dropzone.
2.  The upload completes and launches the reconstruction pipeline automatically.
3.  Click **Connect AutoCAD** to establish direct COM connection to your running AutoCAD drawing instance.
4.  Once processing is complete, select a node in the **CAD Feature Tree** to inspect extracted dimensions in the **Properties Inspector**.
5.  Click **Download CAD Model** inside the **Export Wizard** to get the generated CadQuery script.

---

## Step 3: Headless CLI Reconstruction

If you want to run the pipeline headless directly from your terminal:

```bash
# Process drawing and save as STEP solid
python cli.py process data/uploads/drawing.png -f step -o output_model.step

# Run environment check
python cli.py info
```
If CadQuery is not installed in the environment, the CLI gracefully degrades and outputs the executable Python CadQuery script instead.
