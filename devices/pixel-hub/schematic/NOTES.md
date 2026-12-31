# Pixel hub schematic, v1.0

Version 1.0 (called rev B until 2026-12-31) takes a supply of 5 to 12 V, makes its own 5 V, and swaps the fourth pixel port for a PWM port, and adds two I2C ports. Rev A, for a 5 V supply only, is on the branch `iot-pixel-hub-board-placement` with its board layout. The board file here is v1.0's, placed and routed.

Open `pixel-hub.kicad_pro` in KiCad 10. `render/pixel-hub.png` shows the sheet as drawn, for reading it without KiCad. It is made from KiCad's PDF export, which isn't kept.

The `.kicad_sch` file is the source. It was first written by a throwaway script (not kept) that computed pin positions from the library symbols, then saved once by `kicad-cli sch upgrade --force` so it is in KiCad's own format. Edit it in KiCad or as text.

## What it is
This is rev A's history, with rev A's part numbers. The next section says what v1.0 changes.

- Circuit: the parts and nets tables in [the first experiment's README](https://github.com/andycondon/iot/blob/816b84e/devices/pixel-hub/schematic-spike/README.md), since deleted from the repo. Its values for R2 to R10 were placeholders, and are now chosen (2026-12-28). R2 to R5 are 4.7k, in place of 10k. R6 to R9 stay at 330. R10 and R11 are 470, one for each half of the red/green indicator, in place of a single 330. R1 to R11 are 1206 surface-mount, 1/4 W, on hand-soldering pads (2026-12-28). Added on 2026-12-28: a push button on the board (SW1), in parallel with J6; test points for 5 V, 3.3 V and ground (TP1 to TP3); and four M3 mounting holes (H1 to H4). C2 became through-hole (and 1206 surface-mount on 2026-12-29), and J1 got its own footprint. D3 became a red/green LED, and J7 was added for a light in a case. Changed since (2026-12-21): no input fuse, so F1 is gone and J1.1 goes straight to Q1's drain on VIN (the VFUSED net is gone); U1 is the SN74LV4T125 in TSSOP-14 in place of the SN74AHCT125. Both follow decisions in the ai-workspace graph: no input fuse (`dec_kfpgh3`, since replaced by `dec_5yd99v`) and the SN74LV4T125 buffer (`dec_j47036`, accepted).
- U1 is the SN74LV4T125, drawn with KiCad's multi-unit `74xx:74AHCT125` symbol as a stand-in (KiCad has no LV4T125; the pinout is the same, per `part_xrg4cj`): units A to D are the gates, unit E is power, with C2 beside it. Value, footprint (`TSSOP-14_4.4x5mm_P0.65mm`) and MPN (`SN74LV4T125PWR`) are the LV4T125's.
- Single A3 sheet. Wires inside a region, global labels between regions. Local labels name the other nets.
- No project symbol library and no `sym-lib-table`: every symbol is from KiCad's own libraries. Three footprints are the board's own, in `pixel-hub.pretty/`: `Switchcraft_RAPC722X`, `Omron_B3F-40xx` and `Vishay_VLMKG3400_PLCC-4`. They are found through `fp-lib-table`.

## What v1.0 changes (2026-12-30)
- **The supply side is VSUP,** after Q1: whatever the supply gives, 5 to 12 V. D4 (SMBJ13A), C3 and C5 (47 uF 35 V each) are on it. C3 and C5 are small on purpose: a live 12 V supply plugged into rev A's 1000 uF would push more current through Q1 than its 65 A pulse rating.
- **Three boards, fitted for where they go.** Two for a 12 V supply have PS1 and C5, with JP1 on 1-4. One for a 5 V supply leaves out PS1 and C5, with JP1 on 3-6, or two short wire links there in place of the header. Every other part is the same.
- **C4 is new,** from Q1's gate to its source. Without it, the simulation shows Q1 switching on for a moment when a 12 V supply is plugged in the wrong way round.
- **The board's 5 V comes from JP1.** On 1-4 it is PS1, a Traco TSR 3-2450N, which needs a supply of 6.5 V or more. On 3-6 it is the supply itself, for a 5 V supply only. JP1 takes one double-wide shunt, so its two rows always move together. DigiKey wouldn't sell a few of those (2026-12-30), so an ordinary shunt can stand in on a 12 V board, across pins 1 and 3. Never fit two of them: one on each side would put the supply on the 5 V side. On a 5 V board, wire links 3-5 and 4-6 do the same job. D1 and C1 (now 330 uF 10 V) are on the 5 V side.
- **Three pixel ports,** J2 to J4. U1's fourth channel drives the PWM port instead, so one buffer chip does both.
- **One PWM port,** J5, from GP18, for a light or sign at the supply's voltage. U1 drives Q2's gate at 5 V through R9, and Q2 switches the port's negative side. R12 keeps it off when the 5 V side has no power. J5 is a JST B2P-VH: pin 1 is the switched negative and pin 2 the supply (+). Its plug latches one way round, and a pixel plug doesn't fit it (4 mm between its posts, against 2.54 mm). It replaced a 2 by 2 header, which a pixel plug could be pushed onto. It is rated 10 A with 16 AWG wire.
- **Run the PWM at about 500 Hz, and not above 1 kHz.** The switched current also flows through C3 and C5. In a rough simulation (12 V, half brightness), 3 A at 500 Hz put 160 to 240 mA through the pair, depending on the supply's cable, against a rating of about 370 mA. 5 A put 270 to 410 mA through it, so a light that size needs another look. At 1 kHz the figures are about 1.4 times these.
- **Two I2C ports for digital temperature and humidity probes,** J7 (I2C0) and J8 (I2C1): ground, 3.3 V, SDA, SCL. Each has its own bus (GP4 and GP5, and GP6 and GP7), named after the Pico's controller, so two probes with the same address don't clash. Probes run on 3.3 V only: their own pull-up resistors go to their supply, and 5 V there would reach the Pico's pins. R13, R14, R17 and R18 pull the lines up when a probe has none of its own. Run the buses at 100 kHz: with 1.5 m of cable the lines rise too slowly for 400 kHz.
- **For the firmware:** turn off the Pico SDK's serial output on GP0 and GP1 (its default), or it sends boot text into port 1's pixels. Keep GP15 an input, since the button joins it straight to ground.
- **The pixel ports have no fuse.** On a 12 V board, PS1 can put about 7 A into a partial short on a port, whose pins are rated 3 A, without the supply cutting out. Where a board runs unattended, put an inline fuse in the pixel cable's 5 V wire, close to the board: about 2 A for a pixel stick, 4 A for a 1 m strip.
- **J5 is for lights only.** A motor, relay or solenoid needs a diode across it, which the board doesn't have.
- **The connector for a light in a case is gone** (rev A's J7). J6, for a button in a case, stays.

## Stand-in symbols and footprints
| Ref | Used | Check before layout |
| --- | --- | --- |
| Q1 | `Transistor_FET:IRF7404` symbol (same SO-8 pinout: 1-3 S, 4 G, 5-8 D, as in the FDS6679AZ part record), value and fields changed | nothing |
| D1 | `Diode:SMAJ5.0A` symbol (unidirectional), value SMBJ5.0A, for the SMC Diode Solutions part (2026-12-29), footprint `D_SMB`. Pin 1 is the cathode | nothing |
| A1 | `RaspberryPi_Pico_W` symbol (KiCad has no Pico 2 W). Its AGND pin (33) is changed from power output to power input in this sheet's copy, so it can join GND without a power-output conflict | nothing |
| J1 | `pixel-hub:Switchcraft_RAPC722X`, drawn for this board from the slots in the maker's recommended layout. KiCad's `BarrelJack_Horizontal` doesn't fit: 6.0 mm between the end terminals, against 6.25 mm. The maker's drawing doesn't label the terminals, so they were measured on a real jack with the board's supply plugged in (2026-12-28): +5.144 V from pad 1's terminal (rear, the centre pin) to pad 2's (front, the sleeve). Pad 3 is taken as the switch contact, which wasn't measured and isn't connected | nothing |
| SW1 | `Switch:SW_MEC_5G` symbol, which has the B3F-4050's terminals: 1 and 2 joined, 3 and 4 joined, and one contact between the pairs. Footprint `pixel-hub:Omron_B3F-40xx`, a copy of KiCad's `SW_SPST_Omron_B3F-40xx` with the pads numbered as Omron numbers them. KiCad's calls the second pair 2, which is one of Omron's first pair | nothing |
| C2 | `Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder`, for a KEMET C1206C104K5RACTU, 0.1 µF, 50 V, X7R, 3.2 by 1.6 mm (2026-12-29). KEMET's datasheet covers wave and reflow soldering only. With an iron, heat the pad and don't press on the part, which is general practice and not from the datasheet | nothing |
| D4 | as D1, for an SMBJ13A | nothing |
| C1, C3, C5 | KiCad's `CP_Elec_6.3x7.7` and `CP_Elec_5x5.8`, for Panasonic EEEFTA331XAP (6.3 mm wide, at most 8.0 mm tall) and EEEFT1V470AR (5 mm wide, at most 6.1 mm tall). The pads match Panasonic's land pattern within 0.3 mm. With an iron: 350 °C, at most 3 s, and don't touch the can | nothing |
| PS1 | `Converter_DCDC:TSR_1-2450` symbol, for the pin order input, ground, output. Footprint `Converter_DCDC_TRACO_TSR2-24xxN_TSR2-24xxxN_THT`, KiCad's for the 2 A version. The TSR 3-2450N has the same 14 by 7.6 mm body and the same pins, by its datasheet's drawing | nothing |
| Q2 | `Transistor_FET:IRF7403` symbol (1-3 S, 4 G, 5-8 D, as in the FDS6690A part record), value and fields changed | nothing |
| D5, D6 | `Power_Protection:SP0502BAHT` symbol and its SOT-23 footprint, for the current SP0502BAHTG. Its datasheet gives the same pins: 1 and 2 the lines, 3 ground | nothing |
| J5 | KiCad's `JST_VH_B2P-VH_1x02_P3.96mm_Vertical`, which matches JST's drawing | the sign's current and plug |
| J7, J8 | KiCad's 1 by 4 pin header, for a Sullins PBC04SAAN | the wire order of the real probe |
| D3 | `Device:LED_Dual_KAKA` symbol, for a Vishay VLMKG3400, red and green, 3.5 by 2.8 mm: 1 red cathode (the notched corner), 2 red anode, 3 green cathode, 4 green anode. Footprint `pixel-hub:Vishay_VLMKG3400_PLCC-4`, a copy of KiCad's `LED_Kingbright_AAA3528ESGCT`, which numbers the pads the same way, with the larger pads Vishay gives for wave soldering, to leave room for an iron. Vishay's general guidance for an iron is 25 W or less, under 350 °C, 3 s a joint | nothing |
| J6, R | generic | nothing. J2 to J4 are Sullins PBC03SAAN, rated 3 A: some generic headers are rated 1 A |

## Ports
All three pixel ports, the PWM port and both I2C ports are fitted. No part is marked "do not populate".

## Checks
- `kicad-cli sch erc --severity-all`: 0 errors, 0 warnings. KiCad's default ignored checks apply (single global label, four-way junction, SPICE model, footprint filters).
- Netlist against the README's nets table, before the fuse came out: 21 nets, 79 nodes, 0 differences. After: 20 nets, with VIN = J1.1 and Q1.5 to Q1.8, and every other net unchanged. Apart from those, the Pico's other ground pins (8, 13, 18, 23, 28) are on GND, because the symbol stacks them on pin 3. 26 pins are unconnected: 25 on the Pico and J1 pin 3, each with a no-connect flag. The Pico's AGND (pin 33) was first drawn with a no-connect flag by mistake, which ERC can't catch; it is now on GND.
- Every component's pin numbers match its footprint's pad numbers.
- `sparky check` compares the sheet with `pixel-hub.circuit.yaml`. Test points and mounting holes need entries there too, on the circuit board's line.

## For the layout
- Keep the board as small as possible, with the button (SW1), the indicator (D3) and the ports (J2 to J5, J7 and J8) easy to reach. Put the ports along an edge, and keep tall parts such as the Pico from hiding D3 or crowding SW1. SW1's cap is 12 by 12 mm, so leave a little room around it.
- Put the Pico's USB end at the board's edge, so a cable plugs in, and leave its BOOTSEL button uncovered.
- Put J1's mating face on the board's edge. The footprint marks the line.
- Put C2 close to U1's supply pins, and R6 to R8 close to U1's outputs. R9 and R12 can be anywhere along Q2's gate trace.
- The supply side and ground carry up to 5 A in all, shared by the PWM port and the pixels. The 5 V side carries up to about 2.6 A to one port with a 1 m strip.
- One mounting hole near each corner, clear of copper.
- C1, C3 and C5 are short enough to go under the Pico, which stands about 11 mm up on its sockets. Panasonic says not to run traces directly under them. Put C5 close to PS1's input. PS1 is 10.2 mm tall, so it stands in the open. Traco says to avoid traces under it. Put C3 close to J5 and Q2. Keep the copper to C3 and C5 even, since they share the ripple.

## Board layout of v1.0 (2026-12-30)
`pixel-hub.kicad_pcb` has every part placed on a 52 by 65 mm, two-layer board. Every connection is routed. Andy approved the placement. An independent review measured the traces, and its faults are fixed (2026-12-30). J5 changed after that review, which moved C3, Q2, R9 and R12. `render/board-top.png`, `render/board-angle.png` and `render/board-without-pico.png` show it. In the pictures, J1, SW1 with its cap, D3, PS1 and J5 are plain stand-in blocks, which aren't in the board file: KiCad has no 3D model for them. Rev A's board, with its traces, is on the branch `iot-pixel-hub-board-placement`.
- **Back edge:** the I2C ports J7 and J8, the outside button's J6, and boxes to tick for a 5 V or a 12 V board. Behind them are the I2C ports' resistors and surge protectors.
- **Under the Pico:** U1, C2, D2 and 15 resistors, all low. `pixel-hub.kicad_dru` lets those, and no others, overlap the Pico's outline.
- **Power** runs from J1 on the left edge through Q1 to VSUP in the middle, then to PS1, JP1 and, along the row below SW1, to J5. The 5 V side leaves JP1 to the right and runs along the front edge to the pixel ports, D1 and C1.
- **Front edge:** pixel ports 1 to 3, then the PWM port with C3 and Q2 behind it. J5's latch faces the edge, where its body reaches about 0.1 mm past the board and a mated plug about 2 mm.
- **Right:** SW1, with D3 in front of it.
- **Power copper:** wide areas on the top. The narrowest part of the supply side is 2.7 mm (5 A), and of the 5 V side 1.7 mm (3 A). By the usual IPC-2221 estimate, that is about 10 °C of heating at those currents on 1 oz copper.
- **Ground:** the bottom is one ground area, crossed only by signal traces, the longest about 38 mm. The top has ground only around J1's ground pin, D1 and C1, D4 and C5, Q2 and C3, where parts carry real current, and around U1 and C2, which need a short path between them. Vias join it to the bottom there. The rest of the top is left bare on purpose, so that OSH Park's black After Dark board looks black. There is no copper under the Pico's antenna.
- **PS1, C1, C3 and C5** have no other part's traces under them, as their makers advise. PS1's ground pin joins the bottom ground through four spokes.
- **Keep-outs on the board** stop traces under PS1 and under the four screw heads, and all copper by the antenna. Non-ground copper is at least 3.6 mm from each screw's centre, so an M3 washer (7 mm) clears it.
- **C1, C3 and C5** join their power areas through spokes, so an iron can heat the pads in the 3 s Panasonic allows. Q2 has drain copper on both sides to spread its heat.
- **Soldering order:** everything under the Pico before the Pico's sockets, and PS1 last.
- **After any reroute or fill change,** check that no ground via lands on a cut-off piece of ground, and that U1's ground pin still has a short path to C2. KiCad's check catches neither.
- **Sizes:** signal traces 0.25 mm, gaps at least 0.2 mm, vias 0.6 mm with a 0.3 mm drill, inside OSH Park's 2-layer limits, which are set in the project.
- **How it was routed:** by a throwaway script (not kept), then checked in KiCad. Edit it in KiCad from here.
- **KiCad's design rules check:** no errors, nothing unconnected, and it matches the schematic. The 20 warnings are printed outlines and labels.
- **The bottom's artwork** (2026-12-31) is white silkscreen only: Frontier Robotics' robot, 42 mm tall or wide at most, with the board's name, revision and maker below it, and "co-designed with Claude" at the back edge. The robot is traced from [their icon](https://github.com/FrontierRobotics/frontier-robotics), with the tire bottoms drawn in where the icon's round window cuts them off. It stays 0.3 mm off the solder joints. If a through-hole part moves, trim the artwork again. `render/board-bottom.png` shows it.
- **Why it isn't smaller:** the Pico sets the width. C1 and D1 under the Pico would save about 3.5 mm, and parts on the bottom about 10 mm (estimates), for two-sided soldering and a broken-up ground.
- **Not checked:** OSH Park's rules for J1's plated slots.
- **Before ordering:** print the board 1:1 on paper and lay the real parts on it.

## Lessons for future boards
Symbols and libraries
- Look for a library part with the same pinout before drawing a symbol. `IRF7404` served for an SO-8 P-FET, so the spike's custom symbol and its library warning went away.
- `Device:D_TVS` is drawn bidirectional. For a unidirectional TVS, borrow one such as `Diode:SMAJ5.0A`.
- Symbols that use `(extends ...)` (`74AHCT125`) must be flattened into `lib_symbols`. The multi-unit form then loads and passes ERC.
- KiCad may number a switch's pads differently from the maker. Which terminals are joined decides whether the button works, so check it on the maker's drawing.
- A same-named footprint is not a fit. Compare pad spacing with the part record (J1 failed, and got its own; the fuse holder, since removed, passed).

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
