import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


class JobStore:
    """Small SQLite-backed job store that survives API restarts."""

    _JSON_FIELDS = {"logs", "features", "outputs", "metadata"}
    _UPDATABLE_FIELDS = {
        "status",
        "logs",
        "features",
        "cad_code",
        "outputs",
        "metadata",
        "error",
    }

    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._initialize()

    @staticmethod
    def _timestamp() -> str:
        return datetime.now(timezone.utc).isoformat()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    @contextmanager
    def _transaction(self):
        """Commit and close every SQLite connection, including on Windows."""
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._lock, self._transaction() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    original_filename TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    status TEXT NOT NULL,
                    logs TEXT NOT NULL,
                    features TEXT NOT NULL,
                    cad_code TEXT NOT NULL,
                    outputs TEXT NOT NULL,
                    metadata TEXT NOT NULL,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_jobs_status_updated_at ON jobs(status, updated_at DESC)"
            )

    @classmethod
    def _encode_value(cls, field: str, value: Any) -> Any:
        if field in cls._JSON_FIELDS:
            return json.dumps(value)
        return value

    @classmethod
    def _decode_row(cls, row: sqlite3.Row) -> Dict[str, Any]:
        job = dict(row)
        for field in cls._JSON_FIELDS:
            job[field] = json.loads(job[field])
        return job

    def create_job(self, job_id: str, original_filename: str, file_path: Path) -> Dict[str, Any]:
        now = self._timestamp()
        job = {
            "id": job_id,
            "original_filename": original_filename,
            "file_path": str(file_path),
            "status": "uploaded",
            "logs": ["File uploaded successfully."],
            "features": [],
            "cad_code": "",
            "outputs": {},
            "metadata": {},
            "error": None,
            "created_at": now,
            "updated_at": now,
        }
        with self._lock, self._transaction() as connection:
            connection.execute(
                """
                INSERT INTO jobs (
                    id, original_filename, file_path, status, logs, features, cad_code,
                    outputs, metadata, error, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job["id"],
                    job["original_filename"],
                    job["file_path"],
                    job["status"],
                    self._encode_value("logs", job["logs"]),
                    self._encode_value("features", job["features"]),
                    job["cad_code"],
                    self._encode_value("outputs", job["outputs"]),
                    self._encode_value("metadata", job["metadata"]),
                    job["error"],
                    job["created_at"],
                    job["updated_at"],
                ),
            )
        return job

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._transaction() as connection:
            row = connection.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return self._decode_row(row) if row else None

    def list_jobs(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        with self._lock, self._transaction() as connection:
            rows = connection.execute(
                "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
        return [self._decode_row(row) for row in rows]

    def update_job(self, job_id: str, **fields: Any) -> Optional[Dict[str, Any]]:
        unknown_fields = set(fields) - self._UPDATABLE_FIELDS
        if unknown_fields:
            raise ValueError(f"Unsupported job fields: {', '.join(sorted(unknown_fields))}")
        if not fields:
            return self.get_job(job_id)

        fields["updated_at"] = self._timestamp()
        assignments = ", ".join(f"{field} = ?" for field in fields)
        values = [self._encode_value(field, value) for field, value in fields.items()]

        with self._lock, self._transaction() as connection:
            result = connection.execute(
                f"UPDATE jobs SET {assignments} WHERE id = ?", (*values, job_id)
            )
            if result.rowcount == 0:
                return None
        return self.get_job(job_id)

    def append_log(self, job_id: str, message: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self.get_job(job_id)
            if job is None:
                return None
            logs = [*job["logs"], message]
            return self.update_job(job_id, logs=logs)

    def mark_interrupted_jobs_failed(self) -> int:
        """Ensure jobs left running by a process crash are not reported indefinitely."""
        with self._lock, self._transaction() as connection:
            rows = connection.execute("SELECT id, logs FROM jobs WHERE status = 'processing'").fetchall()
            for row in rows:
                logs = json.loads(row["logs"])
                logs.append("Processing was interrupted by a server restart.")
                connection.execute(
                    """
                    UPDATE jobs
                    SET status = ?, error = ?, logs = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        "failed",
                        "Processing was interrupted by a server restart.",
                        json.dumps(logs),
                        self._timestamp(),
                        row["id"],
                    ),
                )
        return len(rows)
