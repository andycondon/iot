# MCP approach: kicad-mcp-pro 4.27.1 driven by headless Claude Code

Verdict: works for creating, extending and editing schematics from a text task, and nets came out right every time (checked with `kicad-cli`), but the checks that matter to this spike (footprint vs part record, no driver, decoupling) are not in it. It is also an agent-drives-an-opaque-tool route, with no readable source of truth other than the `.kicad_sch`.

Scratch (venv-free, via uvx), prompts, run JSONs, netlist dumps: /private/tmp/claude-501/s/503750853450/scratchpad/spike-mcp/ (task_*.txt, run_*.json, v*/ copies, netdump.py).
Projects produced here: `pixelhub/` (incomplete, then +port 2), `pixelhub_full/` (clean), `pixelhub_faults/`, `pixelhub_moved/`. Each has its own `output/` with the server's ERC JSON and netlist.

## 1. Prior evidence: iot/pico2w-sample (read only, copy in scratchpad)
- Contents: a KiCad 10.0.8 project (`.kicad_pro/.kicad_sch/.kicad_pcb/.kicad_prl`), `.history/` (KiCad local history), `.kicad-mcp/` (server's visual-diff snapshot + JSON), `output/` (erc_report.json, schematic_quality_gate.json, drc_report.json, pcb_sync.net, rendered PNG/SVG). All dated 25 Nov.
- Schematic: file version `20260306`, generator eeschema 10.0 (same as this KiCad, no format mismatch). Exactly one symbol: `MCU_Module:RaspberryPi_Pico_W` as A1, title block "Pico 2 W sample", zero wires, zero labels. The PCB has 5 footprint mentions.
- `kicad-cli sch erc` on a copy: `Found 36 violations` = 34 `pin_not_connected` + 2 `power_pin_not_driven` (A1 pins unconnected: RUN, 3V3_EN, GPIO0..., VSYS...).
- What it shows: the MCP route did create a valid, opens-in-KiCad-10 file and ran ERC/quality gate/render itself. It was only a single symbol, so it shows nothing about wiring.

## 2. The server
- `uvx --python 3.13 kicad-mcp-pro --help` installs fine (about 9 s first run). `kicad-mcp-pro version` prints `4.27.1`. CLI also has `doctor`, `health`, `tools list`, `setup`.
- Tool count (profile full): 129 in default readonly mode, 274 with `KICAD_MCP_OPERATING_MODE=write` (as in iot/.mcp.json). The list is in scratchpad `tools_write.txt`.
- Schematic creation: `kicad_create_new_project` (makes a SUBFOLDER named after the project inside the project dir), `sch_build_circuit` (one call: parts, nets, auto-layout; the workhorse), `sch_plan_from_spec`/`sch_apply_plan`/`sch_verify_plan`/`sch_rollback_plan`, `sch_instantiate_template`.
- Placement: `sch_add_symbol`, `sch_add_component`, `sch_add_power_symbol`, `sch_move_symbol`, `sch_delete_symbol`, `sch_auto_place_symbols`, `sch_find_free_placement`, `sch_set_dnp`, `sch_update_properties`, `lib_search_symbols`, `lib_get_symbol_info`, `lib_create_custom_symbol`.
- Wiring: `sch_add_wire`, `sch_route_wire_between_pins`, `sch_add_label/_global_label/_hierarchical_label`, `sch_add_no_connect` (one pin per call), `sch_add_missing_junctions`, `sch_delete_wire`, `sch_move_label`, `sch_get_pin_positions`.
- Checks: `run_erc`, `schematic_connectivity_gate`, `schematic_quality_gate`, `project_quality_gate`, `schematic_design_rule_check`, `sch_check_power_flags`, `validate_footprints_vs_schematic`, `lib_verify_component_contract`, `erc_set_rule_severity`, `validate_design`.
- Netlist/read-back: `export_netlist` ("debug export only"), `sch_get_connectivity_graph`, `sch_trace_net`, `sch_get_symbols/_wires/_labels`, `export_sch_svg/pdf`.
- GUI/IPC: `kicad-mcp-pro doctor` says `kicad_ipc: warn ... Failed to connect to KiCad: Connection refused` and status `degraded`. That only affects PCB/live-board tools. All schematic work above ran with no KiCad GUI (file-based plus `kicad-cli`).

## 3. How I drove it
Headless Claude Code worked (not refused): `cd mcp/ && claude -p "<task>" --mcp-config <scratch>/mcp.json --allowedTools "mcp__kicad__*" --max-turns 60 --output-format json`. mcp.json is iot's with KICAD_MCP_PROJECT_DIR set to this folder. The agent model reported by the JSON was claude-opus-5-5.

| Run | Turns | Cost USD | Wall clock | Output tokens |
|---|---|---|---|---|
| Incomplete (create project + 6 parts) | 24 | 0.89 | 130 s | 11.4k |
| Added part (port 2) | 37 | 0.76 | 78 s | 8.7k |
| Clean (full circuit, 17 refs) | 71 | 1.28 | 170 s | 13.2k |
| Faults | 26 | 0.64 | 103 s | 5.6k |
| Moved net | 16 | 0.42 | 44 s | 2.8k |
Total about 4.0 USD and 9 min of agent time. My own effort: about 35 min wall clock, 5 agent runs, no retries of any run. Learning needed: that `tools list` hides write tools unless mode=write, and that projects land in a subfolder.

## Per variant

### Incomplete (A1, U1, C2, R2, R6, J2; PORT1_*)
- Output: `pixelhub/pixelhub.kicad_sch` (version 20260306). Agent used `sch_build_circuit` once.
- My `kicad-cli sch erc`: `Found 36 violations`: 32 pin_not_connected (unused A1 pins), 2 power_pin_not_driven (A1 VSYS, ADC_VREF), 1 missing_unit and 1 missing_input_pin (U1 units B, C, D not placed). No demand for the absent power input or ports; the complaints are about unused pins on parts that are there.
- My netlist check (netdump.py on `kicad-cli sch export netlist`): `+5V C2.1 J2.2 U1.14`, `PORT1_IN A1.1 R2.1 U1.2`, `PORT1_Y R6.1 U1.3`, `PORT1_DATA J2.1 R6.2`, `GND A1.3 A1.8 A1.13 A1.18 A1.23 A1.28 A1.38 C2.2 J2.3 R2.2 U1.1 U1.7`. All match the README. Extra A1 GND pins: the stock Pico symbol stacks all 7 GND pins at one point, so wiring GND to one joins all. They are all GND on the real module; flagged by the agent. Net names get a `/` prefix when local labels are used (`/PORT1_IN`) but not for global/power ones.
- The agent added an unrequested PWR_FLAG on +5V to quiet ERC.

### Added part (port 2: R3, R7, J3)
- Agent edited in place with `sch_add_symbol` x4, `sch_add_wire` x11, `sch_add_label` x4, `sch_add_power_symbol` x4 and mirrored port 1's layout. Opens in KiCad 10: yes (ERC ran).
- My ERC: `Found 35 violations` (31 pin_not_connected, 2 power_pin_not_driven, missing_unit/missing_input_pin now only C, D). Netlist: `PORT2_IN A1.2 R3.1 U1.5`, `PORT2_Y R7.1 U1.6`, `PORT2_DATA J3.1 R7.2`, GND gained R3.2 J3.3 U1.4, +5V gained J3.2, PORT1 nets unchanged. All correct.
- What the agent got wrong: nothing in connectivity. It did not run ERC before editing, and three "may overlap" warnings on power symbols were not checked visually (I did not render it either). It placed U1 unit B itself, which the README did not state, but that is needed for pins 5 and 6.

### Clean (full circuit)
- Output: `pixelhub_full/pixelhub_full.kicad_sch`, built by ONE `sch_build_circuit` call plus 27 `sch_add_no_connect` calls (no batch tool), 71 turns.
- My ERC: `Found 0 violations` (only because 26 Pico pins and J1.3 got no-connect flags; without them the first ERC had 27 errors). Netlist: all 21 README nets match exactly, including PORT1..4_*, VIN, VFUSED, GATE, VSYS, BTN, LED_*; the only difference is the stacked Pico GND pins (A1.8/13/18/23/28 on GND). PORTn nets have no `/` prefix here (power/global-style labels).
- Substitutions the agent made (honestly reported): Q1 = `Transistor_FET:FDS9435A` symbol (value FDS6679AZ), D1 = `Device:D_Zener` (value SMBJ5.0A), J1 footprint = generic `Connector_BarrelJack:BarrelJack_Horizontal` (no RAPC722X), A1 = Pico_W symbol (no Pico 2 W symbol). Footprints came from the README prompt, not from part records.
- Drawing quality: label-per-pin stubs, auto-layout, 73 wires, no wires between parts, some overlapping power symbols (agent's own report); I did not render it.
- Two unrequested PWR_FLAGs added.

### Faults
Agent removed wires for faults 1-3 (leaving dangling power symbols/label) and edited U1's footprint on all 5 units. My ERC on the result: `Found 8 violations`:
```
Pin not connected  U1 Pin 14 [VCC]           + power_pin_not_driven on U1.14   (fault 1)
Pin not connected  U1 Pin 13 [Input]         + pin_not_driven on U1.13         (fault 2)
Pin not connected  A1 Pin 2 [GPIO1]; label_dangling 'PORT2_IN'                  (fault 3)
Pin not connected  #PWR007, #PWR022 (the orphaned power symbols)
```
Netlist diff vs clean shows exactly the 3 pins moving to `unconnected-...`. Fault 4 (footprint SOT-23-5) is NOT reported by ERC: `footprint_filter` is in the project's ignored checks and I did not re-enable it. Per server tool (agent's report, consistent with my ERC):
- `run_erc`: faults 1, 2, 3 by pin name; fault 4 missed.
- `schematic_connectivity_gate` / `project_quality_gate`: 1-3 as "unnamed single-pin group ... -> U1:14", "U1:13", "A1:2"; fault 4 missed.
- `schematic_quality_gate`: counts only, no pins named.
- `sch_check_power_flags`: vague hint for fault 1, no pin.
- `validate_footprints_vs_schematic`: compares reference designators PCB vs schematic only, so missed fault 4 (failed only because PCB has 0 footprints).
- `schematic_design_rule_check`, `export_netlist`: nothing.
- `lib_verify_component_contract(U1)`: the only tool to catch fault 4: `Symbol has 14 pins but footprint has 5 connectable pads. Pins with no matching pad: 6,7,8,9,10,11,12,13,14`. It checks symbol pins vs footprint pads, not vs a part record's package list, and no gate calls it for U1.
- "Net with no driver": ERC saw A1.2 unconnected, but not "U1.5 has a load and no driver"; that exact check does not exist.

### Moved net
- Agent used `sch_trace_net`, `sch_delete_wire`, `sch_move_label`, `sch_add_wire`, `sch_add_no_connect`, 16 turns, 44 s. My ERC: `Found 0 violations`. Netlist diff vs clean: only `PORT1_IN A1.1 -> A1.6` and the unconnected entries swap (GPIO4 -> GPIO0).
- Diff size of the .kicad_sch: 10 meaningful lines (label `at` moved, one wire removed, one wire added, one no_connect added). BUT a plain `diff` shows 304 changed lines: the server rewrite adds about 290 blank, tab-only lines (blank lines 1971 -> 2262), noise that would bury the real change in a git diff (`diff -B -w` still shows it, because of the tabs).
- Does the drawing show it: the label moved 10.16 mm down and a new wire to A1.6, so yes in geometry; I did not render the picture.

## Report-checklist answers
- Output: opens in KiCad 10.0.8 CLI in every variant (version 20260306 written by the server, no mismatch). KiCad GUI not opened (rule).
- Effort: see table above.
- Moved net: small semantic diff (10 lines) with a large whitespace-noise diff.
- Checks: every pin accounted for (ERC pin_not_connected: yes); net has driver and load (partly: pin_not_driven only for power/inputs); power pins connected (yes, ERC + power flags); unused inputs held at a level (yes, via ERC, fault 2); decoupling beside each chip (no tool; `si_calculate_decoupling_placement` exists but was not run); footprints match the part record (no: only pin-vs-pad count via `lib_verify_component_contract`; `footprint_filter` ERC check off). Incomplete variant not penalised for missing parts.
- Part data: pin names come from KiCad stock symbols, not from ai-workspace part records. A pin missing from a record would not be reported. Footprints came from my prompt text.
- Part with no record (fuse): not applicable; the server has no notion of part records, so the fuse is simply a stock `Device:Fuse` symbol and nothing is reported as missing a record.
- Quad's packages: the agent used the footprint I named; the choice is not reported as missing and nothing checks it.
- What it learned: stock Pico symbol stacks 7 GND pins (netlist shows all on GND, harmless but means a single pin cannot be wired alone); no stock symbols for FDS6679AZ, SMBJ5.0A, RAPC722X (and no Pico 2 W symbol), so custom symbols/footprints are needed for those; stock Pico footprint default is `RaspberryPi_Pico_W_SMD_HandSolder` but `Pico_Common_THT` was assigned.
- Source of truth: the `.kicad_sch` itself. There is no generated layer; edits made in the KiCad app live in the same file, so nothing is overwritten, but the file has no separate text spec to diff the intent against. The server also writes a `.history`-style `output/` folder and `.kicad-mcp/` snapshots beside the project.

## Failure cases and not done
- No KiCad file-format mismatch (20260306 matches 10.0.8). No GUI/IPC required for schematic work (IPC only warns in doctor). Install clean.
- Issues: projects land in a subfolder; `kicad_create_new_project` also creates an empty PCB; 27 separate no-connect calls; blank-line noise; unrequested PWR_FLAGs; netlist export is "debug only"; stacked Pico GND pins.
- Not done: rendering the sheets to look at them (layout quality unjudged beyond agent's own account); `si_calculate_decoupling_placement`; re-running the faults with `footprint_filter` enabled via `erc_set_rule_severity`; a second-person repeat for variance (each run is one sample, and the agent was Opus, not a cheaper model). The faults and moved-net runs were done on copies of the clean project (renamed files), not the same project directory.
- Results are not deterministic across agent runs; the verification is mine via kicad-cli, not the agent's own claims.
