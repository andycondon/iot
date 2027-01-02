# Pixel hub v1.1

A Raspberry Pi Pico 2 W board that takes a 5 V supply and drives three ports of addressable lights (pixels) and one PWM port for a 5 V light, sign or small pump.

- `pixel-hub.kicad_sch` and `pixel-hub.kicad_pcb` are the source. Open `pixel-hub.kicad_pro` in KiCad 10.
- `pixel-hub.circuit.yaml` is the intended circuit, which `sparky check` compares the schematic with.
- `pixel-hub.pretty/` holds the board's own footprints, found through `fp-lib-table`. Every symbol comes from KiCad's libraries.
- `render/` has pictures of the schematic, the board with its parts, and the bare board (`board-bare-top.png` and `board-bare-bottom.png`). J1, SW1 with its cap and D3 are plain blocks in them, because KiCad has no 3D model for those parts.
- `check-cases/` has broken schematics for testing a schematic check.

v1.0, a larger board for a 5 to 12 V supply with two I2C ports, is in this repository's history. It was never made.

## Before ordering

- [ ] Print the board 1:1 on paper and lay the real parts on it.
- [x] Measure what the sign gets from its own dimmer: 4.4 V and 1.3 A at full brightness, dimmed by PWM at about 15 kHz. Red is positive.
- [ ] Check J1's three plated slots in OSH Park's preview. Its rules for them are unconfirmed.

## Using it

- **5 V only, centre pin positive.** A higher voltage would destroy the Pico and the pixels.
- **Plug the supply into the board first, and into the wall last.** The supply then brings its voltage up slowly and there is no surge. The board is designed to survive the other order too. To switch off, unplug from the wall first.
- **The ports share the supply.** With a 4 A supply, that is 4 A for the pixels, the PWM port and the Pico together. The jack is rated 5 A.
- **Pixel ports (J2 to J4)** are data, 5 V, ground. They are rated 3 A and have no fuse. Where a board runs unattended, put an inline fuse in the pixel cable's 5 V wire, close to the board: about 2 A for a pixel stick, 4 A for a 1 m strip. A 4 A fuse protects the cable, not the 3 A header.
- **The PWM port (J5)** uses the same header: pin 1 is the switched negative, pin 2 is 5 V, pin 3 is ground. Connect a light between pins 1 and 2: the sign's black wire to pin 1 and its red wire to pin 2. With the black wire on pin 3, it would stay on at full brightness. It is rated 3 A. D4 sits across it, so it can also run a brushed motor, such as a small pump, a relay or a solenoid: up to 3 A at half speed or more, and up to 1.5 A at any speed. D4 carries the current while Q2 is off, so it runs hottest at low speeds. Switch anything with its own electronics, such as a brushless pump, fully on or off, with no PWM.
- **PWM speed:** 25 kHz for a light that is on camera or near a microphone, which is above hearing. 1 kHz for a motor or a light above 2.1 A. The switched current flows through C1 and C3, and they share it. In simulation at 25 kHz, a 2.1 A light with 1.5 A of pixels puts 468 mA of ripple through each, and each takes 570 mA. At 1 kHz, a 3 A light puts 276 mA, and each takes 510 mA.
- **At 25 kHz a light set below about 1% stays dark,** and every setting comes out about 1% low, since Q2 takes about a microsecond to switch. The firmware can add that back.
- **Cap the sign's brightness in the firmware,** at 75%. The board gives it nearly 5 V, where its own dimmer gives 4.4 V, so at 100% it would draw an estimated 1.7 to 1.9 A in place of 1.3 A, and run hotter.
- **A light and a pixel strip in each other's ports** won't work, but meet only 5 V, ground and a signal. Plug everything in with the power off.
- **SW1 and J6** (a button in a case) are in parallel. Use either or both. J6 takes a straight header, or a 90 degree one that points over the board's edge.

### Pins for the firmware

| Pin | Use |
| --- | --- |
| GP0, GP1, GP2 | pixel ports 1, 2, 3 |
| GP15 | button, low when pressed, with the Pico's own pull-up |
| GP16, GP17 | indicator red, green; both make amber |
| GP18 | PWM port |

- Turn off the Pico SDK's default serial output on GP0 and GP1, or it sends boot text into port 1's pixels.
- Keep GP15 an input. The button joins it straight to ground.

## Building it

Solder in this order, since later parts get in the way of earlier ones:

1. Everything under the Pico except C3, and Q1, Q2 and D3.
2. D1 and D4, the only parts on the underside. With the board turned over and the ports toward you, D4's stripe goes on the left, toward the nearer corner screw. The other way round it shorts the supply whenever Q2 is on. D1's stripe goes toward J1.
3. C3 and C1, then the Pico's sockets, the headers, J1 and SW1.

Then, before the Pico goes in:

1. With a meter, check that the underside's 5V and GND test points aren't shorted.
2. Plug in the supply. 5V to GND should read about 5 V, never a negative number.
3. Unplug it, and wait for the reading to fall below 0.5 V.
4. Put the screw in the middle hole.

**Plug in the Pico with its USB end on the left, above the power jack,** where the board says "USB". It also fits backwards, and that puts 5 V on one of its pins and can destroy it.

## Why the circuit is like this

- **Q1 blocks a reversed supply.** R1 holds its gate at ground.
- **R2 to R5 hold the data lines low** while the Pico boots. R12 keeps Q2 off if U1 isn't driving it.
- **C1 and C3 are a pair of ordinary electrolytics,** to share the PWM's ripple. A single low-resistance polymer capacitor could carry it, but in simulation it lets the 5 V side ring to 6.2 V when a live supply is plugged in.
- **U1's fourth channel drives Q2's gate at 5 V,** so one buffer chip does both jobs.
- **D2 keeps USB power off the 5 V rail.**
- **D4 gives a motor's current a path when Q2 switches off.** Without it, the voltage across Q2 would rise until Q2 broke down.
- **Parts are shared:** D2 and D4 are the same diode, every resistor is 470 Ω or 4.7 kΩ, and all four ports have the same header.

## Symbols and footprints that aren't an exact match

These use a KiCad symbol or footprint made for another part, or one drawn for this board.

| Ref | Used | Why it fits |
| --- | --- | --- |
| Q1 | `Transistor_FET:IRF7404` symbol | same SO-8 pins as the FDS6679AZ: 1-3 S, 4 G, 5-8 D |
| Q2 | `Transistor_FET:IRF7403` symbol | same SO-8 pins as the FDS6690A: 1-3 S, 4 G, 5-8 D |
| U1 | `74xx:74AHCT125` symbol | same pins as the SN74LV4T125 |
| D1 | `Diode:SMAJ5.0A` symbol, `D_SMB` footprint | a one-way TVS with pin 1 the cathode, for the SMBJ5.0A |
| D3 | `Device:LED_Dual_KAKA` symbol, `pixel-hub:Vishay_VLMKG3400_PLCC-4` | 1 red cathode (the notched corner), 2 red anode, 3 green cathode, 4 green anode. The pads are the larger ones Vishay gives for wave soldering, to leave room for an iron |
| A1 | `RaspberryPi_Pico_W` symbol | same pins as the Pico 2 W. AGND (pin 33) is a power input in this sheet's copy, so it can join GND |
| J1 | `pixel-hub:Switchcraft_RAPC722X` | drawn from the maker's layout, since KiCad's barrel jack is 6.0 mm between end terminals, not 6.25 mm. Measured on a real jack: pad 1 (rear) is the centre pin, pad 2 (front) the sleeve. Pad 3 isn't connected |
| SW1 | `Switch:SW_MEC_5G` symbol, `pixel-hub:Omron_B3F-40xx` | KiCad's footprint, renumbered the way Omron numbers the B3F-4050: 1 and 2 are joined, 3 and 4 are joined |
| C1, C3 | `CP_Elec_6.3x7.7` | within 0.3 mm of Panasonic's land pattern |

## Board layout

52 by 42.5 mm, two layers, for OSH Park's After Dark. The Pico sets the width.

- **Rear edge:** the Pico, along the whole edge, with its USB end on the left.
- **Under the Pico,** which stands about 11 mm up on its sockets: the low parts that `pixel-hub.kicad_dru` lists, one mounting hole, and the test points, which are labelled on the underside.
- **Left:** J1. Power runs from it through Q1 to C1 and the ports.
- **Right:** SW1, with J6 and D3 beside it.
- **Front edge:** pixel ports 1 to 3, then the PWM port, between the other two mounting holes.
- **Underside:** D1, below Q1, with its stripe toward J1, and D4, behind J5, with its stripe toward the nearer corner screw.
- **Ground:** the underside is one ground area, crossed by signal traces, the 5 V trace to the Pico, and the copper around D1 and D4. The top has ground only where parts carry real current and around U1 and C2. The rest of the top is bare so that After Dark looks black.
- **Artwork:** the underside has the board's name and version, the maker, and Frontier Robotics' robot, traced from [their icon](https://github.com/FrontierRobotics/frontier-robotics), in white silkscreen. The middle mounting hole is one of its eyes.

### If you change the layout

- Keep C2 close to U1's supply pins, R6 to R8 close to U1's outputs, and D4 close to J5.
- Keep the 5 V side at least 2.4 mm wide (4 A), its branches to the ports at least 1.7 mm (3 A), and the PWM port's copper at least 1.7 mm on both sides, D4's pad included. By the usual IPC-2221 estimate, that is about 10 °C of heating on 1 oz copper. No check catches a narrow spot, so look for one after refilling the copper.
- Keep C1 and C3 joined to their power areas through spokes or narrow copper, so an iron can heat the pads in the 3 s Panasonic allows.
- Run no other part's traces under C1 or C3, as their maker advises.
- C3 is the tallest part under the Pico, at up to 8 mm of the 11 mm there.
- Keep all copper away from the Pico's antenna, and other copper than ground 3.6 mm from each screw's centre, to clear an M3 washer.
- Keep the Pico's USB end at the board's edge with BOOTSEL uncovered, J1's face on the edge, and room around SW1's 12 mm cap.
- Check that no ground via lands on a cut-off piece of ground, and that U1's ground pin still has a short path to C2. KiCad's check catches neither.
- If a through-hole part moves, keep the artwork 0.3 mm off its solder joints. If the middle hole moves, the robot moves with it.

## Checks

Run all of these after a change:

| Check | Expect |
| --- | --- |
| `kicad-cli sch erc --severity-all pixel-hub.kicad_sch` | no violations |
| `kicad-cli pcb drc --severity-all --schematic-parity pixel-hub.kicad_pcb` | no errors, nothing unconnected, no difference from the schematic. 15 warnings, all about printed outlines and labels |
| `sparky check` | no differences |
| `python3 ../simulation/simulate.py` | every check passes |

A new part, test point or mounting hole needs an entry in `pixel-hub.circuit.yaml` too.
