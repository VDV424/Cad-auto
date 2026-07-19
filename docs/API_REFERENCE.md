# REST API & WebSocket Protocols Specification

The API is served by **FastAPI** and is documented interactively at `/docs`.

---

## 1. REST Endpoints

### 1. Upload Blueprint
*   **Method:** `POST`
*   **Path:** `/api/upload`
*   **Form Data:**
    *   `file`: Binary file (PNG, JPEG up to 25 MB)
*   **Response (201 Created):**
    ```json
    {
      "job_id": "ab99aafa-eb99-44d7-b7c5-906e44009b32",
      "filename": "blueprint.png",
      "status": "uploaded"
    }
    ```

### 2. Generate CAD Model
*   **Method:** `POST`
*   **Path:** `/api/generate/{job_id}`
*   **Request Body (JSON):**
    ```json
    {
      "enable_vlm": false
    }
    ```
*   **Response (202 Accepted):**
    ```json
    {
      "job_id": "ab99aafa-eb99-44d7-b7c5-906e44009b32",
      "status": "processing",
      "enable_vlm": false
    }
    ```

### 3. Get Job Details
*   **Method:** `GET`
*   **Path:** `/api/jobs/{job_id}`
*   **Response (200 OK):**
    ```json
    {
      "id": "ab99aafa-eb99-44d7-b7c5-906e44009b32",
      "filename": "blueprint.png",
      "status": "completed",
      "outputs": {
        "py": "data/outputs/ab99aafa-eb99-44d7-b7c5-906e44009b32.py"
      },
      "features": [],
      "logs": [],
      "error": null
    }
    ```

### 4. Export Generated Files
*   **Method:** `GET`
*   **Path:** `/api/export/{job_id}/{format}`
*   **Path Parameters:**
    *   `format`: `py`, `step`, `stl`
*   **Response (200 OK):** Returns binary stream download of the selected CAD model.

---

## 2. WebSocket Messaging

### Endpoint: `/ws/chat`
Establishes user assistant terminal streaming.
*   **Client Message:**
    ```json
    {
      "message": "Report status",
      "job_id": "ab99aafa-eb99-44d7-b7c5-906e44009b32"
    }
    ```
*   **Server Response:**
    ```json
    {
      "type": "chat",
      "sender": "assistant",
      "message": "Job status: completed. Extruded workpiece to 35.0 mm.",
      "job_id": "ab99aafa-eb99-44d7-b7c5-906e44009b32"
    }
    ```
