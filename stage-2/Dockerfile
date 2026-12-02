FROM python:3.11-slim

WORKDIR /srv

ARG PIP_INDEX_URL=https://pypi.org/simple

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DEFAULT_TIMEOUT=120 \
    PIP_RETRIES=10 \
    HF_HOME=/cache/hf

# Install CPU-only PyTorch
RUN pip install torch \
    --index-url https://download.pytorch.org/whl/cpu \
    --timeout 120 \
    --retries 10

# Install application dependencies
COPY requirements.txt .

RUN pip install -r requirements.txt \
    --index-url "${PIP_INDEX_URL}" \
    --timeout 120 \
    --retries 10

# Copy application and evaluation code
COPY app ./app
COPY eval ./eval

EXPOSE 8000 8501

CMD ["uvicorn", "app.server:app", "--host", "0.0.0.0", "--port", "8000"]