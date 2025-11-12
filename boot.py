from machine import Pin, SoftI2C as I2C
import machine
import time
import network
import ntptime
from config import WIFI_SSID, WIFI_PASSWORD

# Add a delay to prevent bootlooping
time.sleep(2)
print("Starting main program...")

# ESP32 - Pin assignment
i2c = I2C(scl=Pin(6), sda=Pin(7), freq=100000)

# Initialize NeoPixel control pins
np_red = Pin(3, Pin.OUT)
np_green = Pin(4, Pin.OUT)
np_blue = Pin(5, Pin.OUT)
status_led = Pin(1, Pin.OUT, value=0)  # Blue onboard LED

# Function to control NeoPixel
def set_neopixel(red=True, green=True, blue=True):
    np_red.value(0 if red else 1)    # LOW = ON for NeoPixel
    np_green.value(0 if green else 1)
    np_blue.value(0 if blue else 1)

# Show red while connecting
set_neopixel(red=True, green=False, blue=False)

# Set up ESP32 in Station mode
sta = network.WLAN(network.STA_IF)
sta.active(True)

sta.connect(WIFI_SSID, WIFI_PASSWORD)
print("Connecting to WiFi...")

# Wait until connected with timeout
connect_timeout = 20
while not sta.isconnected() and connect_timeout > 0:
    time.sleep(0.5)
    connect_timeout -= 1

if sta.isconnected():
    print('Connected to WiFi:', sta.ifconfig())
    # Show green when connected
    set_neopixel(red=False, green=True, blue=False)
    
    # Sync time with NTP server
    try:
        ntptime.settime()
        print('Time synchronized with NTP')
    except:
        print('Failed to sync time')
else:
    print('Failed to connect to WiFi')
    # Keep red if failed
    set_neopixel(red=True, green=False, blue=False)

# Initialize other GPIO pins
other_pins = {6: 0, 7: 0, 8: 0}
for pin_number, state in other_pins.items():
    pin = machine.Pin(pin_number, machine.Pin.OUT)
    pin.value(state)

print("GPIO pins initialized")

# Make status LED and NeoPixel functions globally available
def flash_status_led():
    status_led.value(1)
    time.sleep_ms(100)
    status_led.value(0)

# Export for use in main.py
import builtins
builtins.flash_status_led = flash_status_led
builtins.set_neopixel = set_neopixel