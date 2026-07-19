# System Architecture

The **AI CAD Engineering Design Agent** platform operates as a modular, asynchronous reconstruction service.

---

## 1. Execution Pipelines

```
             ┌─────────────────────────┐
             │ 2D Drafting Print (PNG) │
             └────────────┬────────────┘
                          │
                          ▼
            [ Image Enhancement Pipeline ]
             • Bilateral filter denoise
             • Adaptive Gaussian thresholding
             • Deskewing rotate matrix
                          │
            ┌─────────────┴─────────────┐
            ▼                           ▼
  [ Primitive Extractor ]       [ OCR Text Extraction ]
  • Hough Line Transform        • PaddleOCR / Tesseract
  • Hough Circle Transform      • Annotation regex match
  • Contour Approximation       • Thread/Fillet/Chamfer
            │                           │
            └─────────────┬─────────────┘
                          │
                          ▼
             [ Orthographic 2D Aligner ]
             • Group views (front, top, side)
             • Depth alignment & bounds projection
                          │
                          ▼
               [ CadQuery Generator ]
             • Solid assembly code compiling
                          │
             ┌────────────┴────────────┐
             ▼                         ▼
      [ Solid Exporter ]       [ Desktop COM Sync ]
      • STEP / STL Export      • AutoCAD COM direct draw
```

---

## 2. Component Design

### Vision & Alignment
*   `ImagePreprocessor`: Applies morph close operations to connect broken contour lines and filters noise.
*   `BlueprintDeskewer`: Uses Hough Line Transform to check major line orientations and applies a rotation matrix to correct drawings that are skewed or rotated.
*   `OrthoAligner`: Aligns multiple projected orthographic views. Matches corresponding points to estimate extrusion depth vectors.

### Parametric CAD Generation
*   `CadQueryGenerator`: Generates pure Python scripts representing the parametric model. It creates a base bounding workpiece and subtracts cavities/holes or appends features (boss extrusions, fillets, chamfers) using CAD primitives.
*   `CADExporter`: Runs the generated Python scripts inside a safe in-memory execution loop and exports genuine solid entities (STEP/STL).
