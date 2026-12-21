
package contract
import (  
  "encoding/json"
)
type Mode uint

const (
  ModeColor Mode = iota
  ModeTemperature
)

// Value returns the value of the enum.
func (op Mode) Value() any {
	if op >= Mode(len(ModeValues)) {
		return nil
	}
	return ModeValues[op]
}

var ModeValues = []any{"color","temperature"}
var ValuesToMode = map[any]Mode{
  ModeValues[ModeColor]: ModeColor,
  ModeValues[ModeTemperature]: ModeTemperature,
}

 
func (op *Mode) UnmarshalJSON(raw []byte) error {
  var v any
  if err := json.Unmarshal(raw, &v); err != nil {
  return err
  }
  *op = ValuesToMode[v]
  return nil
}

func (op Mode) MarshalJSON() ([]byte, error) {
  return json.Marshal(op.Value())
}