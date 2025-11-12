import usocket as socket
import time
from machine import Pin, SoftI2C as I2C, RTC
import machine
import esp
esp.osdebug(None)

import gc
gc.collect()
gc.threshold(gc.mem_free() // 4 + gc.mem_alloc())

import bme280
import esp32
import ujson
from config import TIMEZONE_OFFSET

# Initialize I2C (same as in boot.py)
i2c = I2C(scl=Pin(6), sda=Pin(7), freq=100000)  # Increased frequency
bme = bme280.BME280(i2c=i2c)

# File paths
LOG_FILE = "log_data.json"
SETTINGS_FILE = "settings.json"

def load_settings():
    try:
        with open(SETTINGS_FILE, "r") as f:
            return ujson.load(f)
    except:
        return {"log_interval_minutes": 15, "max_logs": 30}

def save_settings(settings):
    with open(SETTINGS_FILE, "w") as f:
        ujson.dump(settings, f)

# Load settings
settings = load_settings()
log_interval = settings["log_interval_minutes"] * 60  # Convert to seconds
max_logs = settings["max_logs"]

# RTC will be automatically set by NTP in boot.py
rtc = RTC()

def format_date(ts):
    return "{:04d}-{:02d}-{:02d}".format(ts[0], ts[1], ts[2])

def format_time(ts):
    return "{:02d}:{:02d}".format(ts[3], ts[4])

def get_system_info():
    cpu_freq = machine.freq() // 1000000  # Get CPU frequency in MHz
    ram_used = gc.mem_alloc() // 1000
    ram_free = gc.mem_free() // 1000
    mcu_temp = esp32.mcu_temperature()  # Read the internal temperature of the MCU, in Celsius
    
    return {
        "cpu_freq": cpu_freq,
        "cpu_temp": mcu_temp,
        "ram_used": ram_used,
        "ram_free": ram_free
    }

def log_data():
    # Read sensor data
    temperature = bme.temperatureC
    pressure = bme.pressure
    humidity = bme.humidity
    system_info = get_system_info()
    
    # Print RAM and pressure to terminal
    print("RAM Free: {}KB, Pressure: {}hPa".format(system_info["ram_free"], pressure))
    
    # Log entry with timestamp (no RAM in log)
    log_entry = {
        "timestamp": time.time(),
        "temperature": temperature,
        "pressure": pressure,
        "humidity": humidity
    }
    
    # Read existing logs
    try:
        with open(LOG_FILE, "r") as f:
            logs = ujson.load(f)
    except (OSError, ValueError):
        logs = []
    
    # Append new log entry
    logs.append(log_entry)
    
    # Keep only the latest entries based on max_logs
    if len(logs) > max_logs:
        logs = logs[-max_logs:]
    
    # Write updated logs back to file
    with open(LOG_FILE, "w") as f:
        ujson.dump(logs, f)

def web_page():
    # Read logged data
    try:
        with open(LOG_FILE, "r") as f:
            logs = ujson.load(f)
    except (OSError, ValueError):
        logs = []

    log_entries = ""
    # Reverse logs to show newest first
    for log in reversed(logs):
        ts = time.localtime(log['timestamp'] + TIMEZONE_OFFSET)
        log_entries += f"<tr><td>{format_date(ts)}</td><td>{format_time(ts)}</td><td>{log['temperature']}</td><td>{log['humidity']}</td></tr>"
    
    # Read HTML template and replace placeholders
    with open("template.html", "r") as f:
        html = f.read()
    
    # Replace placeholders with current values
    html = html.replace("{log_entries}", log_entries)
    html = html.replace('value="15"', f'value="{settings["log_interval_minutes"]}"')
    html = html.replace('value="30"', f'value="{settings["max_logs"]}"')
    html = html.replace('15 min', f'{settings["log_interval_minutes"]} min')
    html = html.replace('30 logs', f'{settings["max_logs"]} logs')
    return html

# Your existing socket setup and main loop here
print("Initializing socket setup")
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.setblocking(False)  # Make socket non-blocking
s.bind(('', 80))
s.listen(5)
print("Web server is listening on port 80...")

# Log the first entry at startup
log_data()

# Initialize timing variables
last_log_time = time.time()
last_flash_time = time.time()

while True:
    try:
        if gc.mem_free() < 102000:
            gc.collect()
        
        # Flash status LED every 5 seconds
        if time.time() - last_flash_time > 5:
            flash_status_led()
            last_flash_time = time.time()
        
        # Log data if interval has passed
        if time.time() - last_log_time > log_interval:
            log_data()
            last_log_time = time.time()
        
        # Check for web connections (non-blocking)
        try:
            conn, addr = s.accept()
            conn.settimeout(3.0)
            print('Got a connection from %s' % str(addr))
            request = conn.recv(1024)
            conn.settimeout(None)
            request = str(request)
            print('Content = %s' % request)
            
            # Handle slider updates
            if '/set_interval?value=' in request:
                try:
                    value = float(request.split('value=')[1].split(' ')[0])
                    settings["log_interval_minutes"] = value
                    log_interval = int(value * 60)  # Convert minutes to seconds
                    save_settings(settings)
                    print('Log interval updated to {} minutes'.format(value))
                except:
                    pass
                conn.send('HTTP/1.1 200 OK\n')
                conn.send('Content-Type: text/plain\n')
                conn.send('Connection: close\n\n')
                conn.sendall('OK')
                conn.close()
                continue
            elif '/set_logcount?value=' in request:
                try:
                    value = int(request.split('value=')[1].split(' ')[0])
                    settings["max_logs"] = value
                    max_logs = value
                    save_settings(settings)
                    print('Max logs updated to {}'.format(value))
                except:
                    pass
                conn.send('HTTP/1.1 200 OK\n')
                conn.send('Content-Type: text/plain\n')
                conn.send('Connection: close\n\n')
                conn.sendall('OK')
                conn.close()
                continue
            elif '/json' in request:
                try:
                    with open(LOG_FILE, "r") as f:
                        response = f.read()
                    conn.send('HTTP/1.1 200 OK\n')
                    conn.send('Content-Type: application/json\n')
                    conn.send('Connection: close\n\n')
                except:
                    response = '{"error": "No log file found"}'
                    conn.send('HTTP/1.1 200 OK\n')
                    conn.send('Content-Type: application/json\n')
                    conn.send('Connection: close\n\n')
            else:
                response = web_page()
                conn.send('HTTP/1.1 200 OK\n')
                conn.send('Content-Type: text/html\n')
                conn.send('Connection: close\n\n')

            conn.sendall(response)
            conn.close()
            status_led.value(1) # Declared in boot.py
            print("Turning ON...")
            time.sleep(3)
            status_led.value(0) 
            print("Turning OFF...")
            time.sleep(3)
        except OSError:
            # No connection available, continue loop
            pass
        
        time.sleep(0.1)  # Small delay to prevent busy loop
        
    except Exception as e:
        print('Error:', e)
        time.sleep(1)
