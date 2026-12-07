package main

import (
	"fmt"
	"os"
	"sort"
	"strconv"
	"strings"

	"gopkg.in/yaml.v3"
)

// Pin types. gpio is a bidirectional pin that may be left unconnected;
// module is a module-internal pin that is ignored when unconnected.
const (
	PowerIn  = "power_in"
	PowerOut = "power_out"
	Input    = "input"
	Output   = "output"
	Passive  = "passive"
	Bidir    = "bidirectional"
	GPIO     = "gpio"
	Module   = "module"
)

type Pin struct {
	Num  string
	Name string
	Type string
}

type Part struct {
	Ref       string            `yaml:"-"`
	Value     string            `yaml:"value"`
	Footprint string            `yaml:"footprint"`
	PartID    string            `yaml:"part"` // ai-workspace part record id, if any
	Role      string            `yaml:"role"` // "series" (2-pin, passes a signal) or "shunt" (ignored for drive/load)
	IC        bool              `yaml:"ic"`   // needs a decoupling capacitor
	RawPins   map[string]string `yaml:"pins"` // "14": "VCC power_in"
	Pins      []Pin             `yaml:"-"`
}

type Circuit struct {
	Name     string              `yaml:"name"`
	Parts    map[string]*Part    `yaml:"parts"`
	Nets     map[string][]string `yaml:"nets"`     // net -> ["U1.14", ...]
	NC       []string            `yaml:"nc"`       // pins explicitly not connected
	Static   []string            `yaml:"static"`   // nets held at a level by a passive (driver check waived)
	External []string            `yaml:"external"` // nets whose source is a part not yet added (driver check waived)
}

func Load(path string) (*Circuit, error) {
	b, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var c Circuit
	if err := yaml.Unmarshal(b, &c); err != nil {
		return nil, err
	}
	for ref, p := range c.Parts {
		p.Ref = ref
		for num, spec := range p.RawPins {
			f := strings.Fields(spec)
			if len(f) != 2 {
				return nil, fmt.Errorf("%s pin %s: want \"NAME type\", got %q", ref, num, spec)
			}
			p.Pins = append(p.Pins, Pin{Num: num, Name: f[0], Type: f[1]})
		}
		sort.Slice(p.Pins, func(i, j int) bool { return numLess(p.Pins[i].Num, p.Pins[j].Num) })
	}
	return &c, nil
}

func numLess(a, b string) bool {
	x, e1 := strconv.Atoi(a)
	y, e2 := strconv.Atoi(b)
	if e1 == nil && e2 == nil {
		return x < y
	}
	return a < b
}

func (c *Circuit) SortedRefs() []string {
	var r []string
	for k := range c.Parts {
		r = append(r, k)
	}
	sort.Slice(r, func(i, j int) bool { return refLess(r[i], r[j]) })
	return r
}

func refLess(a, b string) bool {
	pa, na := splitRef(a)
	pb, nb := splitRef(b)
	if pa != pb {
		return pa < pb
	}
	return na < nb
}

func splitRef(r string) (string, int) {
	i := 0
	for i < len(r) && (r[i] < '0' || r[i] > '9') {
		i++
	}
	n, _ := strconv.Atoi(r[i:])
	return r[:i], n
}

func (c *Circuit) SortedNets() []string {
	var r []string
	for k := range c.Nets {
		r = append(r, k)
	}
	sort.Strings(r)
	return r
}

// SplitPin splits "U1.14" into ref and pin number.
func SplitPin(s string) (string, string) {
	i := strings.LastIndex(s, ".")
	if i < 0 {
		return s, ""
	}
	return s[:i], s[i+1:]
}

func (p *Part) Pin(num string) *Pin {
	for i := range p.Pins {
		if p.Pins[i].Num == num {
			return &p.Pins[i]
		}
	}
	return nil
}
