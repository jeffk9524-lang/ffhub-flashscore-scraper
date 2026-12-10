
FROM python:3.13-slim

WORKDIR /app

COPY . .

RUN pip install --no-cache-dir . && \
    python -m playwright install --with-deps chromium

CMD ["python", "api.py"]

