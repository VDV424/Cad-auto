import io
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

import app.main as main
from app.services.pipeline import _ocr_engine
from app.storage import JobStore


def png_bytes(size=(160, 120)):
    image = Image.new("RGB", size, "white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


class TestJobStore(unittest.TestCase):
    def test_persists_and_recovers_interrupted_jobs(self):
        with tempfile.TemporaryDirectory() as directory:
            store = JobStore(Path(directory) / "jobs.sqlite3")
            store.create_job("job-1", "drawing.png", Path(directory) / "drawing.png")
            store.update_job("job-1", status="processing")

            self.assertEqual(store.mark_interrupted_jobs_failed(), 1)
            job = store.get_job("job-1")
            self.assertEqual(job["status"], "failed")
            self.assertIn("interrupted", job["error"].lower())
            self.assertIn("interrupted", job["logs"][-1].lower())


class TestAPI(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.original_store = main.job_store
        self.original_upload_dir = main.settings.UPLOAD_DIR
        self.original_output_dir = main.settings.OUTPUT_DIR
        self.original_cache_dir = main.settings.CACHE_DIR
        self.original_max_pixels = main.settings.MAX_IMAGE_PIXELS
        self.original_ocr_engine = main.settings.OCR_ENGINE

        main.settings.UPLOAD_DIR = self.root / "uploads"
        main.settings.OUTPUT_DIR = self.root / "outputs"
        main.settings.CACHE_DIR = self.root / "cache"
        main.settings.MAX_IMAGE_PIXELS = 1_000_000
        main.settings.OCR_ENGINE = "tesseract"
        for directory in (main.settings.UPLOAD_DIR, main.settings.OUTPUT_DIR, main.settings.CACHE_DIR):
            directory.mkdir(parents=True, exist_ok=True)
        main.job_store = JobStore(self.root / "jobs.sqlite3")
        _ocr_engine.cache_clear()
        self.client = TestClient(main.app)

    def tearDown(self):
        _ocr_engine.cache_clear()
        main.job_store = self.original_store
        main.settings.UPLOAD_DIR = self.original_upload_dir
        main.settings.OUTPUT_DIR = self.original_output_dir
        main.settings.CACHE_DIR = self.original_cache_dir
        main.settings.MAX_IMAGE_PIXELS = self.original_max_pixels
        main.settings.OCR_ENGINE = self.original_ocr_engine
        self.directory.cleanup()

    def test_health_has_security_headers(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["job_store"], "sqlite")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertIn("frame-ancestors 'none'", response.headers["content-security-policy"])

    def test_rejects_unsupported_and_invalid_image_uploads(self):
        text_response = self.client.post(
            "/api/upload", files={"file": ("drawing.pdf", b"not a pdf", "application/pdf")}
        )
        self.assertEqual(text_response.status_code, 400)

        invalid_image_response = self.client.post(
            "/api/upload", files={"file": ("drawing.png", b"not an image", "image/png")}
        )
        self.assertEqual(invalid_image_response.status_code, 422)

    def test_upload_generation_and_export_are_server_owned(self):
        upload = self.client.post(
            "/api/upload", files={"file": ("drawing.png", png_bytes(), "image/png")}
        )
        self.assertEqual(upload.status_code, 201)
        job_id = upload.json()["job_id"]

        generation = self.client.post(f"/api/generate/{job_id}", json={"enable_vlm": False})
        self.assertEqual(generation.status_code, 202)

        job = self.client.get(f"/api/jobs/{job_id}").json()
        self.assertEqual(job["status"], "completed")
        self.assertIn("py", job["outputs"])
        self.assertGreaterEqual(len(job["features"]), 2)

        script_export = self.client.get(f"/api/export/{job_id}/py")
        self.assertEqual(script_export.status_code, 200)
        self.assertIn("import cadquery as cq", script_export.text)

        stl_export = self.client.get(f"/api/export/{job_id}/stl")
        self.assertEqual(stl_export.status_code, 200)
        self.assertIn("solid workpiece", stl_export.text)

        unavailable_export = self.client.get(f"/api/export/{job_id}/iges")
        self.assertEqual(unavailable_export.status_code, 409)


if __name__ == "__main__":
    unittest.main()
