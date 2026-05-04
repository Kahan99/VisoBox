FROM python:3.10-slim

# libgl1 and friends are needed by MediaPipe's C++ runtime — it tries to open
# display libraries at import time even in a headless environment.
# libglib2.0-0 is pulled in by libgl1 but listing it explicitly avoids surprises.
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxcb1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements before the app code so Docker can cache this layer.
# Re-running pip install only happens when requirements.txt actually changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Everything else — app code changes won't bust the pip-install cache layer above.
COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
