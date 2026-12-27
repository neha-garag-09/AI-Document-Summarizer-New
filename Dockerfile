FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HF_HOME=/cache/huggingface

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip

# Install compatible CPU-only PyTorch
RUN pip install --no-cache-dir torch==2.5.1 \
    --index-url https://download.pytorch.org/whl/cpu

# Install remaining dependencies
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /cache/huggingface

EXPOSE 5000

CMD ["python", "app.py"]