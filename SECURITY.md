# Security Policy

This document describes supported versions, responsible disclosure, and vulnerability reporting procedures.

---

## 1. Supported Versions

Security updates are actively applied to the following versions:

| Version | Supported |
|---------|-----------|
| `1.0.x` | Yes (Active) |
| `< 1.0` | No |

---

## 2. Vulnerability Reporting

If you discover a security vulnerability, please do **NOT** create a public GitHub Issue. Instead, report it responsibly:
*   Email the maintainers at **security@example.com** with details of the vulnerability, including step-by-step reproduction instructions and code impact.
*   We will acknowledge receipt within 48 hours and work on a patch within 7 days.

---

## 3. Secrets Management

*   **Never commit API Keys** (`OPENAI_API_KEY`, `GEMINI_API_KEY`) to the code repository.
*   Always configure API keys and authorization tokens inside the local `.env` file, which is listed in `.gitignore`.

---

## 4. OWASP Considerations

*   **Path Traversal Prevention**: The `/api/export` router validates and resolves output file paths against the `OUTPUT_DIR` path using the Python `relative_to` match to prevent arbitrary file read vulnerabilities.
*   **API Security Headers**: Secure headers (`X-Content-Type-Options: nosniff`, `Content-Security-Policy: frame-ancestors 'none'`) are enforced on all routes to prevent clickjacking and content-sniffing exploits.
