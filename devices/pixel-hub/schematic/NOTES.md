# Pixel hub schematic, rev A draft

Open `pixel-hub.kicad_pro` in KiCad 10. `render/pixel-hub.png` (and `.svg`) show the sheet as drawn.

The `.kicad_sch` file is the source. It was first written by a throwaway script (not kept) that computed pin positions from the library symbols, then saved once by `kicad-cli sch upgrade --force` so it is in KiCad's own format. Edit it in KiCad or as text.

## What it is
- Circuit: the parts and nets tables in [../schematic-spike/README.md](../schematic-spike/README.md). Its values for R2 to R10 were placeholders, and are now chosen (2026-12-28). R2 to R5 are 4.7k, in place of 10k. R6 to R9 stay at 330. R10 is 1k, for a red, yellow or older-style green LED, in place of 330. R1 to R10 are through-hole, 1/4 W, laid flat with 10.16 mm between the leads (2026-12-28); they were 0805. Changed since (2026-12-21): no input fuse, so F1 is gone and J1.1 goes straight to Q1's drain on VIN (the VFUSED net is gone); U1 is the SN74LV4T125 in TSSOP-14 in place of the SN74AHCT125. Both follow decisions in the ai-workspace graph: no input fuse (`dec_kfpgh3`, accepted) and the SN74LV4T125 buffer (`dec_j47036`, accepted).
- U1 is the SN74LV4T125, drawn with KiCad's multi-unit `74xx:74AHCT125` symbol as a stand-in (KiCad has no LV4T125; the pinout is the same, per `part_xrg4cj`): units A to D are the gates, unit E is power, with C2 beside it. Value, footprint (`TSSOP-14_4.4x5mm_P0.65mm`) and MPN (`SN74LV4T125PWR`) are the LV4T125's.
- Single A3 sheet. Wires inside a region, global labels between regions. Local labels name the other nets.
- No project symbol library and no `sym-lib-table`: every symbol is from KiCad's own libraries.

## Stand-in symbols and footprints
| Ref | Used | Check before layout |
| --- | --- | --- |
| Q1 | `Transistor_FET:IRF7404` symbol (same SO-8 pinout: 1-3 S, 4 G, 5-8 D, as in the FDS6679AZ part record), value and fields changed | nothing |
| D1 | `Diode:SMAJ5.0A` symbol (unidirectional), value SMBJ5.0A, footprint `D_SMB`. Pin 1 is the cathode | nothing |
| A1 | `RaspberryPi_Pico_W` symbol (KiCad has no Pico 2 W). Its AGND pin (33) is changed from power output to power input in this sheet's copy, so it can join GND without a power-output conflict | nothing |
| J1 | `BarrelJack_Horizontal` footprint | **It does not match the RAPC722X drawing.** The part record gives 6.25 mm between the end terminals; the footprint has 6.0 mm. Which physical terminal is pad 1, 2 or 3 is unverified, and the record gives the terminals no numbers. Likely needs its own footprint. |
| J2 to J6, D3, R, C2 | generic | C2, see below |

## Differences from the spike's README, following the design page
- The design page says the first board populates two pixel ports. All four are drawn, with a note on the sheet assuming ports 1 and 2. No part is marked "do not populate".

## Checks
- `kicad-cli sch erc --severity-all`: 0 errors, 0 warnings. KiCad's default ignored checks apply (single global label, four-way junction, SPICE model, footprint filters).
- Netlist against the README's nets table, before the fuse came out: 21 nets, 79 nodes, 0 differences. After: 20 nets, with VIN = J1.1 and Q1.5 to Q1.8, and every other net unchanged. Apart from those, the Pico's other ground pins (8, 13, 18, 23, 28) are on GND, because the symbol stacks them on pin 3. 26 pins are unconnected: 25 on the Pico and J1 pin 3, each with a no-connect flag. The Pico's AGND (pin 33) was first drawn with a no-connect flag by mistake, which ERC can't catch; it is now on GND.
- Every component's pin numbers match its footprint's pad numbers.
- Not checked: nothing has been opened in the KiCad app.

## Open on the board
Nothing here was decided. Where each question would land on the sheet:

| Question | Where |
| --- | --- |
| Strip power (through the port headers or not) | J2 to J5 pin 2 |
| Pico access: USB, BOOTSEL, test points, mounting holes | A1 region. None are drawn. Test points and holes would be new symbols |
| C2: the sheet has 0805; the draft BOM lists a through-hole KEMET C322 as on hand | C2 footprint |
| Which two ports the first board populates | J2 to J5, R6 to R9 |

## Lessons for future boards
Symbols and libraries
- Look for a library part with the same pinout before drawing a symbol. `IRF7404` served for an SO-8 P-FET, so the spike's custom symbol and its library warning went away.
- `Device:D_TVS` is drawn bidirectional. For a unidirectional TVS, borrow one such as `Diode:SMAJ5.0A`.
- Symbols that use `(extends ...)` (`74AHCT125`) must be flattened into `lib_symbols`. The multi-unit form then loads and passes ERC.
- A same-named footprint is not a fit. Compare pad spacing with the part record (J1 failed; the fuse holder, since removed, passed).

Placement and files
- Work in whole units of 1.27 mm and compute pin ends from the library: no off-grid errors on any run.
- A pin at library (x, y), symbol at angle 0, sits at sheet (X + x, Y - y). Rotation is counter-clockwise on screen.
- On a symbol turned 90 or 270 degrees, give its fields angle 90 so they read level.
- Global labels (boxed) show the jumps between regions better than local labels.
- One channel per row, with the same row height in neighbouring regions, makes four ports read as one pattern.
- `kicad-cli sch upgrade --force` rewrites a hand-written file into KiCad's format (here it grew from 4,718 to 10,547 lines). Do it before the first commit so later saves in the app diff less.

Checks
- `PWR_FLAG` is needed on +5V (fed through a passive MOSFET) and on VSYS (fed through a diode). Not on GND: the Pico's GND pin is already a power output.
- ERC passing says nothing about values, footprint fit, decoupling placement or supply voltage margin. In the spike it also missed a net with no driver (a pulldown counts as one).
- Compare the netlist with an intended nets table. It is cheap and checks what ERC cannot.

Rendering
- No `rsvg-convert` here. `qlmanage` makes square thumbnails that crop a landscape sheet: pad the SVG to a square first, then `sips -c` it back.

Effort
- About 3 minutes from the first script to the final render, not counting reading the inputs (not timed).
- ERC and netlist were clean on the first run. Two rounds of look-and-fix were about text placement and region alignment only.
