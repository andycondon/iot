# Schematic check cases

Two broken copies of `../pixel-hub.kicad_sch`, both saved by KiCad 10 on 2026-12-27 while moving one part. They are test cases for a check that compares a schematic's nets with the intended ones. Don't build from them. The good version to compare against is `../pixel-hub.kicad_sch` as committed in 2d851d3.

| Case | What happened | Nets that differ | What KiCad's electrical check says |
| --- | --- | --- | --- |
| `dragged-pico/` | The Pico (A1) was moved and KiCad rerouted its wires across neighbouring pins | PORT1_IN to PORT4_IN become one net of 14 pins, which also takes in A1.30 (RUN) and A1.37 (3V3_EN) | 1 warning, naming PORT1_IN and PORT2_IN only |
| `undone-drag/` | The move was undone and saved, and one wire was left missing: (165.1, 104.14) to (160.02, 104.14) | A1.4 is no longer on PORT3_IN | 2 errors: the PORT3_IN label and A1 pin 4 aren't connected |

Why the wire was missing after the undo isn't known.

Each folder also has `netlist.xml`, what `kicad-cli sch export netlist --format kicadxml` (KiCad 10.0.8) gives for that schematic, so the cases can be used on a machine without KiCad. `good/` has only the netlist: its schematic is `../pixel-hub.kicad_sch` as committed in 2d851d3. R10 changed from 330 to 1k after these were saved, so against the current circuit file each case also differs in that value. The local folder path in each file's `<source>` was shortened.
