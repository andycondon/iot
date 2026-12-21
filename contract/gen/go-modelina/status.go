
package contract
import (  
  "encoding/json"
)
type Status uint

const (
  StatusOnline Status = iota
  StatusOffline
)

// Value returns the value of the enum.
func (op Status) Value() any {
	if op >= Status(len(StatusValues)) {
		return nil
	}
	return StatusValues[op]
}

var StatusValues = []any{"online","offline"}
var ValuesToStatus = map[any]Status{
  StatusValues[StatusOnline]: StatusOnline,
  StatusValues[StatusOffline]: StatusOffline,
}

 
func (op *Status) UnmarshalJSON(raw []byte) error {
  var v any
  if err := json.Unmarshal(raw, &v); err != nil {
  return err
  }
  *op = ValuesToStatus[v]
  return nil
}

func (op Status) MarshalJSON() ([]byte, error) {
  return json.Marshal(op.Value())
}