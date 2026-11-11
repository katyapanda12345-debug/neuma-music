FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py neuma-music.html sw.js manifest.webmanifest icon.svg icon-192.png icon-512.png neuma-brand.jpg projection-soft-slate.jpg projection-soft-sand.jpg projection-soft-forest.jpg README.md ./
COPY rv1909.json.gz ./
EXPOSE 8000
CMD ["python3", "server.py"]
