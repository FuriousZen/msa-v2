FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY manage.py pytest.ini ./
COPY config config
COPY tests tests
COPY solar solar
COPY tools tools
COPY fixtures fixtures
COPY --chown=10001:10001 reports reports
COPY docs/snapshot.sha256 docs/snapshot.sha256
COPY api.py dashboard.py ./
RUN mkdir -p reports && chown 10001 reports
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
USER 10001
