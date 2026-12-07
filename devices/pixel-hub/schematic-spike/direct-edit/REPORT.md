# direct-edit: an agent hand-writing KiCad 10 `.kicad_sch` text

Files here: `direct-edit-incomplete / -port2 / -clean / -moved / -faults.kicad_sch` (`direct-edit.kicad_sch` = clean, with `direct-edit.kicad_pro`). ERC = `kicad-cli sch erc`; nets checked from `kicad-cli sch export netlist --format kicadxml`.

## How it was done
- Wiring style: LOCAL LABELS AND POWER SYMBOLS PLACED EXACTLY ON PIN END POINTS, no wires, no junctions. Why: every wire/junction is another coordinate to get wrong; a label on a pin end connects. Cost: the drawing is unreadable as a schematic (power symbols sit on top of pin stubs, labels overlap bodies); netlist is right.
- Symbols are real KiCad library blocks copied into `lib_symbols` (Device R/C/C_Polarized/D_Schottky/D_TVS/Fuse/LED, Connector:Barrel_Jack_Switch, Connector_Generic Conn_01x02/01x03, power +5V/GND/PWR_FLAG, 74xx:74AHCT125, and the Pico symbol copied from pico2w-sample). The copy was done with a small throwaway script (extract a block by name), not hand-typed (about 3,600 lines). Two had to be handled: `74AHCT125` and `RaspberryPi_Pico_W` use `(extends ...)`; a schematic needs the flattened form. The Pico one was copied flattened from pico2w-sample; the 74AHCT125 I flattened by taking 74LS125 and swapping Value/Datasheet/Description/keywords/fp_filters.
- Q1 (FDS6679AZ, SO-8, pins 1-3 S, 4 G, 5-8 D): no 8-pin library symbol exists, so I wrote my own 8-pin symbol (stacked S pins and stacked D pins).
- Pico 2 W: library has only `RaspberryPi_Pico_W` (same pinout); value set to RaspberryPi_Pico_2_W, footprint `Module:RaspberryPi_Pico_Common_THT`.
- J1: no Switchcraft RAPC722X footprint exists in KiCad's library; used `Connector_BarrelJack:BarrelJack_Horizontal` (nearest).
- UUIDs: I wrote them as patterned fixed strings (`00000000-0000-4000-8000-000000000NNN`). KiCad accepts them.
- Hand-written (heredocs, no generator): about 330 lines of body (parts, labels, power symbols, no-connects) plus an 18-line Q1 symbol, plus the 8-line header/footer and a 6-line .kicad_pro. Each symbol instance is about 5 lines; each power symbol 4 lines.

## Effort
About 45 minutes wall clock, about 25 tool calls. Edit-verify iterations:
- Incomplete variant: 2 ERC runs to be clean of file-level errors (run 1 opened fine; fixed a `lib_symbol_mismatch`).
- Added part (port 2): 1 iteration, correct first time.
- Clean: 3 iterations (off-grid J1; custom-symbol library warning, not fully fixed).
- Moved: 1; faults: 1.
What had to be learned: sheet y is the lib y flipped (sheet = origin - lib y); pin `at` is the connection end; extends must be flattened; multi-unit parts need one instance per unit with the same reference; stacked pins are legal.

## Variant: incomplete (A1, U1 unit 1+5, C2, R2, R6, J2)
Output: opens, ERC runs. ERC output (trimmed): 34 `pin_not_connected` (all unused Pico pins, plus R2 pin 2 which the variant leaves open), 3 `power_pin_not_driven` (A1 VSYS, A1 ADC_VREF, and the GND symbol at U1 4OE, because A1's GND pin is not wired in this variant), `missing_unit` + `missing_input_pin` (U1 units B, C, D not placed).
Does not demand the power input or the other ports (no complaint about missing Q1, J1, ports 2-4). It does demand U1's other three gates.
Netlist matches the README: `+5V C2.1 J2.2 U1.14`, `GND C2.2 J2.3 U1.1 U1.7`, `/PORT1_IN A1.1 R2.1 U1.2`, `/PORT1_Y R6.1 U1.3`, `/PORT1_DATA J2.1 R6.2`. Net names get a `/` prefix because they are local labels.

## Variant: added part (port 2)
Added U1 unit 2, R3, R7, J3, PORT2_IN/Y/DATA labels, GND/+5V symbols: 47 lines inserted (about 45 lines of text), no changes to existing lines.
- Opens: yes. ERC: `missing_unit` now "C, D"; 33 pin_not_connected (one fewer: GP1).
- Connections right, from the netlist: `/PORT2_IN A1.2 R3.1 U1.5`, `/PORT2_Y R7.1 U1.6`, `/PORT2_DATA J3.1 R7.2`, `+5V ... J3.2 ...`, `GND ... J3.3 R3.2 U1.4 ...`. All match the README.
- What I got wrong first: nothing in this step, because the coordinates of the existing layout were fixed and I had the pin table. Candid cause: I did the pin arithmetic carefully once (Pico GP1 = origin + (-22.86, -12.7) -> sheet (40.64, 88.9)); I did not check by eye. The first mistake of the whole spike was in the later step below.
- R3.2 was tied to GND, which the incomplete variant does not do for R2 (R2.2 left open). Choice noted, not a README requirement.

## Variant: clean (full circuit)
Opens; ERC: one warning only, `lib_symbol_issues: The current configuration does not include the symbol library ''` for my own Q1 symbol (unavoidable without a symbol library table; the real fix is a project `.kicad_sym` plus `sym-lib-table`, not done).
Mistakes made writing it:
1. Off-grid J1: I placed the barrel jack at x=250.82; its pins are at +7.62 so land at 258.44, which is not a multiple of 1.27. ERC: `endpoint_off_grid` on J1 pin 1 and the GND symbol at J1.2. Fixed by moving J1 to x=251.46 and changing the five coordinates that hang off its pins (label, GND, no-connect). A classic hand-edit failure: a symbol whose pin offset (7.62) is not a multiple of the grid from its own origin only works if the origin is on a 1.27 grid.
2. The Pico has 26 unused pins that ERC reports as errors unless a no-connect flag is placed on each. 27 `no_connect` lines written by hand, each needing the right pin coordinate.
3. Power rules needed PWR_FLAGs: one on +5V (nothing in the circuit is a power output on that net: Q1 is passive) and one on VSYS. These are workarounds for ERC, not part of the README circuit.
Netlist vs README: every net matches (+5V C1.1 C2.1 D1.1 D2.2 J2-J5.2 Q1.1-3 U1.14; GND has all 27 README nodes plus the Pico's other GND pins A1.8/13/18/23/28; VFUSED, GATE, VSYS, PORT1-4_IN/Y/DATA, BTN, LED_DRIVE, LED_A exact). Pico pins 36 (3V3), 37, 35, 33, 40 etc. are `unconnected-`.
README's `D1.1 (K)` is symbol pin 1 (named A1 in KiCad's D_TVS); I mapped pin 1 to +5V by number, not by name.

## Variant: moved net (GP0 -> GP4)
Diff size: 2 lines changed (the `PORT1_IN` label at the Pico moves from (40.64, 86.36) to (40.64, 96.52); the no-connect flag moves the other way). `diff` shows exactly those two lines. Netlist: `/PORT1_IN A1.6 R2.1 U1.2`. ERC unchanged (still only the Q1 library warning).
The drawing shows it as a label moving 10 mm down the Pico's left edge (1 label + 1 no-connect marker); there is no wire to redraw. This is a clean small text diff, thanks to the label-only wiring.

## Variant: faults (21 changed lines against clean)
ERC with the four faults, by fault:
1. Unconnected VCC (U1.14): CAUGHT. `pin_not_connected` at U1 Pin 14 [VCC] and `power_pin_not_driven` at U1 Pin 14. (Because this also removed +5V's only PWR_FLAG, a second `power_pin_not_driven` fired at the C2 +5V symbol: the whole +5V net lost its driver. That is a side effect of my workaround flag, not an independent finding.)
2. Floating 4OE (U1.13): CAUGHT twice: `pin_not_connected` and `pin_not_driven` ("Input pin not driven by any Output pins") at U1 Pin 13.
3. No driver (A1.2 off PORT2_IN, A1.2 given a no-connect): NOT CAUGHT. U1.5 still shares its net with R3 (a passive pin), and ERC treats a passive pin as a possible driver, so no `pin_not_driven`. ERC reports nothing about it.
4. Footprint SOT-23-5 on U1: NOT CAUGHT, as expected; ERC has no part record. The netlist does carry the footprint (`<footprint>Package_TO_SOT_SMD:SOT-23-5</footprint>`), so a separate check could read it. It had to be edited in 5 places (one Footprint property per unit instance of U1); a hand-edit that changes only unit 1 would be inconsistent.

## What each approach reports
- **Output:** valid KiCad 10 `.kicad_sch`; opens in `kicad-cli` (ERC and netlist run) for all five variants. KiCad GUI not opened.
- **Effort:** see above. Little KiCad knowledge was needed once the pin tables were read; most of the writing was repetitive boilerplate (each symbol needs 4 properties plus an `instances` block with the root sheet UUID and project name).
- **Moved net:** 2-line text diff; drawing shows a label move.
- **Checks (what ERC does without a part record):** every pin accounted for: yes (`pin_not_connected`); net has a driver and a load: partly (`pin_not_driven` for inputs on a net with no output-type pin; passive pins defeat it, fault 3); power pins connected / driven: yes (`power_pin_not_driven`, needs PWR_FLAGs); unused inputs held: yes (fault 2); decoupling beside each chip: NO (ERC has no concept); footprints match the part record: NO.
- **Part data:** pin names/numbers came from KiCad's libraries, not the ai-workspace part records; Q1 pins from the README. The U1 footprint is the README's choice (SOIC-14 D package), written by hand; nothing checks it against the 8 packages in the record. A pin name missing from part data would not be reported (KiCad does not know the record).
- **A part with no record (the fuse):** F1 is just a symbol with a footprint; no complaint, no report that a record is missing. ERC cannot do this.
- **The quad's several packages:** choice made by hand (SOIC-14, 3.9x8.7). Not reported as a choice anywhere.
- **What it learned:** the KiCad library has no 8-pin P-FET symbol for the FDS6679AZ and no Switchcraft RAPC722X footprint (BOM/library gap: both need a project symbol/footprint); the Pico needs 26 no-connects and PWR_FLAGs on +5V and VSYS; D_TVS pin names are A1/A2, not K/A as the README labels them.
- **Source of truth:** the `.kicad_sch` text IS the source; there is no regeneration, so KiCad-app edits simply become the new text (and KiCad would rewrite UUIDs, positions and formatting on save, making diffs noisy).

## Not done
- No wires (so the drawing is not human-pleasing), no KiCad GUI open, no sym-lib-table for the custom Q1 symbol, no re-check of the incomplete variant with PWR_FLAG on GND. UUIDs are hand-patterned, not random.
- Verdict for hand-editing: the file format is easy to write and KiCad's checker is forgiving, but hand-computing pin coordinates is where errors live (one grid error out of ~60 placements), it does not scale (every part is about 5 lines of boilerplate, 3,600 lines of library copy), and ERC cannot check against part records.
