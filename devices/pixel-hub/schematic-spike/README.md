# Pixel hub schematic spike

A spike that tries four ways of laying out the pixel hub schematic as the design becomes known. Its result is a finding in the ai-workspace graph saying which approach to take. Nothing here is the board's design: the real schematic starts in its own folder once an approach is chosen.

| Folder | Approach |
| --- | --- |
| `text-model/` | The circuit as text (parts, pins, nets), with a small Go model that checks it and emits KiCad files |
| `existing-tool/` | An existing circuit-description tool, chosen after a survey |
| `direct-edit/` | An agent editing KiCad's own `.kicad_sch` text directly |
| `mcp/` | An agent driving KiCad through the `kicad-mcp-pro` MCP server |

KiCad 10.0.8. `kicad-cli sch erc` and `kicad-cli sch export netlist` are the shared check that a result opens and is wired as described.

## The test circuit

This is the pixel hub as its working positions stand on 2026-12-07. It is test data only: values such as the pulldown and LED resistors are placeholders, not choices.

Part data comes from the ai-workspace graph's part records (`part_1035qe` for the buffer, `part_53jsha` for the jack) and the part findings that hold pin numbers. Parts with no part record yet: everything except the buffer, the jack and the RP2350 chip.

### Parts

| Ref | Part | Pins used (number name) | Footprint (spike's choice) |
| --- | --- | --- | --- |
| J1 | Switchcraft RAPC722X barrel jack, 5.5 x 2.1 mm, center positive | 1 tip (+), 2 sleeve (GND), 3 switch (not connected) | `Connector_BarrelJack:BarrelJack_Switchcraft_RAPC722X_Horizontal` or nearest |
| F1 | Littelfuse 0218005, 5 A time-lag, 5 x 20 mm, in a Littelfuse 656 holder | 1, 2 | `Fuse:Fuseholder_Cylinder-5x20mm_Schurter_0031_8201_Horizontal_Open` or nearest |
| Q1 | onsemi FDS6679AZ P-channel MOSFET, SO-8 | 1, 2, 3 S; 4 G; 5, 6, 7, 8 D | `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm` |
| R1 | 100 kohm, Q1 gate to ground | 1, 2 | `Resistor_SMD:R_0805_2012Metric` |
| D1 | Littelfuse SMBJ5.0A unidirectional TVS | 1 K (cathode), 2 A (anode) | `Diode_SMD:D_SMB` |
| C1 | KEMET ESY 1000 uF 16 V electrolytic | 1 +, 2 - | `Capacitor_THT:CP_Radial_D10.0mm_P5.00mm` |
| D2 | ST 1N5819 Schottky, rail to the Pico's VSYS | 1 K, 2 A | `Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal` |
| U1 | TI SN74AHCT125 quad buffer | 1 1OE, 2 1A, 3 1Y, 4 2OE, 5 2A, 6 2Y, 7 GND, 8 3Y, 9 3A, 10 3OE, 11 4Y, 12 4A, 13 4OE, 14 VCC | `Package_SO:SOIC-14_3.9x8.7mm_P1.27mm` (the D/DR package, picked from the record's eight) |
| C2 | 0.1 uF, beside U1 | 1, 2 | `Capacitor_SMD:C_0805_2012Metric` |
| A1 | Raspberry Pi Pico 2 W on female headers | 1 GP0, 2 GP1, 3 GND, 4 GP2, 5 GP3, 20 GP15, 21 GP16, 38 GND, 39 VSYS | `Module:RaspberryPi_Pico_Common_THT` or nearest |
| R2 to R5 | 10 kohm pulldowns on U1's 1A to 4A | 1, 2 | `Resistor_SMD:R_0805_2012Metric` |
| R6 to R9 | 330 ohm series resistors on U1's 1Y to 4Y | 1, 2 | `Resistor_SMD:R_0805_2012Metric` |
| J2 to J5 | Pixel ports 1 to 4, 3-pin 2.54 mm male header | 1 DATA, 2 5V, 3 GND | `Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical` |
| J6 | Button, 2-pin 2.54 mm male header | 1 BTN, 2 GND | `Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical` |
| D3 | Indicator LED | 1 K, 2 A | `LED_SMD:LED_0805_2012Metric` |
| R10 | 330 ohm, LED series resistor | 1, 2 | `Resistor_SMD:R_0805_2012Metric` |

### Nets

| Net | Connects |
| --- | --- |
| VIN | J1.1, F1.1 |
| VFUSED | F1.2, Q1.5, Q1.6, Q1.7, Q1.8 (drain, toward the input) |
| +5V | Q1.1, Q1.2, Q1.3 (source, toward the rail), D1.1 (K), C1.1 (+), D2.2 (A), U1.14, C2.1, J2.2, J3.2, J4.2, J5.2 |
| GATE | Q1.4, R1.1 |
| VSYS | D2.1 (K), A1.39 |
| GND | J1.2, R1.2, D1.2 (A), C1.2 (-), U1.7, C2.2, U1.1, U1.4, U1.10, U1.13 (every OE tied low, always enabled), A1.3, A1.38, R2.2, R3.2, R4.2, R5.2, J2.3, J3.3, J4.3, J5.3, J6.2, D3.1 (K) |
| PORT1_IN | A1.1 (GP0), U1.2 (1A), R2.1 |
| PORT2_IN | A1.2 (GP1), U1.5 (2A), R3.1 |
| PORT3_IN | A1.4 (GP2), U1.9 (3A), R4.1 |
| PORT4_IN | A1.5 (GP3), U1.12 (4A), R5.1 |
| PORT1_Y | U1.3 (1Y), R6.1 |
| PORT2_Y | U1.6 (2Y), R7.1 |
| PORT3_Y | U1.8 (3Y), R8.1 |
| PORT4_Y | U1.11 (4Y), R9.1 |
| PORT1_DATA | R6.2, J2.1 |
| PORT2_DATA | R7.2, J3.1 |
| PORT3_DATA | R8.2, J4.1 |
| PORT4_DATA | R9.2, J5.1 |
| BTN | A1.20 (GP15, internal pull-up in firmware), J6.1 |
| LED_DRIVE | A1.21 (GP16), R10.1 |
| LED_A | R10.2, D3.2 (A) |

Pico pins not listed are left unconnected; those are the module's own pins, not inputs on the board.

## Variants

Each approach tries the same variants and reports what its checks said, by part and pin or net.

1. **Clean:** the circuit above, with no faults. The checks should report nothing. Report anything they do say.
2. **Faults:** the clean circuit with these four deliberate faults:
   - **Unconnected power pin:** U1.14 (VCC) is taken off +5V and left unconnected.
   - **Floating unused input:** U1.13 (4OE) is taken off GND and left unconnected.
   - **Net with no driver:** A1.2 (GP1) is taken off PORT2_IN. U1.5 (2A) then has only the pulldown R3: a load with no driver.
   - **Footprint that differs from the part record:** U1's footprint is `Package_TO_SOT_SMD:SOT-23-5`, which is not one of the record's packages.
3. **Incomplete:** only A1, U1, C2, R2, R6 and J2, with PORT1_IN, PORT1_Y and PORT1_DATA, and +5V and GND on U1, C2 and J2 only. The checks should report faults in what is there, and not demand the parts that haven't been added yet (the power input, the other ports).
4. **Moved net:** the clean circuit with pixel port 1's input moved from A1.1 (GP0) to A1.6 (GP4). Measure whether this shows as a small text difference and whether the drawing shows it.
5. **Added part (direct edit and MCP):** starting from the incomplete variant, an agent adds pixel port 2 (R3, R7, J3 and the PORT2_* nets). Report whether the result opens in KiCad, whether the connections are right, and what the agent got wrong.

## What each approach reports

- **Output:** what it produced, whether KiCad opens it (`kicad-cli sch erc` runs, and the KiCad app opens it if checked), and what went wrong where it doesn't.
- **Effort:** how much effort it took (time, tokens or turns, what had to be learned).
- **Moved net:** whether the change showed as a small text difference, and whether the drawing showed it.
- **Checks:** which of these it could do on each variant: every pin accounted for, every net has a driver and a load, power pins connected, unused inputs held at a level, decoupling beside each chip, footprints match the part record's package.
- **Part data:** whether pin names and the footprint came from the part data, and whether a pin name missing from the part data was reported.
- **A part with no record:** for example the fuse. Was it reported as missing a record, not as a pin fault?
- **The quad's several packages:** how the footprint was chosen, or whether the choice was reported as missing.
- **What it learned:** what the pass learned that changes requirements or the bill of materials ("nothing" when nothing changed).
- **Source of truth:** which file is the source, and what happens to edits made in the KiCad app when the drawing is generated again.
