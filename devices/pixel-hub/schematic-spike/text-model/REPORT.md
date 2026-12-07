# Text-model approach: report

Circuit described in YAML (`clean.yaml`, 57 lines), a Go program (`main.go model.go record.go check.go kicad.go`, ~690 lines, yaml.v3 only) reads it, checks it, and emits `.kicad_sch` + `.kicad_pro`. Binary and caches live in the scratchpad, not here. Variants: `clean.yaml`, `faults.yaml`, `incomplete.yaml`, `moved.yaml` (the last three derived from clean by perl one-liners). Generated outputs are in `out/<variant>/` (with `erc.rpt`).

Commands: `tm check X.yaml`, `tm emit X.yaml out/X`, `tm verify X.yaml out/X/X.kicad_sch` (exports the netlist with `kicad-cli sch export netlist` and compares every net with the text), `kicad-cli sch erc --severity-all --format report`.

## Output
- All four variants emit and `kicad-cli sch erc` runs (exit 0) on each. Not opened in the KiCad app (GUI forbidden), so "opens in the app" is unchecked.
- Netlist round trip, run on every variant:
  - clean: `21 nets in text, 21 named nets in netlist, 0 differences`
  - faults: `21 nets ... 0 differences`; incomplete: `5 nets ... 0 differences`; moved: `21 nets ... 0 differences`
  - So the emitted drawing is wired exactly as the text says (labels on pin ends, no wires).
- ERC totals: clean 28, faults 32, incomplete 32, moved 28 violations. Breakdown for clean (excluding the lib warning below):
  - 25 `lib_symbol_issues`: "symbol library 'textmodel' was not found". I also emit `textmodel.kicad_sym` and `sym-lib-table`, but `kicad-cli sym upgrade` says "Unable to load library" on my file. Cause not found (parens balance; tried dropping `generator_version`, `exclude_from_sim`, `-0` coordinates). Unresolved. The schematic's embedded symbols still work, so the netlist is right; the warning is cosmetic.
  - 1 `footprint_link_issues`: `BarrelJack_Switchcraft_RAPC722X_Horizontal` does not exist in KiCad's BarrelJack library (closest are `BarrelJack_SwitchcraftConxall_RAPC10U_Horizontal`, `BarrelJack_Horizontal`). Real finding: that footprint name came from the README/part, not KiCad.
  - 2 `power_pin_not_driven`: A1.39 VSYS and Q1 drain. ERC cannot see through the series diode D2 and fuse F1 and wants a PWR_FLAG. Not added.
- Layout is a plain shelf of boxes on an A1 sheet, one symbol per part with all pins on the left and a label per pin. It is machine-readable, not a pleasing drawing. No SVG/PDF export attempted, so I have not looked at it.

## Effort
- About 1.5 hours wall-clock (estimate, no timer kept), roughly 50 tool rounds, one context compaction.
- Attempts: emitter worked first time for ERC-opens; fixes were yaml.v3 duplicate-key panic, netlist regexes (kicad netlist is multi-line, my first regex read 0 nets), ERC noise (no_connect flags for gpio/module pins, passive Q1 pins), library file never fixed.
- Learned: KiCad 10 s-expression (version 20260306) schematic format; embedded `lib_symbols`; local labels connect pins without wires; netlist export is the cheap truth check.

## Moved net (PORT1_IN from A1.1 to A1.6)
- Text diff: 2 lines changed (1 rename of the `name:` line plus the one real change):
  `-  PORT1_IN: [A1.1, U1.2, R2.1]` / `+  PORT1_IN: [A1.6, U1.2, R2.1]` (`git diff --no-index --stat clean.yaml moved.yaml`: 2 insertions, 2 deletions, of which 1 is `name:`).
- `.kicad_sch` diff: 29 insertions, 29 deletions, but 27 pairs are the project name and root uuid (they derive from the file name; a fixed project name would remove them). The real change is 2 lines each way: the `PORT1_IN` label moves from pin A1.1 (y 53.34) to A1.6 (y 66.04) and a `no_connect` flag swaps places. The drawing shows the move (label at the new pin), verified in the diff, not visually.
- `tm verify` on moved: 0 differences, so the netlist agrees.
- Check on moved: 0 errors (A1.6 is a gpio, A1.1 becomes no-connect automatically). Did not detect any problem because none exists; the net move is legal.

## Checks per variant (`tm check`)
Implemented: every pin accounted for (on a net or listed `nc`; unlisted gpio/module pins ignored), net has a driver and a load (series parts D/F join sides; shunt parts ignored; `static` waiver for GATE pulldown; `external` waiver for sources not yet added), power pins connected, unused inputs held at a level (reported as "floating, not held at a level"), decoupling cap across an IC's VCC and GND, footprint vs record package.

| Variant | `tm check` result |
|---|---|
| clean | `0 errors`, 4 notes (no records, J1 footprint not checkable, U1 footprint matches D) |
| faults | `5 errors`, listed below |
| incomplete | `14 errors`, listed below |
| moved | `0 errors` |

faults (injected: U1.13 and U1.14 removed from nets, A1.2 removed from PORT2_IN, U1 footprint SOT-23-5):
```
ERROR U1           footprint Package_TO_SOT_SMD:SOT-23-5 is not any package of record part_1035qe (D=..., PW=..., ...)
ERROR U1.13 (4OE)  input unconnected and not marked no-connect: floating, not held at a level
ERROR U1.14 (VCC)  power pin unconnected
ERROR PORT2_IN     net has no driver (passives do not drive)
ERROR U1           decoupling not checkable: supply or ground pin has no net
5 errors
```
All four injected faults were caught, each by part and pin or net. ERC on faults caught fewer: `pin_not_connected` x2, `pin_not_driven` x1, `power_pin_not_driven` x3, but not the wrong footprint.

incomplete (only A1, U1, C2, R2, R6, J2; `external: [+5V, GND]`):
```
ERROR A1.3/A1.38 (GND), A1.39 (VSYS)  power pin unconnected
ERROR R2.2 (2)     pin unconnected and not marked no-connect
ERROR U1.1,4,5,9,10,12,13  input unconnected ... floating
ERROR U1.6, U1.8, U1.11    pin unconnected and not marked no-connect
14 errors
```
It does not demand missing parts: no complaints about R3, J3, Q1 etc., no net "has no load" for external sources, and decoupling passes using C2. It does report every pin of the parts that are present as unaccounted for, which is the intended "incomplete" signal. ERC on incomplete: 14 `pin_not_connected`, 7 `pin_not_driven`, 5 `power_pin_not_driven`, so ERC agrees but with different wording and lacks "floating input" vs "plain pin" distinction.

## Part data
- Pin names and package lists come from `ai-workspace/graph/part/*.md` (read-only): `part_1035qe` (U1) pin table and 8 packages, `part_53jsha` (J1), `part_nr1jjd` is not used (A1 in the README is the Pico module, hand-listed in YAML).
- A pin name in the text that disagrees with the record is an ERROR (implemented; not exercised by a dedicated variant, so unproven in a run).
- Footprint check: U1's footprint is chosen in the text (`SOIC-14`) and the record's package D (SOIC, 14) must match; the faults variant proves a mismatch is reported.
- J1: record has no numbered pins and no packages, reported as NOTE ("not checkable"), not an error.

## A part with no record
Fuse F1 and 22 other parts: one NOTE line `no part record` listing them, separate from pin errors. Confirmed in the clean output above.

## The quad's several packages
The text picks the footprint; the check passes only if it maps to one of the record's eight packages (D, DB, DGV, N, NS, PW, RGY, BQA, via a hand-written kind-to-KiCad-prefix table). The choice itself is not reported as missing; the text just has to make it. The table is mine and unverified against the real KiCad library for all eight.

## What it learned
Nothing that changes requirements. One BOM finding: the J1 footprint name `BarrelJack_Switchcraft_RAPC722X_Horizontal` does not exist in KiCad 10's library. Also a model finding: Q1 (pins as three drains) needed passive typing to stop ERC `pin_to_pin` errors.

## Source of truth
The YAML is the source. `tm emit` rewrites the whole `.kicad_sch`, `.kicad_pro`, `.kicad_sym` and `sym-lib-table`, so any edit made in the KiCad app (moved symbols, added wires, annotations) is overwritten the next time it is emitted. There is no import back.

## Not done
- KiCad app open, SVG/PDF render, visual check of layout.
- Added-part variant (README item 5 applies to direct edit and MCP, not this approach).
- Library `textmodel.kicad_sym` never loads, so 25 lib warnings remain.
- PWR_FLAG for the two power_pin_not_driven ERC findings.
- A dedicated "record pin name mismatch" test run.
- Real part for A1 (RP2350 `part_nr1jjd` not used; pins typed by hand).
- Kind-to-footprint table not checked against KiCad's footprint libraries.
