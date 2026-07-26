FROM oven/bun:1.3.14-alpine AS build

WORKDIR /app

COPY frontend/package.json frontend/bun.lock ./
RUN bun install --frozen-lockfile

COPY frontend ./

ARG NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_BASE_URL=$NEXT_PUBLIC_API_BASE_URL \
    NEXT_TELEMETRY_DISABLED=1

RUN bun run build

FROM gcr.io/distroless/nodejs24-debian12:nonroot AS runtime

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0

WORKDIR /app

COPY --chown=65532:65532 --from=build /app/public ./public
COPY --chown=65532:65532 --from=build /app/.next/standalone ./
COPY --chown=65532:65532 --from=build /app/.next/static ./.next/static

EXPOSE 3000

CMD ["server.js"]
