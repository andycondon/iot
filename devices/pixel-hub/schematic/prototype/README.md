# Prototype generator (reference only)

The throwaway script that first wrote `pixel-hub.kicad_sch`, kept as reference for a future text-to-KiCad program. It is not the source: `pixel-hub.kicad_sch` is.

- `gen.py`: places symbols, wires, labels, no-connect flags and regions, computing each pin's end from KiCad's library symbol. Layout is coordinates in code, on a 1.27 mm grid.
- `sx.py`: reads a symbol and its pins out of KiCad's installed libraries.
- `cmp.py`: compares the exported netlist with the nets table in [the first experiment's README](https://github.com/andycondon/iot/blob/816b84e/devices/pixel-hub/schematic-spike/README.md), since deleted from the repo.
- `check.sh`, `render.sh`: ERC, netlist export and SVG/PNG render.

Paths are hard-coded to the scratch folder and worktree it ran in; it won't run as is.
