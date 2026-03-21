import argparse
import json
import re
import time
import urllib.request
import serial
import serial.tools.list_ports

# Match 8 or more hex characters (UID)
UID_PATTERN = re.compile(r"[0-9A-F]{8,}")

def status(msg):
    print(f"[INFO] {msg}", flush=True)

def error(msg):
    print(f"[ERROR] {msg}", flush=True)

def normalize_uid(raw):
    raw = raw.strip().upper()
    cleaned = re.sub(r"[^0-9A-F]", "", raw)  # remove spaces, colons, etc
    match = UID_PATTERN.search(cleaned)
    if match:
        return match.group(0)
    return None

def post_uid(server, uid):
    try:
        data = json.dumps({"uid": uid}).encode()
        req = urllib.request.Request(
            f"{server}/api/rfid_scan",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=3)
        status(f"Sent UID → {uid}")
    except Exception as e:
        error(f"Send failed: {e}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", required=True)
    parser.add_argument("--baudrate", type=int, default=9600)
    parser.add_argument("--server", default="http://127.0.0.1:5000")
    args = parser.parse_args()

    try:
        ser = serial.Serial(args.port, args.baudrate, timeout=0.1)
        status(f"Connected to {args.port} at {args.baudrate} baud")
    except Exception as e:
        ports = [p.device for p in serial.tools.list_ports.comports()]
        error(f"Cannot open port. Available: {ports}")
        raise SystemExit(e)

    time.sleep(2)
    ser.reset_input_buffer()

    last_uid = None

    status("Ready to scan...")

    while True:
        try:
            if ser.in_waiting:
                raw_line = ser.readline().decode(errors="ignore").strip()
                if raw_line:
                    print(f"[RAW] {raw_line}")
                    uid = normalize_uid(raw_line)
                    if uid and uid != last_uid:
                        last_uid = uid
                        print(f"[SCAN] UID = {uid}")
                        post_uid(args.server, uid)
            time.sleep(0.05)  # small delay to reduce CPU usage

        except KeyboardInterrupt:
            print("\nStopped.")
            break

        except Exception as e:
            error(f"Runtime error: {e}")
            time.sleep(1)

if __name__ == "__main__":
    main()