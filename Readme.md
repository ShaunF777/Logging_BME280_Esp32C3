# ESP32‑C3 BME280 Logger with UI and Json endpoint for Node-Red (MicroPython)

This project runs on an **ESP32‑C3 microcontroller** using MicroPython.  
It logs environmental data from a **BME280 sensor** and serves a responsive web interface over Wi‑Fi.

---

## ✨ Features
- Connects ESP32‑C3 to Wi‑Fi (credentials stored in `config.py`, not committed to GitHub).
- Reads **temperature (°C)**, **pressure (hPa)**, and **humidity (%)** from a BME280 sensor.
- Logs data to `log_data.json` with configurable:
  - **Log interval** (0.5–60 minutes).
  - **Max log count** (30–96 entries).
- Serves a web UI on port **80**:
  - Interactive sliders to adjust log interval and log count.
  - Scrollable table of historical readings.
  - Auto‑refresh every 10 seconds.
- Provides system info (CPU frequency, RAM usage, MCU temperature).
- Controls onboard LED (GPIO2) and NeoPixel pins (3, 4, 5).

---

## 📂 Project Structure
```bash
Esp32C3_Bme280_Logger/ 
├── Bme280.py           # BME280 driver 
├── boot.py             # Wi-Fi + hardware init 
├── main.py             # Main loop, web server, logging 
├── template.html       # Web UI template 
├── settings.json       # Stores log interval & max logs 
├── test_i2c.py         # I2C bus/device test 
├── config_example.py   # Example config (safe for GitHub) 
└── .gitignore          # Ensures config.py & clutter are ignore
```
---

## ⚙️ Setup
1. Clone this repo:
```bash
git clone https://github.com/ShaunF777/Esp32C3_Bme280_Logger.git
```
2. Copy config_example.py → config.py and add your Wi‑Fi SSID/password:
```python
WIFI_SSID = "your-ssid"
WIFI_PASSWORD = "your-password"
TIMEZONE_OFFSET = 7200  # adjust for your timezone
```
3. Upload files to the ESP32‑C3 using Pymakr or mpremote.
4. Reset the board — it will connect to Wi‑Fi, sync time, and start logging.
5. Open a browser to the ESP32’s IP (shown in serial output).

### 🔧 Hardware Notes
- I2C: SCL = GPIO6, SDA = GPIO7.
- NeoPixel pins: GPIO3 (Red), GPIO4 (Green), GPIO5 (Blue).
- Onboard LED: GPIO2.
- Tested on ESP32‑C3‑Mini‑1.

### 🚦 GPIO Pin Behavior (ESP32‑C3‑Mini‑1)
- Pin 0 → Boot strapping, avoid using (causes boot issues).
- Pin 1 → Onboard blue ACT LED (blinks briefly at boot).
- Pin 2 → Onboard LED (controllable, see note below).
- Pins 3/4/5 → NeoPixel control (active LOW).
- Pins 6–10 → General I/O, used for I2C and free GPIO.
- Pins 18/19 → Invalid on this module.

### 📊 Web Interface
- Accessible at http://<esp32-ip>/
- Sliders to adjust:
- Log interval (minutes).
- Max logs (entries).
- Auto‑refresh table of readings.
- JSON endpoint at /json.

---

## 📡 JSON API Endpoint
The web server also exposes a raw JSON API at:
http://<esp32-ip>/json

Response format
The endpoint returns the contents of log_data.json as a JSON array of objects. Each object has the following fields:
```json
[
  {
    "timestamp": 1730726400,
    "temperature": 24.5,
    "pressure": 1013.2,
    "humidity": 48.7
  },
  ...
]
```

- timestamp → Unix epoch time (seconds since 1970‑01‑01).
- temperature → Temperature in °C.
- pressure → Pressure in hPa.
- humidity → Relative humidity in %.
Example usage
- Grafana / InfluxDB: Use a simple HTTP data source or a Node‑RED flow to pull /json periodically and push into your time‑series database.
- Node‑RED: Use an http request node to fetch the endpoint, then parse the JSON and route values to dashboards or MQTT.
- Custom scripts: Any Python, JavaScript, or curl command can consume the endpoint for automation.
```bash
curl http://<esp32-ip>/json
```

### 🔑 Makes the ESP32 logger act like a mini REST API
- Lets you integrate sensor data into Grafana dashboards, Node‑RED flows, or cloud services without scraping HTML.
- Keeps the project flexible: you can use the built‑in web UI for quick checks, or the JSON feed for serious data pipelines.

👉 The below diagram makes it clear how you can wire up Node‑RED to your ESP32 logger without needing to guess the flow.
Here’s a Mermaid.js diagram to visually explain the flow:

```mermaid
flowchart LR
    A[ESP32‑C3 Webserver /json endpoint] --> B[Node‑RED HTTP Request Node]
    B --> C[JSON Parser Node]
    C --> D[Function Node - extract fields]
    D --> E[Node‑RED Dashboard - Gauge/Chart/Table]

    C --> F[Optional: Debug_Node to view raw JSON]
    D --> G[Optional: InfluxDB/Time‑SeriesDB]
    D --> H[Optional: MQTT Out for other consumers]
```


🔎 Explanation of Flow
- ESP32‑C3 Webserver → Serves sensor logs at http://<esp32-ip>/json.
- HTTP Request Node → Periodically polls the endpoint (e.g. every 10s or 1m).
- JSON Parser Node → Converts the raw JSON string into a JavaScript object.
- Function Node (optional) → Lets you pick out temperature, humidity, pressure, or reformat timestamps.
- Dashboard Nodes → Display values as gauges, charts, or tables.
- Optional Outputs:
- Debug Node → Inspect the raw JSON in the Node‑RED debug sidebar.
- InfluxDB → Store data for long‑term visualization in Grafana.
- MQTT Out → Republish sensor data to other systems.

👉 This diagram makes it clear to anyone reading your README how they can wire up Node‑RED to your ESP32 logger without needing to guess the flow.

---

### 📦 bme280.py Driver Notes
This file contains a MicroPython driver for the Bosch BME280 sensor. It handles:
- **Low‑level I²C communication** via the `Device` helper class (read/write 8‑bit, 16‑bit, signed/unsigned values).
- **Calibration loading**: The BME280 stores factory calibration constants in registers. These are read once at startup and used to compensate raw sensor values.
- **Compensation formulas**: The driver implements Bosch’s official fixed‑point algorithms for temperature, pressure, and humidity.

***@property Decorators:***
The class exposes human‑friendly sensor values through Python @property methods. This means you can access them like attributes instead of calling functions:
- temperatureC → Returns temperature in °C as a string with one decimal place (e.g. "24.5").
- temperatureF → Returns temperature in °F as a string with two decimals (e.g. "76.10F").
- pressure → Returns pressure in hPa (integer string, e.g. "1013").
- humidity → Returns relative humidity in %RH as a string with one decimal (e.g. "48.7").

This design makes the driver easy to use in templates, JSON output, or web UIs without extra formatting.

`bme280.py` handles all the raw math and calibration, so users only need to call .temperatureC, .pressure, .humidity, etc.


---

### 🔒 Security
- Do not commit config.py (contains Wi‑Fi credentials).
- Use .gitignore to exclude it.
- Share config_example.py instead.

---

### 🐞 Troubleshooting
- If the onboard LED (GPIO2) flickers at boot:
This is normal — GPIO2 is used as a strapping pin during reset.
It may briefly flash before your code sets its state.
To reliably control it:
- Initialize it in boot.py with a known state (Pin(2, Pin.OUT, value=0)).
- Avoid long blocking code before initialization.
- If Wi‑Fi fails to connect, check config.py and ensure your router supports 2.4GHz.

---

### 📜 License
MIT License — free to use and modify.

