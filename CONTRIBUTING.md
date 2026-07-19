# Contributing to AI CAD Engineering Design Agent

First, thank you for checking out this project and choosing to contribute!

---

## 1. Branching Strategy

Our branch strategy corresponds to GitFlow:
*   **`main`**: Production-ready code. Never commit directly to `main`.
*   **`develop`**: Integration branch for features.
*   **`feature/*`**: Dedicated branches for individual features or bugfixes.

---

## 2. Local Setup for Development

1.  Fork and clone the repository.
2.  Initialize virtual environment and install packages:
    ```bash
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt -r requirements-dev.txt
    ```
3.  Ensure your code compiles and passes local tests before writing edits:
    ```bash
    python cli.py verify
    ```

---

## 3. Pull Request Checklist

Before submitting a Pull Request:
1.  **Format and Lint**: Run formatter and lint checks.
2.  **Verify**: Run `python cli.py verify` to check that unit tests pass and code coverage is at or above **`60%`**.
3.  **Documentation**: Update relevant files in `docs/` and the main `README.md` if changing behavior or config settings.
4.  **Commits**: Use clear, semantic commit messages (e.g. `feat: add hole patterns solver` or `fix: parse asymmetric tolerance`).
