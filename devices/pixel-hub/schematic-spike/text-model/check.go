package main

import (
	"fmt"
	"sort"
	"strings"
)

type Finding struct {
	Level string // ERROR or NOTE
	Where string
	Msg   string
}

func (f Finding) String() string { return fmt.Sprintf("%-5s %-12s %s", f.Level, f.Where, f.Msg) }

func isDriver(t string) bool { return t == Output || t == PowerOut || t == Bidir || t == GPIO }
func isLoad(t string) bool   { return t == Input || t == PowerIn || t == Bidir || t == GPIO }

func Check(c *Circuit, root string) []Finding {
	var out []Finding
	add := func(l, w, m string, a ...any) { out = append(out, Finding{l, w, fmt.Sprintf(m, a...)}) }

	// pin -> net, and reference validity
	pinNet := map[string]string{}
	for _, n := range c.SortedNets() {
		for _, ps := range c.Nets[n] {
			ref, num := SplitPin(ps)
			p := c.Parts[ref]
			if p == nil {
				add("ERROR", ps, "net %s names part %s which is not in the circuit", n, ref)
				continue
			}
			if p.Pin(num) == nil {
				add("ERROR", ps, "net %s names pin %s which %s does not declare", n, num, ref)
				continue
			}
			if prev, dup := pinNet[ps]; dup {
				add("ERROR", ps, "pin is on two nets: %s and %s", prev, n)
			}
			pinNet[ps] = n
		}
		if len(c.Nets[n]) < 2 {
			add("ERROR", n, "net has only one pin")
		}
	}
	nc := map[string]bool{}
	for _, ps := range c.NC {
		nc[ps] = true
		if _, on := pinNet[ps]; on {
			add("ERROR", ps, "marked no-connect but also on net %s", pinNet[ps])
		}
	}

	// part records, pin names, footprints
	var noRec []string
	for _, ref := range c.SortedRefs() {
		p := c.Parts[ref]
		if p.PartID == "" {
			noRec = append(noRec, ref)
			continue
		}
		rec, ok := LoadRecord(root, p.PartID)
		if !ok {
			add("NOTE", ref, "part %s: no part record found", p.PartID)
			continue
		}
		if len(rec.Pins) == 0 {
			add("NOTE", ref, "record %s names no numbered pins (terminals only): pin names not checkable", p.PartID)
		}
		for _, pin := range p.Pins {
			if len(rec.Pins) == 0 {
				break
			}
			rn, ok := rec.Pins[pin.Num]
			if !ok {
				add("ERROR", ref+"."+pin.Num, "pin missing from record %s", p.PartID)
			} else if rn != pin.Name {
				add("ERROR", ref+"."+pin.Num, "name %s differs from record %s (%s)", pin.Name, p.PartID, rn)
			}
		}
		if len(rec.Packages) == 0 {
			add("NOTE", ref, "record %s lists no standard packages: footprint %s not checkable", p.PartID, p.Footprint)
			continue
		}
		var match []string
		var all []string
		for _, pk := range rec.Packages {
			all = append(all, pk.Code+"="+pk.Prefix())
			if pre := pk.Prefix(); pre != "" && strings.HasPrefix(p.Footprint, pre) {
				match = append(match, pk.Code)
			}
		}
		if len(match) == 0 {
			add("ERROR", ref, "footprint %s is not any package of record %s (%s)", p.Footprint, p.PartID, strings.Join(all, ", "))
		} else {
			add("NOTE", ref, "footprint %s chosen in text; matches record package %s", p.Footprint, strings.Join(match, "/"))
		}
	}
	if len(noRec) > 0 {
		add("NOTE", strings.Join(noRec, ","), "no part record")
	}

	// every pin accounted for
	for _, ref := range c.SortedRefs() {
		p := c.Parts[ref]
		for _, pin := range p.Pins {
			ps := ref + "." + pin.Num
			if _, on := pinNet[ps]; on || nc[ps] {
				continue
			}
			switch pin.Type {
			case GPIO, Module:
			case Input:
				add("ERROR", ps+" ("+pin.Name+")", "input unconnected and not marked no-connect: floating, not held at a level")
			case PowerIn, PowerOut:
				add("ERROR", ps+" ("+pin.Name+")", "power pin unconnected")
			default:
				add("ERROR", ps+" ("+pin.Name+")", "pin unconnected and not marked no-connect")
			}
		}
	}

	// driver and load per net group (series parts join the nets on their two sides)
	parent := map[string]string{}
	var find func(string) string
	find = func(x string) string {
		if parent[x] == "" || parent[x] == x {
			parent[x] = x
			return x
		}
		parent[x] = find(parent[x])
		return parent[x]
	}
	for n := range c.Nets {
		find(n)
	}
	for _, ref := range c.SortedRefs() {
		p := c.Parts[ref]
		if p.Role == "series" && len(p.Pins) == 2 {
			a, b := pinNet[ref+"."+p.Pins[0].Num], pinNet[ref+"."+p.Pins[1].Num]
			if a != "" && b != "" {
				parent[find(a)] = find(b)
			}
		}
	}
	waive := map[string]bool{}
	for _, n := range append(append([]string{}, c.Static...), c.External...) {
		waive[n] = true
	}
	type grp struct {
		nets           []string
		drivers, loads int
		waived         bool
	}
	groups := map[string]*grp{}
	for _, n := range c.SortedNets() {
		g := groups[find(n)]
		if g == nil {
			g = &grp{}
			groups[find(n)] = g
		}
		g.nets = append(g.nets, n)
		g.waived = g.waived || waive[n]
		for _, ps := range c.Nets[n] {
			ref, num := SplitPin(ps)
			p := c.Parts[ref]
			if p == nil || p.Pin(num) == nil || p.Role == "shunt" {
				continue
			}
			t := p.Pin(num).Type
			if isDriver(t) {
				g.drivers++
			}
			if isLoad(t) {
				g.loads++
			}
		}
	}
	var keys []string
	for k := range groups {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	for _, k := range keys {
		g := groups[k]
		where := strings.Join(g.nets, "+")
		if g.drivers == 0 && !g.waived {
			add("ERROR", where, "net has no driver (passives do not drive)")
		}
		if g.loads == 0 {
			add("ERROR", where, "net has no load")
		}
	}

	// decoupling: each IC needs a capacitor across its power_in nets
	for _, ref := range c.SortedRefs() {
		p := c.Parts[ref]
		if !p.IC {
			continue
		}
		var vcc, gnd string
		for _, pin := range p.Pins {
			if pin.Type == PowerIn {
				if strings.EqualFold(pin.Name, "GND") {
					gnd = pinNet[ref+"."+pin.Num]
				} else {
					vcc = pinNet[ref+"."+pin.Num]
				}
			}
		}
		if vcc == "" || gnd == "" {
			add("ERROR", ref, "decoupling not checkable: supply or ground pin has no net")
			continue
		}
		found := ""
		for _, r2 := range c.SortedRefs() {
			if !strings.HasPrefix(r2, "C") || len(c.Parts[r2].Pins) != 2 {
				continue
			}
			a, b := pinNet[r2+"."+c.Parts[r2].Pins[0].Num], pinNet[r2+"."+c.Parts[r2].Pins[1].Num]
			if (a == vcc && b == gnd) || (a == gnd && b == vcc) {
				found = r2
				break
			}
		}
		if found == "" {
			add("ERROR", ref, "no decoupling capacitor across %s and %s", vcc, gnd)
		}
	}
	return out
}
