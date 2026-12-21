// Builds the generated payload types for the Pico 2 W with TinyGo,
// to check they compile and that encoding/json links on the device.
package main

import (
	"encoding/json"
	"time"

	contract "github.com/andycondon/iot/contract/gen/go-quicktype"
)

func main() {
	for {
		var c contract.LightCommand
		if err := json.Unmarshal([]byte(`{"Power":"on","ColorTemp":2700}`), &c); err != nil {
			println("decode:", err.Error())
		}
		s := contract.LightState{Power: contract.On, Brightness: 70, Mode: contract.Temperature, Color: "#FF8000", ColorTemp: 2700}
		b, _ := json.Marshal(s)
		println(string(b))
		time.Sleep(time.Second)
	}
}
