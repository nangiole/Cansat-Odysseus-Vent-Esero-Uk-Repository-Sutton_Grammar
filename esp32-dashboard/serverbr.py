from flask import Flask, render_template, jsonify
import threading
import time
import serial
import subprocess
import platform
import json

app = Flask(__name__)

# Standard lists to store all telemetry readings
ground_history = []
cansat_history = []

LAUNCH_ALTITUDE = 40.0  # Sutton launch site altitude above sea level

EXE_EXT = ".exe" if platform.system() == "Windows" else ""
ZAMBRETTI_EXE = f"zambretti{EXE_EXT}" if EXE_EXT else "./zambretti"
DEWPOINT_EXE = f"dewPoint{EXE_EXT}" if EXE_EXT else "./dewPoint"


def generate_data():
    try:
        ser = serial.Serial("COM3", 115200, timeout=1)
        time.sleep(2)

        while True:
            line = ser.readline().decode("utf-8", errors="ignore").strip()
            if not line:
                continue

            now = time.time()

            try:
                # Expected USB formats:
                # Ground station: GRND,<press_hpa>,<temp_c>,<rh_pct>,<wind_deg>,<wind_ms>
                # CanSat packet:  SAT,<press_hpa>,<temp_c>,<rh_pct>,<alt_m>
                if line.startswith("GRND,"):
                    _, p, t, rh, deg, spd = line.split(",")
                    ground_history.append({
                        "time": now,
                        "pressure": float(p),
                        "temp": float(t),
                        "humidity": float(rh),
                        "wind_deg": float(deg),
                        "wind_speed": float(spd),
                    })
                elif line.startswith("SAT,"):
                    _, p, t, rh, alt = line.split(",")
                    cansat_history.append({
                        "time": now,
                        "pressure": float(p),
                        "temp": float(t),
                        "humidity": float(rh),
                        "altitude": float(alt),
                    })
            except ValueError:
                print("Invalid packet:", line)
    except serial.SerialException as e:
        print("Serial error:", e)


def run_zambretti_and_dewpoint():
    if not ground_history:
        return {"error": "Waiting for ground station telemetry"}

    latest_ground = ground_history[-1]
    first_ground = ground_history[0]
    change_in_pressure = latest_ground["pressure"] - first_ground["pressure"]
    change_in_wind_direction = (latest_ground["wind_deg"] - first_ground["wind_deg"] + 180) % 360 - 180
    change_in_wind_speed = latest_ground["wind_speed"] - first_ground["wind_speed"]

    # 1. Run Zambretti.cpp and parse JSON output
    zambretti_command = [
        ZAMBRETTI_EXE,
        str(latest_ground["pressure"]),
        str(change_in_pressure),
        str(latest_ground["wind_deg"]),
        str(latest_ground["temp"]),
        str(LAUNCH_ALTITUDE),
        str(change_in_wind_direction),
        str(change_in_wind_speed),
    ]
    zambretti_output = subprocess.check_output(zambretti_command, text=True)
    zambretti_result = json.loads(zambretti_output)

    # 2. Run dewPoint.cpp (uses ground station values as fallback before CanSat drop)
    if len(cansat_history) >= 2:
        latest_cansat = cansat_history[-1]
        first_cansat = cansat_history[0]
        change_in_temp = latest_cansat["temp"] - first_cansat["temp"]
        change_in_altitude = latest_cansat["altitude"] - first_cansat["altitude"]
    else:
        latest_cansat = {
            "temp": latest_ground["temp"],
            "humidity": latest_ground["humidity"],
            "altitude": LAUNCH_ALTITUDE,
        }
        change_in_temp = -0.65
        change_in_altitude = 100.0

    dewpoint_command = [
        DEWPOINT_EXE,
        str(latest_cansat["temp"]),
        str(latest_cansat["humidity"]),
        str(change_in_temp),
        str(change_in_altitude),
    ]
    dewpoint_output = subprocess.check_output(dewpoint_command, text=True)
    dewpoint_result = json.loads(dewpoint_output)

    return {
        "mslp_now_hpa": round(zambretti_result["mslp"], 2),
        "delta_p": round(change_in_pressure, 2),
        "change_in_wind_direction": round(change_in_wind_direction, 1),
        "change_in_wind_speed": round(change_in_wind_speed, 2),
        "zambretti_forecast": zambretti_result["forecast"],
        "dew_point_c": round(dewpoint_result["dew_point"], 2),
        "cloud_base_m": round(dewpoint_result["cloud_base"], 1),
        "elr_c_per_km": round(dewpoint_result["elr"], 2),
        "stability_index": dewpoint_result["stability_index"],
        "stability_label": dewpoint_result["stability_label"],
    }


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/data")
def get_data():
    return jsonify({
        "ground": ground_history[-100:],
        "cansat": cansat_history[-100:],
    })


@app.route("/forecast")
def get_forecast():
    return jsonify(run_zambretti_and_dewpoint())


if __name__ == "__main__":
    threading.Thread(target=generate_data, daemon=True).start()
    app.run(debug=True, use_reloader=False)