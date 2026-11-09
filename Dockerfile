FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py neuma-music.html sw.js manifest.webmanifest icon.svg icon-192.png icon-512.png zayin-brand.jpg README.md ./
COPY bible_data/ ./bible_data/
EXPOSE 8000
CMD ["python3", "server.py"]
