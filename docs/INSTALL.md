# System Installation Guide

This document guides you through installing the system requirements for the **AI CAD Engineering Design Agent** platform.

---

## 1. Native Local Installation (Windows 10/11)

### Prerequisites
*   **Python 3.9, 3.10, or 3.11** (Note: python-version < 3.12 is required for CadQuery compatibility).
*   **Git** command line utility.
*   **Tesseract OCR** engine for Windows.

### Steps
1.  **Clone the Repository:**
    ```bash
    git clone https://github.com/your-username/your-repo-name.git
    cd your-repo-name
    ```

2.  **Initialize Virtual Environment:**
    ```bash
    python -m venv venv
    venv\Scripts\activate
    ```

3.  **Upgrade Package Installer:**
    ```bash
    python -m pip install --upgrade pip
    ```

4.  **Install Package Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

5.  **Install Tesseract OCR Engine:**
    *   Download the Windows installer from [UB Mannheim Tesseract repository](https://github.com/UB-Mannheim/tesseract/wiki).
    *   Run the installer and install it to the default directory: `C:\Program Files\Tesseract-OCR\tesseract.exe`.
    *   Add `C:\Program Files\Tesseract-OCR` to your Windows System PATH environment variables.

---

## 2. Docker Setup

If you prefer containerized deployment, the system has fully structured Docker support.

### Prerequisites
*   **Docker Desktop** (with WSL2 backend enabled).
*   **Docker Compose**.

### Steps
1.  Navigate to the repository root directory.
2.  Start the service:
    ```bash
    docker-compose up --build -d
    ```
3.  The Docker build automatically:
    *   Installs Python 3.11 slim.
    *   Installs OS-level libraries: `libgl1`, `libglib2.0-0`, `libgomp1`.
    *   Installs and configures `tesseract-ocr`.
    *   Configures a non-root system user `cadagent`.
    *   Mounts standard data volumes (`/workspace/data`) for uploads, output models, and database caches.
