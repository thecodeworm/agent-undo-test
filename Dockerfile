FROM rust:1-bookworm AS rustbase
ENV CARGO_BUILD_JOBS=3 CARGO_HOME=/cargo-cache HOME=/s
RUN install -d -o 10001 -g 10001 /s /out /cargo-cache
USER 10001:10001
FROM rustbase AS doover
COPY --chown=10001:10001 doover /s
RUN cd /s && cargo fetch --locked
RUN --network=none cd /s && cargo build --offline --release --locked -p doover && cp target/release/doover /out/
FROM rustbase AS unwreck
COPY --chown=10001:10001 unwreck/code /s
RUN cd /s && cargo fetch --locked
RUN --network=none cd /s && cargo build --offline --release --locked && cp target/release/unwreck /out/
FROM rustbase AS varn
COPY --chown=10001:10001 varn /s
RUN cd /s && cargo fetch --locked
RUN --network=none cd /s && cargo build --offline --release --locked && cp target/release/varn /out/
FROM rustbase AS unf
COPY --chown=10001:10001 unf /s
RUN cd /s && cargo fetch --locked
RUN --network=none cd /s && cargo build --offline --release --locked --bin unf && cp target/release/unf /out/
FROM golang:1.27-bookworm AS bashback
ENV HOME=/s GOCACHE=/s/.go-cache
RUN install -d -o 10001 -g 10001 /s /out
USER 10001:10001
COPY --chown=10001:10001 bashback /s
RUN --network=none cd /s && CGO_ENABLED=0 go build -o /out/bashback ./cmd/bashback
FROM node:24-bookworm-slim AS takeback
RUN install -d -o node -g node /s
USER node
COPY --chown=node:node takeback /s
RUN cd /s && npm ci --ignore-scripts
RUN --network=none cd /s && ./node_modules/.bin/tsc
FROM node:24-bookworm
COPY --from=doover /out/ /usr/local/bin/
COPY --from=unwreck /out/ /usr/local/bin/
COPY --from=varn /out/ /usr/local/bin/
COPY --from=unf /out/ /usr/local/bin/
COPY --from=bashback /out/ /usr/local/bin/
COPY --from=takeback /s /opt/takeback
COPY agentundo /opt/agentundo
COPY turnback /opt/turnback
COPY undoturn /opt/undoturn
COPY coding-agent-undo /opt/cau
COPY homebound /opt/homebound
RUN ln -s /opt/takeback/dist/cli.js /usr/local/bin/takeback && ln -s /opt/agentundo/bin/agentundo.mjs /usr/local/bin/agentundo && ln -s /opt/undoturn/bin/undoturn.mjs /usr/local/bin/undoturn && ln -s /opt/homebound/bin/homebound /usr/local/bin/homebound && chmod +x /opt/takeback/dist/cli.js /opt/agentundo/bin/agentundo.mjs /opt/undoturn/bin/undoturn.mjs \
 && printf '#!/bin/sh\nPYTHONPATH=/opt/cau/src exec python3 -m coding_agent_undo.cli "$@"\n' > /usr/local/bin/coding-agent-undo && chmod +x /usr/local/bin/coding-agent-undo
RUN useradd -m dev
USER dev
