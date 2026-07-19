# SQLite Storage Schema & Transactional Mechanics

The storage engine runs on **SQLite** configured in **Write-Ahead Logging (WAL)** mode. This allows concurrent readers to query logs and job statuses while a background pipeline job writes coordinates and features to the database.

---

## 1. Table Schema

```sql
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    status TEXT NOT NULL,           -- 'uploaded', 'processing', 'completed', 'failed'
    input_path TEXT NOT NULL,
    outputs TEXT NOT NULL,          -- JSON serialized dict of output files (py, step, stl)
    features TEXT NOT NULL,         -- JSON serialized feature tree coordinates
    logs TEXT NOT NULL,             -- JSON serialized pipeline execution log lines
    error TEXT,                     -- Error trace if job failed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Optimize list views and status polls
CREATE INDEX IF NOT EXISTS idx_jobs_status_updated_at 
ON jobs(status, updated_at DESC);
```

---

## 2. WAL Configuration

Upon initializing the `JobStore` database connection, the following PRAGMAs are executed:

```sql
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA foreign_keys = ON;
```

*   **WAL Mode** writes changes to a separate `-wal` file, enabling readers to access data concurrently without locking.
*   **Synchronous = NORMAL** reduces syncs to disk while keeping data safe, significantly increasing job update throughput.
*   **Locks** are managed safely via Python's `threading.Lock` inside the `JobStore` class.
