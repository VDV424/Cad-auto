import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger("cad-automation.cad.exporters")


class CADExportError(RuntimeError):
    """Raised when a requested export cannot be created faithfully."""


class CADExporter:
    """Export genuine CadQuery solids; never substitute a misleading placeholder file."""

    _EXPORT_TYPES = {"step": "STEP", "stl": "STL"}

    @classmethod
    def export_cad(cls, shape: Any, output_base_path: Path, file_format: str) -> str:
        file_format = file_format.lower()
        if file_format not in cls._EXPORT_TYPES:
            supported = ", ".join(sorted(cls._EXPORT_TYPES))
            raise CADExportError(f"Unsupported faithful export format: {file_format}. Supported: {supported}")

        try:
            import cadquery as cq
        except ImportError as exc:
            raise CADExportError("CadQuery is required for solid exports") from exc

        output_path = Path(output_base_path).with_suffix(f".{file_format}")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            export_type = getattr(cq.exporters.ExportTypes, cls._EXPORT_TYPES[file_format])
            cq.exporters.export(shape, str(output_path), export_type)
        except Exception as exc:
            raise CADExportError(f"CadQuery could not create {file_format.upper()} output") from exc

        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise CADExportError(f"CadQuery produced an empty {file_format.upper()} output")

        logger.info("Exported %s to %s", file_format.upper(), output_path)
        return str(output_path)
