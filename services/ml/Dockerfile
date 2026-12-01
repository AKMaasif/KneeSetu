FROM python:3.12-slim

WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    WEIGHTS_PATH=/models/kl_grader.pt \
    PIP_DISABLE_PIP_VERSION_CHECK=1

COPY requirements.txt .
# CPU wheel only. CUDA builds are unnecessary for this demo service.
RUN pip install --no-cache-dir torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements.txt

COPY kneesetu_ml ./kneesetu_ml
COPY train.py .

RUN mkdir -p /models
EXPOSE 8001
CMD ["uvicorn", "kneesetu_ml.serve:app", "--host", "0.0.0.0", "--port", "8001"]
