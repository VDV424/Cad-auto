FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /workspace

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-core.txt ./
RUN python -m pip install --upgrade pip && python -m pip install -r requirements.txt

RUN groupadd --system cadagent && useradd --system --gid cadagent --create-home cadagent
COPY --chown=cadagent:cadagent . .
RUN mkdir -p /workspace/data/uploads /workspace/data/outputs /workspace/data/cache \
    && chown -R cadagent:cadagent /workspace/data

USER cadagent
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/api/health', timeout=3)"

ENTRYPOINT ["python", "cli.py"]
CMD ["serve", "--host", "0.0.0.0", "--port", "8000"]
