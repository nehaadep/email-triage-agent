FROM python:3.10-slim

WORKDIR /app

# Copy only requirements first for layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip setuptools wheel \
    && pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Make the package importable
ENV PYTHONPATH=/app

EXPOSE 7860

# Health check for HuggingFace Spaces
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
    CMD python -c "import httpx; httpx.get('http://localhost:7860/health').raise_for_status()" || exit 1

CMD ["uvicorn", "openenv_browser.server:app", "--host", "0.0.0.0", "--port", "7860"]
