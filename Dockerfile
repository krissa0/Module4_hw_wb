FROM python:3.13-slim

WORKDIR /app

COPY . /app

RUN mkdir -p /app/storage

CMD ["python", "main.py"]
