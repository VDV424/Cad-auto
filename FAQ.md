# Frequently Asked Questions (FAQ)

Here are answers to the most common questions regarding the platform.

---

## 1. Why does `cli.py info` report "CadQuery: NOT INSTALLED"?
*   **Reason**: CadQuery requires Open CASCADE binaries which might not install cleanly on newer python versions or environments without appropriate pre-built wheels.
*   **Mitigation**: The backend is fully decoupled. If CadQuery is missing, the agent still extracts all primitives and compiles the editable python CadQuery script for you. You can export/download the `.py` script and run it in a workspace where CadQuery is configured (e.g. CQ-Editor).

---

## 2. When should I enable "Cloud VLM reasoning"?
*   **Use Case**: If your engineering drawings contain complex geometric dimensions, notations, or 2.5D visual parameters that cannot be parsed by OCR regex matching alone.
*   **Cost Management**: The VLM check runs a single budgeted request, downscaling the image beforehand to prevent high API token expenditures.

---

## 3. How do I solve PyTesseract initialization issues?
*   Ensure that the Tesseract OCR engine is installed natively on your OS.
*   Verify that your `.env` contains the correct absolute path to the executable:
    *   Windows: `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe`
    *   Linux/macOS: `TESSERACT_CMD=tesseract`
