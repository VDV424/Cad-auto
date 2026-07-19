import click
import uvicorn
import sys
import shutil
import uuid
from pathlib import Path

# Add app to path to run directly if needed
sys.path.insert(0, str(Path(__file__).resolve().parent))

@click.group()
def main():
    """AI CAD Engineering Design Agent Command Line Interface."""
    pass

@main.command()
@click.option("--host", default="127.0.0.1", help="Binding host.")
@click.option("--port", default=8000, help="Binding port.")
@click.option("--reload", is_flag=True, default=False, help="Enable auto-reload on code change.")
def serve(host, port, reload):
    """Start the FastAPI backend server and serve the Web UI."""
    click.echo(f"Starting server on {host}:{port}...")
    uvicorn.run("app.main:app", host=host, port=port, reload=reload)

@main.command()
@click.argument("drawing_path", type=click.Path(exists=True))
@click.option("--output", "-o", default=None, help="Output path (e.g. output.step). If omitted, saves to data/outputs/")
@click.option("--format", "-f", default="step", help="Desired output format: step, iges, stl, dxf, dwg, obj, fbx, fcstd, py")
def process(drawing_path, output, format):
    """Process a drawing/blueprint headless and export to CAD."""
    click.echo(f"Processing drawing: {drawing_path}")

    from app.config import settings
    from app.services.pipeline import process_job
    from app.storage import JobStore
    
    drawing_file = Path(drawing_path)
    output_format = format.lower()
    store = JobStore(settings.DATABASE_PATH)
    job_id = str(uuid.uuid4())
    store.create_job(job_id, drawing_file.name, drawing_file)
    store.update_job(job_id, status="processing")
    store.append_log(job_id, "Started headless CAD reconstruction pipeline.")

    process_job(job_id, store, enable_vlm=False)
    job = store.get_job(job_id)
    if not job or job["status"] != "completed":
        error = job["error"] if job else "job could not be created"
        raise click.ClickException(f"CAD reconstruction failed: {error}")

    source_path = Path(job["outputs"].get(output_format, job["outputs"]["py"]))
    if output:
        out_path = Path(output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, out_path)
    else:
        out_path = source_path

    if source_path.suffix.lstrip(".") != output_format:
        click.echo(
            click.style(
                f"{output_format.upper()} is unavailable in this environment; generated CadQuery script instead.",
                fg="yellow",
            )
        )
    click.echo(click.style(f"Success! Generated file saved to: {out_path}", fg="green"))

@main.command()
def info():
    """Display environment diagnostics and device statuses."""
    click.echo("=== AI CAD Engineering Platform Environment Info ===")
    click.echo(f"Python Version: {sys.version}")
    click.echo(f"OS: {sys.platform}")
    
    try:
        import cv2
        click.echo(f"OpenCV: {cv2.__version__}")
    except ImportError:
        click.echo("OpenCV: NOT INSTALLED")
        
    try:
        import cadquery as cq
        click.echo(f"CadQuery: {cq.__version__}")
    except ImportError:
        click.echo("CadQuery: NOT INSTALLED")
        
    try:
        import paddleocr
        click.echo("PaddleOCR: INSTALLED")
    except ImportError:
        click.echo("PaddleOCR: NOT INSTALLED")

@main.command()
@click.option("--fail-under", default=60, help="Fail if coverage is below this threshold.")
def verify(fail_under):
    """Run full local verification: compile, test, coverage, and security audit."""
    import subprocess
    import sys

    click.echo(click.style("=== Starting Local Verification Pipeline ===", fg="cyan", bold=True))

    # 1. Compilation
    click.echo("\n1. Running compilation check...")
    compile_res = subprocess.run(
        [sys.executable, "-m", "compileall", "-q", "app", "plugins", "cli.py"],
        capture_output=True,
        text=True
    )
    if compile_res.returncode != 0:
        click.echo(click.style("Compilation check failed:", fg="red"))
        click.echo(compile_res.stderr)
        sys.exit(compile_res.returncode)
    click.echo(click.style("[SUCCESS] Compilation check passed.", fg="green"))

    # 2. Unit Tests with coverage
    click.echo("\n2. Running unit tests with coverage...")
    test_res = subprocess.run(
        [sys.executable, "-m", "coverage", "run", "-m", "unittest", "discover", "-s", "tests", "-v"],
        capture_output=False
    )
    if test_res.returncode != 0:
        click.echo(click.style("Unit tests failed.", fg="red"))
        sys.exit(test_res.returncode)
    click.echo(click.style("[SUCCESS] All unit tests passed.", fg="green"))

    # 3. Coverage report
    click.echo(f"\n3. Running coverage report (fail-under={fail_under}%)...")
    cov_res = subprocess.run(
        [sys.executable, "-m", "coverage", "report", f"--fail-under={fail_under}"],
        capture_output=False
    )
    if cov_res.returncode != 0:
        click.echo(click.style("Coverage threshold check failed.", fg="red"))
        sys.exit(cov_res.returncode)
    click.echo(click.style("[SUCCESS] Coverage threshold met.", fg="green"))

    # 4. Dependency Security Audit
    click.echo("\n4. Running dependency security audit (pip-audit)...")
    audit_res = subprocess.run(
        [sys.executable, "-m", "pip_audit", "-r", "requirements-core.txt"],
        capture_output=False
    )
    if audit_res.returncode != 0:
        click.echo(click.style("Security audit failed. Vulnerable dependencies detected.", fg="red"))
        sys.exit(audit_res.returncode)
    click.echo(click.style("[SUCCESS] Security audit passed. No known vulnerabilities found.", fg="green"))

    click.echo(click.style("\n=== [SUCCESS] All verification checks passed! ===", fg="green", bold=True))

if __name__ == "__main__":
    main()
