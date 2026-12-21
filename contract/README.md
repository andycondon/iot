# contract (proof of concept)

A trial of defining the IoT network's contract once, in AsyncAPI, and generating plain payload types per language. Design: ai-workspace `graph/idea/idea_sxm4sh.md` (the contract) and `graph/question/q_s36ncm.md` (how it is defined).

| File | What it is |
|---|---|
| `asyncapi.yaml` | The whole contract, AsyncAPI 3.0.0: the five topics, who sends and receives each, the MQTT bindings (retain, QoS), and the payloads and their field types as JSON Schema under `components.schemas` |
| `generate.sh` | Validates the contract and regenerates `gen/`. Needs only Docker: the tools are pinned in `tools/Dockerfile` |
| `gen/go-quicktype/` | Go, from quicktype reading the payload schemas, with round-trip tests. quicktype reads only plain JSON Schema, so `generate.sh` first copies the schemas out of `asyncapi.yaml` to JSON with `yq` |
| `gen/go-modelina/` | Go, from Modelina (AsyncAPI's generator) reading the AsyncAPI document |
| `gen/c-quicktype/` | C, from quicktype, using cJSON |
| `poc/tinygo/` | Uses the quicktype Go types on the Pico 2 W, to check they build with TinyGo |

Run `./generate.sh`, then `go test ./...`.

## What the trial showed

- **The contract fits AsyncAPI.** Topics with `{device}` and `{port}` parameters, retained flags and QoS through the MQTT binding, and the Last Will described on the availability channel. `asyncapi validate` passes; its only note is that 3.1.0 exists.
- **quicktype's Go is what we want.** Plain structs with JSON tags, pointers for `LightCommand`'s optional fields, string enums, no imports. The tests pass: a `LightCommand` keeps unsent fields nil, a `LightState` encodes every field, unknown fields are ignored.
- **It builds with TinyGo for the Pico 2 W** (TinyGo 0.45): 332 KB of flash and 30 KB of RAM with `encoding/json`, out of 4 MB and 520 KB. Not yet run on the board.
- **Modelina's Go isn't usable as is.** Without flags it has no JSON tags. With `--goIncludeTags`, enums are integers with hand-written JSON methods, and an unknown value silently becomes the first one (`"foo"` reads as `on`). Optional numbers aren't pointers, so `Brightness: 0` is dropped by `omitempty`. It skips the empty `ButtonEvent`, and the code isn't gofmt'd.
- **quicktype's C works but is heavy for a device.** It needs cJSON plus two small list and hashtable libraries, and allocates on the heap for every message. Fine on a Linux box; on a microcontroller a hand-written or smaller-library parser may be better. Not compiled here.

## Gaps

- **Generated types don't enforce the limits.** `ColorTemp: 9000` or `Color: "red"` decodes without error; the ranges and patterns live only in the schema. Each reader needs a check, either generated or a small hand-written `Validate()`.
- **Named field types are lost.** `Brightness` is `int64` and `Color` is `string` in the Go output; `Percent` and `RGB` don't survive as types. Neither do `DeviceName` and `PortName`, which are topic parameters, not payload fields.
- **quicktype's enum constants are unprefixed** (`On`, `Off`, `Online`, `Color`), so two enums sharing a value would collide.
- **Topics aren't generated.** Building and parsing `iot/{device}/port/{port}/state` is still hand-written per language.
- **The broker host in `asyncapi.yaml` is a placeholder.** The real name is config.
- **QoS values are this trial's picks:** 1 for state, commands and availability, 0 for button presses.
