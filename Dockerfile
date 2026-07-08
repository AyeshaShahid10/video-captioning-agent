FROM python:3.11-slim

# ffmpeg/opencv need these system libraries to work inside a minimal image
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY main.py .

# Create the mount points the harness will bind /input and /output to
RUN mkdir -p /input /output

ENTRYPOINT ["python", "main.py"]