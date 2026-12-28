# The image for the tests. See compose.test.yaml.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /radio-pi

COPY requirements.txt .
COPY tests/requirements.txt tests/
# Playwright's own Node.js needs libatomic1, which the slim image lacks.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libatomic1 \
    && pip install --no-cache-dir -r requirements.txt -r tests/requirements.txt \
    && playwright install --with-deps --only-shell chromium \
    && rm -rf /var/lib/apt/lists/*

COPY app ./app
COPY tests ./tests

ENTRYPOINT ["pytest", "-p", "no:cacheprovider", "tests"]
