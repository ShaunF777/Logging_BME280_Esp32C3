from machine import Pin, SoftI2C as I2C
import time

# Initialize I2C
i2c = I2C(scl=Pin(6), sda=Pin(7), freq=100000)

# Scan for I2C devices
print("Scanning I2C bus...")
devices = i2c.scan()

if devices:
    print("I2C devices found:", [hex(device) for device in devices])
else:
    print("No I2C devices found")

# Test BME280 specifically
try:
    # BME280 default address is 0x76
    i2c.readfrom_mem(0x76, 0xD0, 1)  # Read chip ID
    print("BME280 detected at 0x76")
except:
    try:
        i2c.readfrom_mem(0x77, 0xD0, 1)  # Alternative address
        print("BME280 detected at 0x77")
    except:
        print("BME280 not detected")