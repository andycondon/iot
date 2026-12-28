S=/private/tmp/claude-501/s/434357716380/scratchpad
D=/Users/acondon/dev/github.com/andycondon/iot/.worktrees/pixel-hub-schematic/devices/pixel-hub/schematic
sed -e 's/width="419.9890mm" height="297.0022mm" viewBox="0.0000 0.0000 419.9890 297.0022"/width="420mm" height="420mm" viewBox="0 -61.5 420 420"/' $D/render/pixel-hub.svg > $S/sq.svg
rm -rf $S/ql; mkdir $S/ql; qlmanage -t -s 3200 -o $S/ql $S/sq.svg >/dev/null 2>&1
sips -c 2263 3200 $S/ql/sq.svg.png --out $D/render/pixel-hub.png >/dev/null
