package main

import (
	"os"
	"path/filepath"
	"regexp"
	"strings"
)

// Record is what the model reads from an ai-workspace part record.
type Record struct {
	ID         string
	PartNumber string
	Pins       map[string]string // number -> name (empty when the record numbers no pins)
	Packages   []RecPackage
}

type RecPackage struct {
	Code string // D, PW ...
	Kind string // SOIC, SOP/TSSOP ...
	Pins string
}

// kicadPrefix maps a record package kind and pin count to a KiCad footprint name prefix.
var kicadPrefix = map[string]string{
	"SOIC":      "Package_SO:SOIC-%s",
	"SSOP":      "Package_SO:SSOP-%s",
	"TVSOP":     "Package_SO:TVSOP-%s",
	"PDIP":      "Package_DIP:DIP-%s",
	"SOP":       "Package_SO:SOP-%s",
	"SOP/TSSOP": "Package_SO:TSSOP-%s",
	"VQFN":      "Package_DFN_QFN:VQFN-%s",
	"WQFN":      "Package_DFN_QFN:WQFN-%s",
}

func (p RecPackage) Prefix() string {
	f, ok := kicadPrefix[p.Kind]
	if !ok {
		return ""
	}
	return strings.Replace(f, "%s", p.Pins, 1)
}

var (
	rowRe = regexp.MustCompile(`^\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|`)
	pkgRe = regexp.MustCompile(`(\w+) \(([^,)]+), (\d+)\)`)
	pnRe  = regexp.MustCompile(`(?m)^part_number: (.+)$`)
)

// LoadRecord reads graph/part/<id>.md under root. ok is false when there is no such record.
func LoadRecord(root, id string) (*Record, bool) {
	b, err := os.ReadFile(filepath.Join(root, "graph", "part", id+".md"))
	if err != nil {
		return nil, false
	}
	r := &Record{ID: id, Pins: map[string]string{}}
	text := string(b)
	if m := pnRe.FindStringSubmatch(text); m != nil {
		r.PartNumber = strings.TrimSpace(m[1])
	}
	inPins := false
	for _, line := range strings.Split(text, "\n") {
		if strings.HasPrefix(line, "| Pin | Name") {
			inPins = true
			continue
		}
		if inPins {
			if m := rowRe.FindStringSubmatch(line); m != nil {
				r.Pins[m[1]] = m[2]
			} else if !strings.HasPrefix(line, "|") {
				inPins = false
			}
		}
		if strings.HasPrefix(line, "- Packages, "+r.PartNumber+":") {
			for _, m := range pkgRe.FindAllStringSubmatch(line, -1) {
				r.Packages = append(r.Packages, RecPackage{Code: m[1], Kind: m[2], Pins: m[3]})
			}
		}
	}
	return r, true
}
