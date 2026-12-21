
package contract

// Whether the device is connected to the broker.
type DeviceAvailability struct {
  Status *Status `json:"Status" binding:"required"`
  AdditionalProperties map[string]interface{} `json:"-,omitempty"`
}