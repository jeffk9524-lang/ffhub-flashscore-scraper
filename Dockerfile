
FROM mcr.microsoft.com/playwright/python:v1.58.0-noble

WORKDIR /app

COPY . .

RUN pip install --no-cache-dir .

CMD ["python", "api.py"]
