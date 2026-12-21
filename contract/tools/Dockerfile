# Pinned generator tools, so the contract's generated code is reproducible.
FROM node:22-slim
RUN npm install -g @asyncapi/cli@6.3.1 quicktype@26.0.0 \
 && asyncapi config analytics --disable
WORKDIR /work
