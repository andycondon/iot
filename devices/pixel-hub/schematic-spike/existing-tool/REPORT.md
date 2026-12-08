# Existing-tool approach: SKiDL 3.0.0 (tried), circuit-synth 0.12.1 (tried, failed)

Date 2026-12-07, KiCad 10.0.8, Python 3.12 venv in the scratchpad. Files here: `hub.py` (the circuit, the 4 variants, and my extra checks), `run.sh` (seed-retry runner), `verify.py` (net comparison against the README net table), `lib/pixel_hub.kicad_sym` (hand-made FDS6679AZ symbol), `output/<variant>/` (generated `.kicad_sch`, SKiDL `.net`, SKiDL ERC `hub.erc`, KiCad ERC `erc.rpt`, run log), `output/clean/hub_clean.svg`, `circuit-synth-attempt/`.

## 1. Survey

| Tool | What it does | Language / licence | Status (PyPI/web, Dec 2026) | Writes `.kicad_sch` KiCad 10 opens? | ERC-like checks | Tried? |
| --- | --- | --- | --- | --- | --- | --- |
| SKiDL | Circuit as Python; netlist; since 2.x/3.0 also `generate_schematic()` (auto place and route) | Python / MIT | 3.0.0 released 2026-10-16; changelog says KiCad 10 support | Yes (`generator "skidl"`, version 20250114); `kicad-cli sch erc` and netlist export run on it | Own `ERC()`: unconnected pins, power pins not driven, drive conflicts, by pin type | **Tried** |
| circuit-synth | Python circuit to a KiCad project (sch, pcb, net); built on SKiDL ideas and kicad-sch-api | Python / MIT | 0.12.1, 2026-01-09 | Yes, a file is written and opens in `kicad-cli`, but see section 8: wrong netlist for the multi-unit quad | none of its own found | **Tried** (one attempt, failed) |
| kicad-sch-api | Low-level read/modify/write of `.kicad_sch` with format preservation (place symbols, wires, labels) | Python / MIT | 0.5.6, 2025-11-19 (about 12 months old) | Yes in principle | No (it is an editor, not a checker) | Not tried: it is a file-editing API, the same idea as the `direct-edit/` approach; it has no net-level "connect these pins" |
| atopile | Own declarative language (`.ato`), builds KiCad PCB layout and netlist; schematic is not the output | ato / MIT | 0.15.9, 2026-09-12 | Not as a schematic: output is `.kicad_pcb` plus netlist; I found no `.kicad_sch` output | Own design checks (units, tolerances) | Not tried: no schematic output, and it needs a new language plus its own part library |
| tscircuit | React/TSX circuits; exports KiCad library, and a `kicad_pcb` project export | TypeScript / MIT | Very active (npm 0.0.2646+); a user-reported issue says the PCB export drops copper pours | Library export (symbols, footprints), PCB; no `.kicad_sch` found | Some DRC | Not tried: no schematic output found, Node toolchain |
| kicad-python / kipy (KiCad IPC API) | Drives a running KiCad 9/10 over IPC | Python / MIT | 0.9.3, 2026-12-01 | Targets the PCB editor; schematic API was not available as far as I found | n/a | Not tried: needs the running GUI, which the brief forbids |
| JITX | Python-like design language, solver, PCB generation; KiCad import/export | Proprietary; free tier needs CERN OHL designs | Commercial | Exports to KiCad, no evidence of `.kicad_sch` | Own rule checking | Not tried: proprietary, cloud/licence |
| circuit-weaver 0.38.0 | YAML spec to real `.kicad_sch` plus validation and BOM | Python | 2026-11-26 | Claims yes | Validation | Not tried: found late, a good candidate for a follow-up |
| CircuitDK 0.1.5 | Python intent with KiCad keeping layout (reconciliation), targets KiCad 10 | Python | 2026-10-28 | Claims yes | Unknown | Not tried: found late, 0.1.x; its reconcile idea answers the "edits in the KiCad app" question and is worth a follow-up |

Sources: PyPI JSON for versions and dates; the web search results for SKiDL, circuit-synth, CircuitDK, circuit-weaver, tscircuit docs and JITX free-tier docs. I did not verify claims for the not-tried tools beyond that.

## 2. Effort log

About 10 minutes wall clock by the system clock (08:17 to 08:26), roughly 45 tool calls, about 8 edit-run cycles on hub.py. Install: one `uv pip install` for skidl, kicad-sch-api and circuit-synth, worked first time. Things I had to learn, in order:
1. SKiDL needs `KICAD_SYMBOL_DIR` (and the versioned variants such as `KICAD10_SYMBOL_DIR`) set before `import skidl`, or it says "Can't open file: MCU_Module". It warns about a missing `fp-lib-table` but footprints are plain strings, so that did not matter.
2. KiCad's libraries have no 8-pin P-MOSFET symbol with pins S S S G D D D D (Q1). An inline `Part(pins=[...])` works for the netlist but `generate_schematic()` crashes (`AttributeError`, no pin x/y). I had to write a small `.kicad_sym` (`lib/pixel_hub.kicad_sym`).
3. The generated schematic can fail with `RoutingFailure: Switchbox routing failure`, depending on random placement. `run.sh` retries seeds 1 to 10 and needs `PYTHONHASHSEED=0`; clean and faults and incomplete worked on seed 1, moved needed seed 3 in the last run. Even with one seed the layout differs from run to run (see section 6).
4. Power nets have no source on this board (the jack is passive), so I set `drive = POWER` on +5V, GND and VSYS, and declared the unused Pico pins and J1.3 as `NC`, otherwise SKiDL's ERC reported 34 warnings on the clean circuit.

## 3. Output (per variant)

Command per variant: `./run.sh <variant> out` (SKiDL ERC, netlist, `.kicad_sch`), then `kicad-cli sch erc hub_<v>.kicad_sch` and `kicad-cli sch export netlist`, then `verify.py` comparing the KiCad netlist to the README net table by pin sets.

| Variant | Opens (`kicad-cli sch erc` runs)? | Netlist matches README? | KiCad ERC |
| --- | --- | --- | --- |
| clean | yes, 150 KB | `verify.py`: 21 of 21 nets found, no extras | 31 messages: 28 `lib_symbol_mismatch` (warning, noise from how SKiDL writes the embedded symbols), 1 `lib_symbol_issues` (my `pixel_hub` library is not in KiCad's table), 2 `power_pin_not_driven` (A1.39 VSYS, one power symbol; there is no PWR_FLAG and the jack is passive) |
| faults | yes | 18 of 21 found; the 3 not found are exactly the faulted nets (+5V without U1.14, GND without U1.13, PORT2_IN without A1.2) | adds `pin_not_connected` U1.13, U1.14, `pin_not_driven` U1.13, `power_pin_not_driven` U1.14 |
| incomplete | yes, 68 KB | the 4 nets compared are right; GND does not include A1.3/A1.38 because I did not add them (README: GND on U1, C2, J2 only) | 9 `pin_not_connected` + 6 `pin_not_driven` on the 9 unwired U1 pins, 2 `power_pin_not_driven` |
| moved | yes | 21 of 21 with PORT1_IN = A1.6, R2.1, U1.2 | same 31 as clean |

KiCad's app was not opened (brief). The drawing (`output/clean/hub_clean.svg`, I looked at a PNG of it) is a real schematic: symbols, green wires, power symbols, A1 in the middle. It is auto-routed and ugly: wires cross, some labels overlap, the page is A4 and part of it falls off the right edge. Net names are lost: of the signal nets only +5V and GND (power symbols) keep their names in the `.kicad_sch`; everything else appears as `Net-(F1-Pad1)` and so on. The SKiDL `.net` keeps the names.

Two side effects from the Pico symbol: its GND pins are all named GND, so KiCad joins pins 8, 13, 18, 23, 28 to GND inside the symbol (my `NC` on them is meaningless to KiCad; `verify.py` ignores them). The same goes for pin names generally: this is from the library, not the tool.

## 4. Checks (README list), on the faults variant

Source of each: SK = SKiDL's own `ERC()`; EX = the 40 lines I added in `hub.py` `extra_checks()`; KC = KiCad's ERC on the generated file.

| Check | Fault in the variant | Result |
| --- | --- | --- |
| Every pin accounted for | U1.13, U1.14 | SK: `Unconnected pin: INPUT pin 13/4OE of 74AHCT125/U1.` and `POWER-IN pin 14/VCC`. KC: `pin_not_connected` on both. Needs the explicit `NC` declaration for deliberate opens (Pico pins, J1.3); without it the clean circuit gives 34 warnings |
| Every net has a driver and a load | PORT2_IN: A1.2 removed | SK: not caught (R3 is passive and it does not check input pins). EX: `NO_DRIVER net PORT2_IN: U1.5, R3.1`. KC: not caught as such (`pin_not_driven` fires only on U1.13). EX is an ordinary 12-line check over pin types |
| Power pins connected | U1.14 | SK yes (unconnected pin); KC yes (`power_pin_not_driven`, `pin_not_connected`). On the clean circuit KC also complains about +5V/VSYS having no source: an artifact of the board having its source off-chip |
| Unused inputs held at a level | U1.13 (4OE) | SK and KC: caught as an unconnected pin. If an OE were tied to a net with no source it would be missed by SK; EX's NO_DRIVER covers that only because GND/+5V are marked `POWER` |
| Decoupling beside each chip | none planted | EX: `NO_DECOUPLING` fires if the VCC net has no capacitor. This is connectivity only: "beside" is a layout property and nothing checks it. It did not fire on the faults variant because U1.14 is open (the pin has no net) |
| Footprint matches the part record's package | U1 = `SOT-23-5` | EX only: `FOOTPRINT_MISMATCH U1: Package_TO_SOT_SMD:SOT-23-5 is not a 14-pin package in part_1035qe`. SKiDL has no notion of a "valid footprint". My check is a 3-line regex on the footprint name, not a real package mapping |

Exact output (faults):
```
ERC WARNING: Unconnected pin: INPUT pin 13/4OE of 74AHCT125/U1.
ERC WARNING: Unconnected pin: POWER-IN pin 14/VCC of 74AHCT125/U1.
ERC INFO: 2 warnings found while running ERC.
EXTRA FOOTPRINT_MISMATCH U1: Package_TO_SOT_SMD:SOT-23-5 is not a 14-pin package in part_1035qe
EXTRA NO_DRIVER net PORT2_IN: U1.5, R3.1
```
Clean: `ERC INFO: No errors or warnings found while running ERC.` and no EXTRA lines other than `NO_PART_RECORD`. Moved: same as clean.

Incomplete: SKiDL reports 9 warnings, one per unwired U1 pin (`Unconnected pin: INPUT pin 4/2OE of 74AHCT125/U1` ... `13/4OE`). It does not demand parts that are missing (no jack, no other ports), but it does demand the other three gates of the part that is present. That is arguably right (faults in what is there) but it means a half-built chip is always noisy; you would mark pins `NC` as you go.

## 5. Part data, part with no record, multi-package quad

- Part data feed: pin numbers and names for U1 came from `part_1035qe.md`: `hub.py` reads the record's pin table and sets `u1.pins[n].name` from it (KiCad's `74AHCT125` symbol has blank names on the gate pins, so without this the ERC says `pin 13/` with no name; with it, `pin 13/4OE`). It also compares the symbol's pin number set with the record's (they matched). That is my own regex over the markdown, not something SKiDL offers. Pins of J1 and A1 were not fed from `part_53jsha` / `part_nr1jjd` (J1 uses KiCad's `Barrel_Jack_Switch` with blank pin names; A1 uses KiCad's `RaspberryPi_Pico_W`, not the RP2350 chip record).
- Footprint from part data: no. Footprints are strings typed in `hub.py`.
- A pin name missing from the part data: reported as a pin set mismatch (`PIN_SET`), but only for U1 and only because I wrote it.
- A part with no record (F1, Q1, R, C, ...): reported as `EXTRA NO_PART_RECORD F1 (Fuse): no part record, pins not checked against data`, 22 lines on clean (all but U1, J1, A1), 4 on incomplete. These are separate from pin faults. It exists only because `hub.py` holds a `RECORDS` dict mapping refs to record ids by hand.
- The quad's several packages: SKiDL has no concept of one part with several packages. The footprint is a plain string the author writes (`Package_SO:SOIC-14_3.9x8.7mm_P1.27mm`, the D/DR package); the choice is not reported as missing. My check can only say "this is a 14-pin SOIC-family name", not "which of the eight packages was picked". A record-driven choice would need a field in the record that says which package the board uses.

## 6. Moved net (A1.1 GP0 to A1.6 GP4)

- Source: 1 line changed in `hub.py` (`a1[gp_pin] += n_in`, with `gp_pin` "1" to "6"; in a hard-coded version the literal changes). 
- SKiDL netlist output (`hub_*.net`): 2 changed lines (`(pin "1")` to `(pin "6")`, plus the ref context), out of 1044. Small and readable.
- `.kicad_sch`: 1402 changed lines out of 5985 after ignoring source path, title and date. SKiDL re-places and re-routes, so almost every symbol position and wire moves. Two runs of the same clean variant on the same seed also differ by about 1330 lines (positions only; the nets are identical), so layout is not reproducible. Not a usable diff for review.
- KiCad's `kicad-cli` netlist: 108 changed lines (timestamps and ordering around the moved connection).
- Drawing: yes, the wire moves from GPIO0 to GPIO4, but the layout around it changes too, so it is hard to see by eye which change was real.

## 7. Source of truth, what it learned

- Source of truth: `hub.py` (SKiDL Python). The `.kicad_sch` is a generated artifact. Edits made in the KiCad app are overwritten when the schematic is regenerated: SKiDL has no reconcile step (CircuitDK claims one; not tried). If you want hand-tuned layout, this is the wrong tool; if you only want a checked netlist, the SKiDL `.net` is the real output and is stable.
- What it learned that changes requirements or BOM: (1) KiCad has no 8-pin P-MOSFET symbol for the FDS6679AZ pin layout (S S S G D D D D), so a project symbol is needed; (2) KiCad has no RAPC722X footprint (nearest in `Connector_BarrelJack` are other Switchcraft/Wuerth parts); (3) KiCad's `D_TVS` names pins A1/A2 where the README says K/A, and the stock 74AHCT125 symbol has no pin names on the gates, so names must come from the part record; (4) nothing on the board drives +5V or VSYS as a power output, so any ERC wants power flags. None of these change the board's requirements; (1) to (3) are library gaps.

## 8. circuit-synth (tried, failed)

`circuit-synth-attempt/t.py`: the incomplete variant's U1, C2, R2 only (U1.14, U1.7, U1.2 plus decoupling and pulldown), `generate_kicad_project("inc_proj")`. It wrote `inc.kicad_sch`, `.net`, `.json`, `.kicad_pro`, and `kicad-cli sch erc` runs (39 violations). It is wrong:
- The multi-unit 74AHCT125 is placed as five separate units, each labelled `U1_U1`.
- `kicad-cli` netlist: `+5V ['C2.1', 'R2.1', 'U1.1']` (should be C2.1 and U1.14), no GND net at all (`unconnected-(C2-Pad2)`, `unconnected-(R2-Pad2)`), PORT1_IN not connected to U1.2. The ERC says `different_unit_net: Pin 1 is connected to both +5V and unconnected-(U1-Pad1)`.
- So it mis-handles pin numbers on multi-unit symbols (looks like integer pin indexing hitting unit-local pins). One attempt; I did not dig into whether `u1["14"]` (string) or a different symbol would work. Result: not usable as is for the quad.

## 9. Not done

kicad-sch-api, atopile, tscircuit, kipy, JITX, circuit-weaver and CircuitDK were not run (reasons in the table). The KiCad app was not opened. No "added part" variant (brief says direct edit and MCP only). Pin names for J1 and A1 were not fed from their part records. The SKiDL `.kicad_sch` was not hand-tuned or checked for sheet fit.

## Verdict

SKiDL is a good fit for a text-first, checked netlist (stable, readable 2-line diffs, own ERC catches the two open pins), and it does emit a `.kicad_sch` KiCad 10 opens with the right connectivity, but the drawing is auto-routed, unstable between runs, loses most net names, and can fail to route; the part-record checks (driver/load, footprint, record coverage) had to be added by hand.
