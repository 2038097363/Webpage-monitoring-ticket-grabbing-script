FROM python:3.12-bookworm

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt /app/requirements.txt

RUN pip install --no-cache-dir -r /app/requirements.txt \
    && python -m playwright install --with-deps chromium

COPY . /app

RUN mkdir -p /app/logs /app/data/browser_profile /app/data/storage /app/data/runtime

CMD ["python", "main.py", "--config", "config/app.docker.yaml"]
