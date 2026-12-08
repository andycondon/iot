package main

import (
	"crypto/sha1"
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

func uid(s string) string {
	h := sha1.Sum([]byte(s))
	return fmt.Sprintf("%x-%x-%x-%x-%x", h[0:4], h[4:6], h[6:8], h[8:10], h[10:16])
}

func kicadType(t string) string {
	switch t {
	case GPIO:
		return "bidirectional"
	case Module:
		return "passive"
	}
	return t
}

func f(v float64) string {
	return strings.TrimRight(strings.TrimRight(fmt.Sprintf("%.2f", v), "0"), ".")
}

const pitch = 2.54

func symName(p *Part) string { return "tm_" + p.Ref }

func libSymbol(p *Part, b *strings.Builder, prefix string) {
	n := len(p.Pins)
	bottom := -float64(n-1)*pitch - pitch
	fmt.Fprintf(b, "\t\t(symbol \"%s%s\"\n\t\t\t(exclude_from_sim no)\n\t\t\t(in_bom yes)\n\t\t\t(on_board yes)\n", prefix, symName(p))
	fmt.Fprintf(b, "\t\t\t(property \"Reference\" \"%s\" (at 0 %s 0) (effects (font (size 1.27 1.27))))\n", p.Ref[:1], f(pitch+1.27))
	fmt.Fprintf(b, "\t\t\t(property \"Value\" \"\" (at 0 %s 0) (effects (font (size 1.27 1.27))))\n", f(bottom-1.27))
	fmt.Fprintf(b, "\t\t\t(property \"Footprint\" \"\" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n")
	fmt.Fprintf(b, "\t\t\t(property \"Datasheet\" \"~\" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n")
	fmt.Fprintf(b, "\t\t\t(symbol \"%s_0_1\"\n\t\t\t\t(rectangle (start -7.62 %s) (end 7.62 %s) (stroke (width 0.254) (type default)) (fill (type background)))\n\t\t\t)\n", symName(p), f(pitch), f(bottom))
	fmt.Fprintf(b, "\t\t\t(symbol \"%s_1_1\"\n", symName(p))
	for i, pin := range p.Pins {
		fmt.Fprintf(b, "\t\t\t\t(pin %s line (at -10.16 %s 0) (length 2.54) (name \"%s\" (effects (font (size 1.27 1.27)))) (number \"%s\" (effects (font (size 1.27 1.27)))))\n",
			kicadType(pin.Type), f(-float64(i)*pitch), pin.Name, pin.Num)
	}
	b.WriteString("\t\t\t)\n\t\t)\n")
}

// EmitSchematic returns the .kicad_sch text. Pins join nets through local labels placed on each pin end.
func EmitSchematic(c *Circuit, project string) string {
	rootID := uid("root:" + project)
	pinNet := map[string]string{}
	for n, ps := range c.Nets {
		for _, p := range ps {
			pinNet[p] = n
		}
	}
	nc := map[string]bool{}
	for _, p := range c.NC {
		nc[p] = true
	}
	var b strings.Builder
	fmt.Fprintf(&b, "(kicad_sch\n\t(version 20260306)\n\t(generator \"textmodel\")\n\t(generator_version \"0.1\")\n\t(uuid \"%s\")\n\t(paper \"A1\")\n\t(title_block (title \"%s\"))\n\t(lib_symbols\n", rootID, c.Name)
	for _, ref := range c.SortedRefs() {
		libSymbol(c.Parts[ref], &b, "textmodel:")
	}
	b.WriteString("\t)\n")

	// shelf layout: columns of parts, top to bottom, left to right
	x, y, colW := 50.8, 50.8, 0.0
	for _, ref := range c.SortedRefs() {
		p := c.Parts[ref]
		h := float64(len(p.Pins))*pitch + 3*pitch
		if y+h > 520 {
			x += colW + 45.72
			y, colW = 50.8, 0
		}
		colW = 15.24
		X, Y := x+10.16, y+pitch // symbol origin: first pin at (X-10.16, Y)
		fmt.Fprintf(&b, "\t(symbol\n\t\t(lib_id \"textmodel:%s\")\n\t\t(at %s %s 0)\n\t\t(unit 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(dnp no)\n\t\t(uuid \"%s\")\n", symName(p), f(X), f(Y), uid("sym:"+ref))
		fmt.Fprintf(&b, "\t\t(property \"Reference\" \"%s\" (at %s %s 0) (effects (font (size 1.27 1.27))))\n", ref, f(X), f(Y-pitch-1.27))
		fmt.Fprintf(&b, "\t\t(property \"Value\" \"%s\" (at %s %s 0) (effects (font (size 1.27 1.27))))\n", p.Value, f(X), f(Y+float64(len(p.Pins))*pitch+0))
		fmt.Fprintf(&b, "\t\t(property \"Footprint\" \"%s\" (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes)))\n", p.Footprint, f(X), f(Y))
		fmt.Fprintf(&b, "\t\t(property \"Datasheet\" \"~\" (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes)))\n", f(X), f(Y))
		if p.PartID != "" {
			fmt.Fprintf(&b, "\t\t(property \"Part\" \"%s\" (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes)))\n", p.PartID, f(X), f(Y))
		}
		for _, pin := range p.Pins {
			fmt.Fprintf(&b, "\t\t(pin \"%s\" (uuid \"%s\"))\n", pin.Num, uid("pin:"+ref+"."+pin.Num))
		}
		fmt.Fprintf(&b, "\t\t(instances (project \"%s\" (path \"/%s\" (reference \"%s\") (unit 1))))\n\t)\n", project, rootID, ref)
		for i, pin := range p.Pins {
			px, py := X-10.16, Y+float64(i)*pitch
			ps := ref + "." + pin.Num
			if n, ok := pinNet[ps]; ok {
				fmt.Fprintf(&b, "\t(label \"%s\" (at %s %s 180) (effects (font (size 1.27 1.27)) (justify right bottom)) (uuid \"%s\"))\n", n, f(px), f(py), uid("lbl:"+ps))
			} else if nc[ps] || pin.Type == GPIO || pin.Type == Module {
				fmt.Fprintf(&b, "\t(no_connect (at %s %s) (uuid \"%s\"))\n", f(px), f(py), uid("nc:"+ps))
			}
		}
		y += h
	}
	fmt.Fprintf(&b, "\t(sheet_instances (path \"/\" (page \"1\")))\n)\n")
	return b.String()
}

func WriteKicad(c *Circuit, dir, project string) error {
	if err := os.MkdirAll(dir, 0o755); err != nil {
		return err
	}
	if err := os.WriteFile(filepath.Join(dir, project+".kicad_sch"), []byte(EmitSchematic(c, project)), 0o644); err != nil {
		return err
	}
	pro := fmt.Sprintf("{\n  \"meta\": {\n    \"filename\": \"%s.kicad_pro\",\n    \"version\": 3\n  }\n}\n", project)
	if err := os.WriteFile(filepath.Join(dir, project+".kicad_pro"), []byte(pro), 0o644); err != nil {
		return err
	}
	return WriteLib(c, dir)
}

// WriteLib writes the project-local symbol library and its table so KiCad resolves the textmodel: symbols.
func WriteLib(c *Circuit, dir string) error {
	var b strings.Builder
	b.WriteString("(kicad_symbol_lib\n\t(version 20260306)\n\t(generator \"textmodel\")\n\t(generator_version \"0.1\")\n")
	for _, ref := range c.SortedRefs() {
		libSymbol(c.Parts[ref], &b, "")
	}
	b.WriteString(")\n")
	if err := os.WriteFile(filepath.Join(dir, "textmodel.kicad_sym"), []byte(b.String()), 0o644); err != nil {
		return err
	}
	tbl := "(sym_lib_table\n\t(version 7)\n\t(lib (name \"textmodel\") (type \"KiCad\") (uri \"${KIPRJMOD}/textmodel.kicad_sym\") (options \"\") (descr \"generated\"))\n)\n"
	return os.WriteFile(filepath.Join(dir, "sym-lib-table"), []byte(tbl), 0o644)
}
