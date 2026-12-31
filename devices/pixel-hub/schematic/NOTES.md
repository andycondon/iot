# Pixel hub v1.0

A Raspberry Pi Pico 2 W board that takes a 5 to 12 V supply and drives three ports of addressable lights (pixels), one PWM port for a light, sign or small pump, and two I2C ports for temperature and humidity probes.

- `pixel-hub.kicad_sch` and `pixel-hub.kicad_pcb` are the source. Open `pixel-hub.kicad_pro` in KiCad 10.
- `pixel-hub.circuit.yaml` is the intended circuit, which `sparky check` compares the schematic with.
- `pixel-hub.pretty/` holds the board's own footprints, found through `fp-lib-table`. Every symbol comes from KiCad's libraries.
- `render/` has pictures of the schematic and the board. J1, SW1 with its cap, D3, PS1 and J5 are plain blocks in them, because KiCad has no 3D model for those parts.
- `check-cases/` has broken schematics for testing a schematic check.

## Before ordering

- [ ] Print the board 1:1 on paper and lay the real parts on it.
- [ ] Check the sign's voltage, current and plug against J5.
- [ ] Check D7's ratings against its datasheet. They are from distributors' listings so far.
- [ ] Check the probe's wire order against J7 and J8.
- [ ] Measure the 12 V supply with no load: under 14 V, centre pin positive.
- [ ] Check J1's three plated slots in OSH Park's preview. Its rules for them are unconfirmed.

## Building it for a supply

| | 12 V supply | 5 V supply |
| --- | --- | --- |
| PS1 and C5 | fitted | left out |
| JP1 | shunt on 1-4 | shunt on 3-6, or wire links 3-5 and 4-6 |
| 5 V comes from | PS1, which needs 6.5 V or more | the supply itself |

Every other part is the same on both.

- **JP1 takes one double-wide shunt,** so its two rows move together. On a 12 V board an ordinary shunt across pins 1 and 3 can stand in. **Never fit two:** one on each side would put the supply on the 5 V side.
- **Never put more than 5 V in with JP1 on 3-6.** It would destroy the Pico and the pixels.
- **Solder** everything under the Pico before the Pico's sockets, D7 before J5, and PS1 after the other power parts.

## Using it

- **The supply side and ground carry up to 5 A in all,** shared by the PWM port and the pixels.
- **Pixel ports (J2 to J4)** are rated 3 A and have no fuse. On a 12 V board, PS1 can put about 7 A into a partial short without the supply cutting out. Where a board runs unattended, put an inline fuse in the pixel cable's 5 V wire, close to the board: about 2 A for a pixel stick, 4 A for a 1 m strip.
- **The PWM port (J5)** gives the supply's voltage, and Q2 switches its negative side: pin 1 is the switched negative, pin 2 the supply (+). The connector is rated 10 A with 16 AWG wire. D7 sits across it, so it can also run a brushed motor, such as a small pump, a relay or a solenoid, up to 3 A. Switch anything with its own electronics, such as a brushless pump or a USB mister, fully on or off, with no PWM. The port gives the supply's voltage, so a 5 V device needs a board on a 5 V supply.
- **Run the PWM at about 500 Hz, and not above 1 kHz.** The switched current also flows through C3 and C5, rated about 370 mA of ripple as a pair. In a rough simulation at 12 V, half brightness and 500 Hz, a 3 A light puts 160 to 240 mA through them and a 5 A light 270 to 410 mA, so a light that size needs another look. At 1 kHz the figures are about 1.4 times these.
- **The I2C ports (J7 on I2C0, J8 on I2C1)** are ground, 3.3 V, SDA, SCL. Use probes on 3.3 V only: a probe's pull-up resistors go to its supply, and 5 V there would reach the Pico's pins. Each port has its own bus, so two probes with the same address don't clash. Run them at 100 kHz: with 1.5 m of cable the lines rise too slowly for 400 kHz.
- **SW1 and J6** (a button in a case) are in parallel. Use either or both.

### Pins for the firmware

| Pin | Use |
| --- | --- |
| GP0, GP1, GP2 | pixel ports 1, 2, 3 |
| GP4, GP5 | J7: I2C0 SDA, SCL |
| GP6, GP7 | J8: I2C1 SDA, SCL |
| GP15 | button, low when pressed, with the Pico's own pull-up |
| GP16, GP17 | indicator red, green; both make amber |
| GP18 | PWM port |

- Turn off the Pico SDK's default serial output on GP0 and GP1, or it sends boot text into port 1's pixels.
- Keep GP15 an input. The button joins it straight to ground.

## Why the circuit is like this

- **C1, C3 and C5 are small on purpose.** Plugging in a live 12 V supply charges them through Q1, whose pulse rating is 65 A. The simulated worst case is 59 A.
- **C4 keeps Q1 off** when a 12 V supply is plugged in the wrong way round. Without it, Q1 switches on for a moment.
- **R2 to R5 hold the data lines low** while the Pico boots. R12 keeps Q2 off when the 5 V side has no power.
- **U1's fourth channel drives Q2's gate at 5 V,** so one buffer chip does both jobs.
- **D7 gives a motor's current a path when Q2 switches off.** Without it, the voltage across Q2 would rise until Q2 broke down.
- **J5 is a keyed JST VH connector,** so that a pixel plug can't be pushed onto it.

## Symbols and footprints that aren't an exact match

These use a KiCad symbol or footprint made for another part, or one drawn for this board.

| Ref | Used | Why it fits |
| --- | --- | --- |
| Q1 | `Transistor_FET:IRF7404` symbol | same SO-8 pins as the FDS6679AZ: 1-3 S, 4 G, 5-8 D |
| Q2 | `Transistor_FET:IRF7403` symbol | same SO-8 pins as the FDS6690A: 1-3 S, 4 G, 5-8 D |
| U1 | `74xx:74AHCT125` symbol | same pins as the SN74LV4T125 |
| D1, D4 | `Diode:SMAJ5.0A` symbol, `D_SMB` footprint | a one-way TVS with pin 1 the cathode, for the SMBJ5.0A and SMBJ13A |
| D7 | `Device:D_Schottky` symbol, `Diode_SMD:D_SMA` footprint | pin 1 is the cathode, the striped end |
| D3 | `Device:LED_Dual_KAKA` symbol, `pixel-hub:Vishay_VLMKG3400_PLCC-4` | 1 red cathode (the notched corner), 2 red anode, 3 green cathode, 4 green anode. The pads are the larger ones Vishay gives for wave soldering, to leave room for an iron |
| D5, D6 | `Power_Protection:SP0502BAHT` symbol | same pins as the SP0502BAHTG: 1 and 2 the lines, 3 ground |
| A1 | `RaspberryPi_Pico_W` symbol | same pins as the Pico 2 W. AGND (pin 33) is a power input in this sheet's copy, so it can join GND |
| PS1 | `Converter_DCDC:TSR_1-2450` symbol, KiCad's footprint for the 2 A TSR 2 | the TSR 3-2450N has the same body and pins: input, ground, output |
| J1 | `pixel-hub:Switchcraft_RAPC722X` | drawn from the maker's layout, since KiCad's barrel jack is 6.0 mm between end terminals, not 6.25 mm. Measured on a real jack: pad 1 (rear) is the centre pin, pad 2 (front) the sleeve. Pad 3 isn't connected |
| SW1 | `Switch:SW_MEC_5G` symbol, `pixel-hub:Omron_B3F-40xx` | KiCad's footprint, renumbered the way Omron numbers the B3F-4050: 1 and 2 are joined, 3 and 4 are joined |
| C1, C3, C5 | `CP_Elec_6.3x7.7`, `CP_Elec_5x5.8` | within 0.3 mm of Panasonic's land pattern |

## Board layout

52 by 65 mm, two layers, for OSH Park's After Dark. The Pico sets the width.

- **Back edge:** J7, J8, J6 and the tick boxes for a 5 V or 12 V board.
- **Left:** J1. Power runs from it through Q1 to the middle, then to PS1, JP1 and, below SW1, to J5.
- **Right:** SW1, with D3 in front of it.
- **Front edge:** pixel ports 1 to 3, then J5 with C3 and Q2 behind it. A mated J5 plug reaches about 2 mm past the edge.
- **Under the Pico,** which stands about 11 mm up on its sockets: only the low parts that `pixel-hub.kicad_dru` lists.
- **On the bottom:** D7, behind J5's pins, with its stripe toward pin 2. It is the only part there.
- **Ground:** the bottom is one ground area, crossed only by signal traces and the copper that joins D7 to J5. The top has ground only where parts carry real current and around U1 and C2. The rest of the top is bare so that After Dark looks black.
- **Artwork:** the bottom has the board's name and version, the maker, and Frontier Robotics' robot, traced from [their icon](https://github.com/FrontierRobotics/frontier-robotics), in white silkscreen.

### If you change the layout

- Keep C2 close to U1's supply pins, R6 to R8 close to U1's outputs, C5 close to PS1's input, C3 close to J5 and Q2, and D7 close to J5. Keep the copper to C3 and C5 even, since they share the ripple.
- Keep the supply side at least 2.7 mm wide (5 A) and the 5 V side at least 1.7 mm (3 A). By the usual IPC-2221 estimate, that is about 10 °C of heating on 1 oz copper.
- Keep Q2's drain copper on both sides, to spread its heat.
- Keep C1, C3 and C5 joined to their power areas through spokes, so an iron can heat the pads in the 3 s Panasonic allows.
- Run no other part's traces under PS1, C1, C3 or C5, as their makers advise.
- Keep all copper away from the Pico's antenna, and other copper than ground 3.6 mm from each screw's centre, to clear an M3 washer.
- Keep the Pico's USB end at the board's edge with BOOTSEL uncovered, J1's face on the edge, and room around SW1's 12 mm cap.
- Check that no ground via lands on a cut-off piece of ground, and that U1's ground pin still has a short path to C2. KiCad's check catches neither.
- If a through-hole part moves, keep the artwork 0.3 mm off its solder joints.

## Checks

Run all of these after a change:

| Check | Expect |
| --- | --- |
| `kicad-cli sch erc --severity-all pixel-hub.kicad_sch` | no violations |
| `kicad-cli pcb drc --severity-all --schematic-parity pixel-hub.kicad_pcb` | no errors, nothing unconnected, no difference from the schematic. 20 warnings, all about printed outlines and labels |
| `sparky check` | no differences |
| `python3 ../simulation/simulate.py` | every check passes |

A new part, test point or mounting hole needs an entry in `pixel-hub.circuit.yaml` too.
