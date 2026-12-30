# Pixel hub simulations

These simulate the board's power input, the data lines to the pixels and the indicator LED, and check the results against the parts' limits. Run them after changing the schematic:

    python3 simulate.py

It takes about ten seconds and needs KiCad 10 and Python 3, with nothing else to install. It uses the ngspice simulator that comes with KiCad. If KiCad isn't in `/Applications`, set `NGSPICE_LIB` to its `libngspice` file. `kicad-cli` has to be on `PATH`. It has been run on a Mac, and on Linux with the ngspice library from KiCad's own Docker image.

It exits 0 when every check passes, 1 when one fails, and 2 when it can't run.

## What comes from the drawing

The resistor and capacitor values and the part numbers are read from `../schematic/pixel-hub.kicad_sch`, so a change there changes the simulation. It stops, rather than simulate the wrong board, when:

- pins that the simulated circuits treat as joined aren't, or two of those nets have become one;
- a part number has no model in `models.py`.

It doesn't replace `sparky check`, which compares the drawing with the intended circuit.

## What is written by hand

- **The simulated circuits**, in `simulate.py`. They aren't converted from the drawing, so a part added to one of these nets isn't simulated until someone adds it.
- **The converter isn't simulated.** With the jumper on 12V, only the supply side is.
- **The models**, in `models.py`, fitted to the makers' datasheets.
- **Estimates of what isn't on the board or in a datasheet:** the supply's output capacitance and resistance, the cables, the jack's contact, the pixel input's capacitance (5 to 40 pF), and the output resistance of the buffer (15 to 40 ohms) and of the Pico's pins.

## The notes it prints

Two things are outside what the board is designed to survive, so they are printed as notes and never pass or fail:

- **A reversed supply while the board is still charged.** The MOSFET is still on, and up to about 120 A flows from a 12 V supply. Test reverse polarity before the board has ever been powered, or check that the supply side is below 0.5 V first.
- **A 9 V or 12 V supply with the jumper on 5V.** The pixels and the Pico get more than their 5.5 V limit, and the TVS diode overheats.

## What it can't show

The PWM light output, the probe ports, the converter, or anything about the layout, soldering, heat over time or Wi-Fi, or whether the supply trips for a moment when it's plugged in live. It supports testing the first board, and doesn't replace it.

`ngspice.py` and `drawing.py` know nothing about this board, so another board can use them.
