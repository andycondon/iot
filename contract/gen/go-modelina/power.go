
package contract
import (  
  "encoding/json"
)
type Power uint

const (
  PowerOn Power = iota
  PowerOff
)

// Value returns the value of the enum.
func (op Power) Value() any {
	if op >= Power(len(PowerValues)) {
		return nil
	}
	return PowerValues[op]
}

var PowerValues = []any{"on","off"}
var ValuesToPower = map[any]Power{
  PowerValues[PowerOn]: PowerOn,
  PowerValues[PowerOff]: PowerOff,
}

 
func (op *Power) UnmarshalJSON(raw []byte) error {
  var v any
  if err := json.Unmarshal(raw, &v); err != nil {
  return err
  }
  *op = ValuesToPower[v]
  return nil
}

func (op Power) MarshalJSON() ([]byte, error) {
  return json.Marshal(op.Value())
}