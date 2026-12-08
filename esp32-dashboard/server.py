from flask import Flask, render_template, jsonify, send_from_directory
import threading
import time
import serial
from collections import deque

app = Flask(__name__)

data = deque(maxlen=100)

def generate_data():
    try:
        ser = serial.Serial('COM3', 115200, timeout=1)
        time.sleep(2)

        while True:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if line:
                try:
                    value = float(line)
                    data.append({
                        "time": time.time(),
                        "value": value
                    })

                    print(value)
                except ValueError:
                    print("Invalid data:", line)
    except serial.SerialException as e:
        print("Serial error:", e)






@app.route("/")
def home():
    return render_template("index.html")
    

@app.route('/zambretti')
def home2():
    # Serves Zambretti.cpp as a downloadable or viewable file from the 'static' folder
    return send_from_directory('static', 'Zambretti.cpp')

@app.route('/data')
def get_data():
    return jsonify(list(data))
if __name__ == "__main__":
    threading.Thread(
        target=generate_data,
        daemon=True
    ).start()

    app.run(debug=True, use_reloader=False)
    

