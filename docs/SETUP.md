# System Configuration & Setup Guide

The **AI CAD Engineering Design Agent** platform exposes a variety of configurable variables through its Pydantic Settings layer. These settings are read automatically from the `.env` file in the project root.

---

## 1. Core Service Configurations

| Environment Variable | Default Value | Description |
|----------------------|---------------|-------------|
| `HOST` | `127.0.0.1` | Binding IP address for the FastAPI backend server. Use `0.0.0.0` inside containers. |
| `PORT` | `8000` | Listening port for HTTP and WebSocket connections. |
| `DEBUG` | `False` | Enables development auto-reload, verbose error tracing, and debug logs. |
| `MAX_UPLOAD_SIZE_MB`| `25` | Hard limit on blueprint image upload file sizes. |
| `MAX_IMAGE_PIXELS` | `20000000` | Upper limit on drawing image pixel resolutions to prevent server OOM. |
| `MAX_CONCURRENT_JOBS`| `1` | Semaphores controlling the number of parallel reconstruction tasks. |
| `RATE_LIMIT_REQUESTS_PER_MINUTE` | `60` | Bounded rate-limiting ceiling per IP client. |
| `DATABASE_PATH` | `data/cache/jobs.sqlite3` | SQLite transactional database destination. |

---

## 2. OCR & CAD Engine Settings

*   **`OCR_ENGINE`** (Default: `paddleocr`): Supported choices: `paddleocr`, `tesseract`. Tells the vision pipeline which extraction model is preferred.
*   **`TESSERACT_CMD`** (Default: Windows path): Path to the Tesseract executable (e.g. `C:\Program Files\Tesseract-OCR\tesseract.exe` on Windows or `tesseract` on Linux).

---

## 3. Cloud Vision-Language Model (VLM) Configurations

If you enable cloud reasoning passes, configure one of the following API keys:
*   **`OPENAI_API_KEY`**: OpenAI developers access token.
*   **`GEMINI_API_KEY`**: Google AI developers access token.
*   **`OPENAI_MODEL`** (Default: `gpt-5.4-mini`): Target model name.
*   **`VLM_MAX_IMAGE_DIMENSION`** (Default: `1600`): Max width/height to resize blueprints before uploading to cloud to save API cost.
*   **`VLM_JPEG_QUALITY`** (Default: `82`): Compression level for uploaded JPEG images.
*   **`VLM_REQUEST_TIMEOUT_SECONDS`** (Default: `45`): Connection and read timeout limits for cloud requests.
