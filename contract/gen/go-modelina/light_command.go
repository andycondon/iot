
package contract

// A change to a port's state. A field left out leaves that part unchanged. Color switches the port to color mode, ColorTemp to temperature mode; a command with both is dropped.
type LightCommand struct {
  Power *Power `json:"Power,omitempty"`
  Brightness int `json:"Brightness,omitempty"`
  Color string `json:"Color,omitempty"`
  // A color temperature in kelvin, limited to what the pixels can mix.
  ColorTemp int `json:"ColorTemp,omitempty"`
  AdditionalProperties map[string]interface{} `json:"-,omitempty"`
}