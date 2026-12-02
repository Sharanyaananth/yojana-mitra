FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Build the vector index inside the image
RUN python -m app.ingest
EXPOSE 8000
# Inside Docker, reach Ollama on your laptop with OLLAMA_URL=http://host.docker.internal:11434
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
