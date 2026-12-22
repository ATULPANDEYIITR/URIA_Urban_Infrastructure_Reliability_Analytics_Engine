FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src
WORKDIR /app

COPY --chown=10001:10001 . /app
USER 10001:10001

ENTRYPOINT ["python", "main.py"]
CMD ["analyze", "--input", "data/sample_dataset.json"]
