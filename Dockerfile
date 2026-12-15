FROM node:24-bookworm-slim AS ui
WORKDIR /ui
RUN npm install --global pnpm@11.25.0
COPY frontend/ ./
RUN pnpm install --frozen-lockfile && pnpm build

FROM python:3.11-slim-bookworm
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY backend/runtime.txt ./
RUN pip install --no-cache-dir --only-binary=:all: -r runtime.txt
COPY backend/*.py backend/supabase-ca.crt backend/
COPY reports/*.json reports/
COPY deploy/rainfall.json deploy/
COPY deploy/crop.joblib ml/models/crop.joblib
RUN echo "1329167b40c174ff83320c3e54ed3f78d9d8728606f0d925d2cb3f4be4da01cc  ml/models/crop.joblib" | sha256sum -c - && mkdir data && chown 10001:10001 data
COPY DATASET_LICENSES.md ./
COPY licenses/ licenses/
COPY data/raw/ data/raw/
RUN python -m backend.datasets
COPY --from=ui /ui/dist frontend/dist
USER 10001:10001
CMD ["sh", "-c", "exec python -m uvicorn backend.demo:app --host 0.0.0.0 --port ${PORT:-10000}"]
