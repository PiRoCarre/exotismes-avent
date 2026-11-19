FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATA_DIR=/app/data PORT=3000
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home advent && mkdir -p /app/data && chown advent:advent /app/data
COPY --chown=advent:advent server.py wsgi.py backup.py ./
COPY --chown=advent:advent templates ./templates
COPY --chown=advent:advent static ./static
USER advent
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:3000/health',timeout=3)"
CMD ["gunicorn", "--bind", "0.0.0.0:3000", "--workers", "1", "--threads", "8", "--timeout", "45", "--access-logfile", "-", "--error-logfile", "-", "wsgi:app"]
