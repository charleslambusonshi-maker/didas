import serial
import requests
import time

# 🔧 Replace with your actual COM port
SERIAL_PORT = "COM5"  # check Device Manager for the correct COM port
BAUD_RATE = 9600

FLASK_API_URL = "http://127.0.0.1:5000/api/rfid_scan"

def main():
    print("📡 Connecting to Arduino...")
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    except Exception as e:
        print("❌ Could not open serial port:", e)
        return

    time.sleep(2)  # wait for Arduino

    print("✅ Connected. Waiting for scans...")

    while True:
        if ser.in_waiting > 0:
            uid = ser.readline().decode().strip()
            if uid:
                print(f"📱 Scanned UID: {uid}")

                try:
                    response = requests.post(FLASK_API_URL, json={"uid": uid})
                    print("🌐 Server Response:", response.json())
                except Exception as e:
                    print("❌ Could not send to server:", e)

if __name__ == "__main__":
    main()