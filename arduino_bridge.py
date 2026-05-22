import serial
import json
import os
from datetime import datetime, timezone

# ============================================================
# ⚙️  CONFIG — change COM3 to your actual port
# ============================================================
SERIAL_PORT  = "COM3"          # Windows: COM3, COM4... / Linux: /dev/ttyUSB0 / Mac: /dev/cu.usbmodem...
BAUD_RATE    = 9600
JSON_FILE    = "offline-dataset.json"   # same folder as main.py
MAX_ENTRIES  = 500

# ============================================================
# LOAD / SAVE JSON
# ============================================================
def load_json():
    if os.path.exists(JSON_FILE):
        with open(JSON_FILE, "r", errors="ignore") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                pass
    # Create fresh structure if file missing or broken
    return {
        "channel": {
            "id": 1,
            "name": "AquaMonitor Local",
            "description": "Arduino UNO sensor data"
        },
        "feeds": []
    }

def save_json(data):
    with open(JSON_FILE, "w") as f:
        json.dump(data, f, indent=2)

# ============================================================
# MAIN BRIDGE LOOP
# ============================================================
def main():
    print("=" * 50)
    print("  AquaMonitor — Arduino → JSON Bridge")
    print("=" * 50)
    print(f"📁 Output file : {JSON_FILE}")
    print(f"🔌 Serial port : {SERIAL_PORT} @ {BAUD_RATE} baud")
    print()

    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=5)
        print(f"✅ Connected to {SERIAL_PORT}!")
        print("📡 Waiting for data... (Ctrl+C to stop)\n")
    except serial.SerialException as e:
        print(f"❌ Cannot open {SERIAL_PORT}: {e}")
        print()
        print("👉 Solutions:")
        print("   1. Close Arduino IDE Serial Monitor (it blocks the port)")
        print("   2. Check the port in Device Manager and update SERIAL_PORT")
        print("   3. Make sure Arduino is plugged in")
        return

    data = load_json()

    while True:
        try:
            raw = ser.readline()
            line = raw.decode("utf-8", errors="ignore").strip()

            # Skip empty lines and non-JSON
            if not line:
                continue

            # Handle alert lines
            if line.startswith("ALERT:"):
                alert_map = {
                    "ALERT:TEMP":      "⚠️  High Temperature detected!",
                    "ALERT:PH":        "⚠️  pH out of normal range!",
                    "ALERT:TDS":       "⚠️  High TDS level!",
                    "ALERT:TURBIDITY": "⚠️  Water is turbid!",
                }
                print(alert_map.get(line, f"⚠️  {line}"))
                continue

            if line == "READY":
                print("🟢 Arduino is ready and sending data!\n")
                continue

            if not line.startswith("{"):
                continue

            # Parse JSON from Arduino
            reading = json.loads(line)

            # Add timestamp
            reading["created_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

            # Ensure all fields exist (dashboard expects these)
            for field in ["Temperature", "pH", "TDS", "Turbidity", "Conductivity", "DO"]:
                if field not in reading:
                    reading[field] = "0"

            # Append to feeds
            data["feeds"].append(reading)

            # Keep only MAX_ENTRIES most recent
            if len(data["feeds"]) > MAX_ENTRIES:
                data["feeds"] = data["feeds"][-MAX_ENTRIES:]

            # Save to JSON file
            save_json(data)

            # Console log
            ts  = reading["created_at"]
            tmp = reading["Temperature"]
            ph  = reading["pH"]
            tds = reading["TDS"]
            trb = reading["Turbidity"]
            eid = reading.get("entry_id", "?")

            print(f"[{ts}] #{eid} | 🌡️ {tmp}°C | 🧪 pH {ph} | 💧 TDS {tds}ppm | 🌊 Turb {trb}NTU")

        except json.JSONDecodeError:
            print(f"⚠️  Bad JSON ignored: {line}")

        except serial.SerialException as e:
            print(f"❌ Serial error: {e}")
            print("   Arduino disconnected? Check USB cable.")
            break

        except KeyboardInterrupt:
            print("\n\n🛑 Bridge stopped by user.")
            print(f"✅ {len(data['feeds'])} entries saved in {JSON_FILE}")
            break

        except Exception as e:
            print(f"❌ Unexpected error: {e}")

if __name__ == "__main__":
    main()