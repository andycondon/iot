// textmodel reads a circuit written as text, checks it, and emits a KiCad schematic.
//
//	textmodel check  circuit.yaml           run the checks (exit 1 on any ERROR)
//	textmodel emit   circuit.yaml outdir    write <name>.kicad_sch and .kicad_pro
//	textmodel verify circuit.yaml file.kicad_sch   export a netlist with kicad-cli and compare it with the text
package main

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
)

// workspace root holding graph/part; override with TEXTMODEL_WORKSPACE.
func workspace() string {
	if w := os.Getenv("TEXTMODEL_WORKSPACE"); w != "" {
		return w
	}
	return "/Users/acondon/dev/github.com/andycondon/ai-workspace"
}

func main() {
	if len(os.Args) < 3 {
		fmt.Fprintln(os.Stderr, "usage: textmodel check|emit|verify circuit.yaml [out]")
		os.Exit(2)
	}
	c, err := Load(os.Args[2])
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	switch os.Args[1] {
	case "check":
		bad := 0
		for _, fd := range Check(c, workspace()) {
			fmt.Println(fd)
			if fd.Level == "ERROR" {
				bad++
			}
		}
		fmt.Printf("%d errors\n", bad)
		if bad > 0 {
			os.Exit(1)
		}
	case "emit":
		if len(os.Args) < 4 {
			os.Exit(2)
		}
		name := strings.TrimSuffix(filepath.Base(os.Args[2]), filepath.Ext(os.Args[2]))
		if err := WriteKicad(c, os.Args[3], name); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
	case "verify":
		if err := verify(c, os.Args[3]); err != nil {
			fmt.Println(err)
			os.Exit(1)
		}
	}
}

var (
	netRe  = regexp.MustCompile(`\(net\s+\(code "?\d+"?\)\s+\(name "([^"]*)"\)`)
	nodeRe = regexp.MustCompile(`\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)`)
)

func verify(c *Circuit, sch string) error {
	out := filepath.Join(os.TempDir(), "textmodel-verify.net")
	if o, err := exec.Command("kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", out, sch).CombinedOutput(); err != nil {
		return fmt.Errorf("kicad-cli: %v\n%s", err, o)
	}
	b, _ := os.ReadFile(out)
	got := map[string][]string{}
	for _, chunk := range regexp.MustCompile(`\(net\s+\(code`).Split(string(b), -1)[1:] {
		chunk = "(net (code" + chunk
		m := netRe.FindStringSubmatch(chunk)
		if m == nil || strings.HasPrefix(m[1], "unconnected-") {
			continue
		}
		name := strings.TrimPrefix(m[1], "/")
		for _, n := range nodeRe.FindAllStringSubmatch(chunk, -1) {
			got[name] = append(got[name], n[1]+"."+n[2])
		}
	}
	diff := 0
	norm := func(s []string) string { s = append([]string{}, s...); sort.Strings(s); return strings.Join(s, " ") }
	for n, pins := range c.Nets {
		if norm(pins) != norm(got[n]) {
			fmt.Printf("DIFF net %s\n  text:    %s\n  netlist: %s\n", n, norm(pins), norm(got[n]))
			diff++
		}
	}
	for n := range got {
		if _, ok := c.Nets[n]; !ok {
			fmt.Printf("DIFF net %s only in netlist: %s\n", n, norm(got[n]))
			diff++
		}
	}
	fmt.Printf("%d nets in text, %d named nets in netlist, %d differences\n", len(c.Nets), len(got), diff)
	if diff > 0 {
		return fmt.Errorf("netlist differs")
	}
	return nil
}
