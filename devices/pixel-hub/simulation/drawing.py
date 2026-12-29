"""Read parts and connections from the KiCad drawing, so a simulation can't drift away from the board."""
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ElementTree
from pathlib import Path


class DrawingError(Exception):
    pass


class Drawing:
    def __init__(self, schematic):
        with tempfile.TemporaryDirectory() as folder:
            netlist = Path(folder) / "netlist.xml"
            subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                            "-o", str(netlist), str(schematic)], check=True, capture_output=True)
            root = ElementTree.parse(netlist).getroot()
        self._values = {c.get("ref"): c.findtext("value") for c in root.iter("comp")}
        self._part_numbers = {c.get("ref"): f.text for c in root.iter("comp")
                              for f in c.iter("field") if f.get("name") == "MPN"}
        self._nets = [{f"{n.get('ref')}.{n.get('pin')}" for n in net.iter("node")}
                      for net in root.iter("net")]

    def value(self, ref):
        """The part's value as SPICE writes it: '1000uF 16V' becomes '1000u'."""
        text = self._values.get(ref) or ""
        match = re.match(r"(\d+(?:\.\d+)?)\s*([pnumkM]?)(?:F|Ω|ohm)?(?:\s|$)", text)
        if not match:
            raise DrawingError(f"{ref}'s value can't be read as a number: {text!r}")
        number, prefix = match.groups()
        return number + {"M": "meg"}.get(prefix, prefix)

    def model(self, ref, models):
        """The entry in models for the exact part number drawn. A swapped part has none until it's written."""
        part_number = self._part_numbers.get(ref)
        if part_number not in models:
            raise DrawingError(f"{ref} is {part_number}, and models.py has no model for it")
        return models[part_number]

    def require_connected(self, groups):
        """Stop unless every group of pins is one net, and no two groups share one."""
        found = []
        for name, pins in groups.items():
            nets = [net for net in self._nets if net & set(pins)]
            if len(nets) != 1 or not set(pins) <= nets[0]:
                raise DrawingError(f"{name}: these pins aren't all on one net: {', '.join(pins)}")
            if nets[0] in found:
                raise DrawingError(f"{name} is joined to another net the simulation keeps apart")
            found.append(nets[0])
