# Testing Infrastructure & QA Automation

The system uses standard Python `unittest` framework combined with a local verify execution pipeline.

---

## 1. Test Architecture

The tests directory is organized as:
*   **`test_backend.py`**: Validates API router security headers (X-Content-Type, CSP), image file upload size exclusions, job creation lifecycle, and REST status code mappings.
*   **`test_cad.py`**: Validates assembly component listings, quantity aggregates in the BOM database, undo/redo stacks inside the feature tree, and CadQuery solid extrusion scripting.
*   **`test_vision.py`**: Validates BGR image grayscale transformations, Hough skew-angle edge cases, and OCR annotation parsing (diameters, symmetric/asymmetric tolerances, and thread specifications).

---

## 2. Running Local Verification Checks

Before pushing code changes, run the local QA pipeline check:

```bash
python cli.py verify
```

This runs:
1.  **`compileall`**: Confirms all source files are free of syntax/compilation issues.
2.  **`coverage run`**: Executes all unit tests.
3.  **`coverage report`**: Ensures total code coverage is at or above **`60%`**.
4.  **`pip-audit`**: Checks python requirements packages for security CVE disclosures.
