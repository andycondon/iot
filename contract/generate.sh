#!/bin/sh
# Validate the contract and regenerate every language's payload types.
# Runs the pinned tools in a container, so only Docker is needed.
set -eu
cd "$(dirname "$0")"
docker build -q -t iot-contract-tools tools >/dev/null
run() { docker run --rm -v "$PWD":/work iot-contract-tools "$@"; }

run asyncapi validate asyncapi.yaml

# Modelina, through the AsyncAPI CLI: Go from the AsyncAPI document.
rm -rf gen/go-modelina && mkdir -p gen/go-modelina
run asyncapi generate models golang asyncapi.yaml -o gen/go-modelina --packageName contract --goIncludeTags --goIncludeComments --no-interactive

# quicktype: Go and C from the JSON Schema the document points to.
types="Command LightState DeviceAvailability ButtonPress"
srcs=""; for t in $types; do srcs="$srcs --src payloads.schema.json#/definitions/$t"; done
mkdir -p gen/go-quicktype gen/c-quicktype
run quicktype -s schema $srcs -l go --package contract --just-types-and-package -o gen/go-quicktype/payloads.go
run quicktype -s schema $srcs -l cjson -o gen/c-quicktype/payloads.h
