S=/private/tmp/claude-501/s/434357716380/scratchpad
D=/Users/acondon/dev/github.com/andycondon/iot/.worktrees/pixel-hub-schematic/devices/pixel-hub/schematic
python3 $S/gen.py || exit 1
kicad-cli sch upgrade --force $D/pixel-hub.kicad_sch 2>/dev/null
kicad-cli sch erc --severity-all -o $S/erc.rpt $D/pixel-hub.kicad_sch; cat $S/erc.rpt 2>/dev/null
kicad-cli sch export netlist --format kicadxml -o $S/net.xml $D/pixel-hub.kicad_sch 2>/dev/null
python3 $S/cmp.py
mkdir -p $D/render
kicad-cli sch export svg -o $D/render $D/pixel-hub.kicad_sch 2>/dev/null
bash $S/render.sh
