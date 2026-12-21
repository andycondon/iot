
package contract

// What a port reports. Every field is always present.
type LightState struct {
  Power *Power `json:"Power" binding:"required"`
  Brightness int `json:"Brightness" binding:"required"`
  Mode *Mode `json:"Mode" binding:"required"`
  Color string `json:"Color" binding:"required"`
  // A color temperature in kelvin, limited to what the pixels can mix.
  ColorTemp int `json:"ColorTemp" binding:"required"`
  AdditionalProperties map[string]interface{} `json:"-,omitempty"`
}