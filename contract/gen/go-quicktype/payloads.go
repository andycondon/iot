package contract

type ButtonPress map[string]interface{}

// A change to a port's state. A field left out leaves that part unchanged. Color switches
// the port to color mode, ColorTemp to temperature mode; a command with both is dropped.
type LightCommand struct {
	Brightness *int64  `json:"Brightness,omitempty"`
	Color      *string `json:"Color,omitempty"`
	ColorTemp  *int64  `json:"ColorTemp,omitempty"`
	Power      *Power  `json:"Power,omitempty"`
}

// What a port reports. Every field is always present.
type LightState struct {
	Brightness int64  `json:"Brightness"`
	Color      string `json:"Color"`
	ColorTemp  int64  `json:"ColorTemp"`
	Mode       Mode   `json:"Mode"`
	Power      Power  `json:"Power"`
}

// Whether the device is connected to the broker.
type DeviceAvailability struct {
	Status Status `json:"Status"`
}

type Power string

const (
	Off Power = "off"
	On  Power = "on"
)

type Mode string

const (
	Color       Mode = "color"
	Temperature Mode = "temperature"
)

type Status string

const (
	Offline Status = "offline"
	Online  Status = "online"
)
