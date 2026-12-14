#ifndef SENTINEL_CONFIG_H
#define SENTINEL_CONFIG_H

// --- ThermoSentinel Sentinel Node Configuration ---
// Adjust these parameters before flashing to your ESP32 DevKit

// 1. Wi-Fi Configuration (2.4 GHz only)
// If using phone hotspot, enable "Maximize Compatibility" / 2.4 GHz mode
#define WIFI_SSID         "YOUR_WIFI_SSID"
#define WIFI_PASSWORD     "YOUR_WIFI_PASSWORD"

// 2. ThermoSentinel Central Platform API URL
// For local testing: "http://<YOUR_HOST_IP>:8000"
// For live cloud deployment: "https://your-thermosentinel-host.example.com"
#define THERMOSENTINEL_API_BASE "http://192.168.1.100:8000"
#define SENTINEL_API_KEY        ""  // Must match THERMOSENTINEL_SENTINEL_KEY when configured

// 3. Hardware Identity
#define NODE_ID           "SENT-001"

// 4. Pin Assignments (ESP32 DevKit - 3 Individual RGB/RBG LEDs: Red, Blue, Green)
#define PIN_DHT22         4       // DHT22 Data pin (Keep outside in ambient shade)
#define PIN_DS18B20       18      // DS18B20 1-Wire Data pin (Suspend in black box, needs 4.7kΩ pull-up to 3.3V)
#define PIN_LED_RED       25      // Red LED (Alert / Immediate hazard stop) via 220Ω resistor
#define PIN_LED_BLUE      26      // Blue LED (Warning / Caution) via 220Ω resistor
#define PIN_LED_YELLOW    PIN_LED_BLUE // Compatibility alias
#define PIN_LED_GREEN     27      // Green LED (Normal / Safe) via 220Ω resistor
#define PIN_BOOT_BUTTON   0       // Built-in BOOT button (GPIO 0 on standard ESP32)

// 5. LED Type Configuration
// Set to true if common-anode; false if common-cathode
#define LED_COMMON_ANODE  false

// 6. Timing Intervals
#define UPLOAD_INTERVAL_MS   60000   // Telemetry sample rate: 1 minute
#define HEARTBEAT_TIMEOUT_MS 180000  // 3 missed uploads -> switch to offline mode

// 7. Sensor Operational Mode
// true = indoor / canteen mode (no solar radiant term)
// false = outdoor shade mode (includes black globe radiant term)
#define INDOOR_MODE_DEFAULT  false

#endif // SENTINEL_CONFIG_H

