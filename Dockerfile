# syntax=docker/dockerfile:1
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 URBANPULSE_DATA_DIR=/data/processed
WORKDIR /app
COPY app/requirements.txt /tmp/runtime-requirements.txt
RUN python -m pip install --no-cache-dir -r /tmp/runtime-requirements.txt \
    && groupadd --gid 10001 urbanpulse \
    && useradd --uid 10001 --gid 10001 --create-home urbanpulse \
    && mkdir -p /data/processed && chown urbanpulse:urbanpulse /data/processed
COPY --chown=urbanpulse:urbanpulse app/ app/
COPY --chown=urbanpulse:urbanpulse src/ src/
COPY --chown=urbanpulse:urbanpulse docs/ docs/
COPY --chown=urbanpulse:urbanpulse .streamlit/ .streamlit/
USER urbanpulse
EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
 CMD python -c "import urllib.request; assert urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health',timeout=3).status == 200" || exit 1
CMD ["python","-m","streamlit","run","app/main.py","--server.address=0.0.0.0","--server.port=8501","--server.headless=true"]
