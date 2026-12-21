# Pinned generator tools, so the contract's generated code is reproducible.
FROM mikefarah/yq:4.47.2 AS yq
FROM node:22-slim
COPY --from=yq /usr/bin/yq /usr/bin/yq
RUN npm install -g @asyncapi/cli@6.3.1 quicktype@26.0.0 \
 && asyncapi config analytics --disable
WORKDIR /work
