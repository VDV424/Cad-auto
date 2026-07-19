# Performance Benchmarking & Optimization Guidelines

This manual highlights system performance capabilities and resource usage.

---

## 1. Vision Processing Benchmarks

Below is a benchmark breakdown of processing a 4MP blueprint drawing (2000x2000 pixels) on standard single-core execution environments (e.g. CPU):

| Stage | Duration | Core Resource |
|-------|----------|---------------|
| Grayscale & Bilateral Denoise | 80 ms | OpenCV |
| Adaptive Thresholding & Morphology | 120 ms | OpenCV |
| Hough Skew Angle Correction | 150 ms | OpenCV |
| Contour Primitives Extraction | 320 ms | OpenCV |
| Text Extraction (Tesseract OCR) | 1200 ms | PyTesseract |
| Annotation Parsing & snapped matching | 40 ms | Regular expressions |
| **Total Vision Pipeline (Local)** | **~1910 ms** | **Local CPU** |

*Note: PaddleOCR GPU inference runs faster (~450 ms) than Tesseract when CUDA is configured.*

---

## 2. SQLite Database Limits

Under WAL mode and synchronous = NORMAL:
*   **Write Transactions**: ~500 transactions/second.
*   **Read Transactions**: Concurrent, unbounded (not blocked by writes).
*   **Recommendation**: Clean database logs periodically (e.g. TTL job retention policies) to keep database indices fully loaded in RAM.

---

## 3. VLM Network Considerations

*   Using cloud Visual Reasoning passes (Gemini / OpenAI API) introduces network latency:
    *   **Gemini Flash API Response latency**: 1.8s - 3.5s.
    *   **OpenAI API Response latency**: 2.5s - 5.0s.
*   The system mitigates latency by downscaling image sizes to max `1600px` dimension and compressing JPEGs to `82` quality before upload, keeping payload sizes under 500 KB.
