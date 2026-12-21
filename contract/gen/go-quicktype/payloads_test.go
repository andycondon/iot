package contract

import (
	"encoding/json"
	"testing"
)

// A LightCommand decodes with only the fields that were sent; the rest stay nil.
func TestCommandLeavesOutUnsentFields(t *testing.T) {
	var c LightCommand
	if err := json.Unmarshal([]byte(`{"ColorTemp":2700}`), &c); err != nil {
		t.Fatal(err)
	}
	if c.ColorTemp == nil || *c.ColorTemp != 2700 {
		t.Fatalf("ColorTemp = %v, want 2700", c.ColorTemp)
	}
	if c.Power != nil || c.Brightness != nil || c.Color != nil {
		t.Fatalf("unsent fields set: %+v", c)
	}
}

// A LightState encodes every field, with the enums as their strings.
func TestLightStateEncodesEveryField(t *testing.T) {
	s := LightState{Power: On, Brightness: 70, Mode: Temperature, Color: "#FF8000", ColorTemp: 2700}
	b, err := json.Marshal(s)
	if err != nil {
		t.Fatal(err)
	}
	want := `{"Brightness":70,"Color":"#FF8000","ColorTemp":2700,"Mode":"temperature","Power":"on"}`
	if string(b) != want {
		t.Fatalf("got %s\nwant %s", b, want)
	}
}

// A reader ignores fields it doesn't know.
func TestUnknownFieldsAreIgnored(t *testing.T) {
	var a DeviceAvailability
	if err := json.Unmarshal([]byte(`{"Status":"online","Firmware":"1.2.0"}`), &a); err != nil {
		t.Fatal(err)
	}
	if a.Status != Online {
		t.Fatalf("Status = %q, want online", a.Status)
	}
}
