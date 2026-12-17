# The video worker (`python -m app.video.worker`): renders the lesson videos an admin queued.
# Build from the repository root (it needs video/ and backend/):
#   docker compose --profile video build video-worker
# It is separate from the API on purpose: a render needs a browser, FFmpeg and a voice, and far
# more memory than the API's 384 MB. NOT YET BUILT in CI or by the author (no Docker where it
# was written): treat the first build as the test.

# 1. The page HyperFrames captures: the real OpenUI renderer over elastic-ui.
FROM node:22-bookworm-slim AS page
WORKDIR /repo
COPY frontend/vendor ./frontend/vendor
COPY video ./video
WORKDIR /repo/video
RUN npm ci --no-audit --no-fund && npm run build

# 2. The worker: Python, Node (for HyperFrames and the layout check), FFmpeg, Chrome, a voice.
FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DO_NOT_TRACK=1
RUN apt-get update && apt-get install -y --no-install-recommends \
      ffmpeg curl ca-certificates fonts-liberation libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 \
      libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libasound2 \
      libpango-1.0-0 libcairo2 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=node:22-bookworm-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:22-bookworm-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

WORKDIR /app
RUN groupadd --system app && useradd --system --gid app --create-home app
COPY backend/requirements.txt backend/requirements-video.txt ./
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt -r requirements-video.txt
COPY backend/app ./app
COPY backend/scripts ./scripts
COPY --from=page /repo/video/dist ./video/dist
COPY video/scripts/measure.mjs ./video/scripts/measure.mjs
COPY video/package.json video/package-lock.json ./video/
RUN cd video && npm ci --omit=dev --ignore-scripts --no-audit --no-fund && npm i --no-save puppeteer-core \
    && npm install -g hyperframes@0.10.46
USER app
# Chrome for HyperFrames and the layout check, downloaded once into the image.
RUN hyperframes browser ensure
ENV VIDEO_DIST=/app/video/dist VIDEO_MEASURE=/app/video/scripts/measure.mjs HYPERFRAMES=hyperframes
CMD ["python", "-m", "app.video.worker"]
