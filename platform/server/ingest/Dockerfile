FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY ingest.py .
RUN useradd -r -u 10001 app
USER app
CMD ["python", "-u", "ingest.py"]
