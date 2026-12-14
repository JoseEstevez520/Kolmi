FROM node:22-slim AS build
WORKDIR /app
COPY frontend/vendor ./frontend/vendor
COPY frontend/src/locales ./frontend/src/locales
COPY landing ./landing
WORKDIR /app/landing
RUN npm ci && npm run build

FROM nginx:1.27-alpine
COPY deploy/landing.nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/landing/dist /usr/share/nginx/html
