# BITMI — Industrial Robot Control & Simulation

A mobile robotic system for industrial transport and object handling, combining embedded control, wireless communication, mission planning and real-time 2D kinematic visualization.

The project integrates an Arduino-based mobile robot with a browser control interface and a standalone Python desktop application. Missions can be simulated offline or executed on the physical robot over a local wireless network.

## Features

- Manual control of the mobile platform and three-axis robotic arm.
- Mission editor with distance, angle, time and servo commands (up to 50 steps).
- Named mission library stored locally in the browser.
- Autonomous onboard execution of uploaded mission sequences.
- Front obstacle detection and automatic forward-motion stop at 15 cm.
- Configurable 2D industrial environment with stations and obstacles.
- Live charts, physical robot telemetry and estimated motion visualization.
- Interactive timed calibration with automatic parameter calculation.
- JSON mission import/export and CSV data export.
- Software STOP controls and communication watchdog.

## System architecture

```mermaid
flowchart TD
    W[Web browser] <-->|Wi-Fi / HTTP| G[Arduino UNO R4 WiFi]
    P[Python desktop application] <-->|Wi-Fi / HTTP| G
    G <-->|Bluetooth Low Energy| B[BT05 module]
    B <-->|UART 9600 baud| R[Arduino UNO R3]
    R --> M[Motor driver and four DC motors]
    R --> S[Three MG90S servos]
    U[Ultrasonic sensor] <--> R
```

The R4 hosts the web interface and acts as an HTTP-to-BLE gateway. The R3 executes missions locally, controls actuators and reports telemetry. The browser works independently of the Python application.

## Hardware requirements

| Component | Quantity | Purpose |
|---|---:|---|
| Arduino UNO R3 | 1 | Onboard motion and actuator control |
| Arduino UNO R4 WiFi | 1 | Wi-Fi access point, HTTP server and BLE gateway |
| BT05 BLE module (CC2541) | 1 | BLE-to-UART communication |
| DC geared motors | 4 | Mobile platform propulsion |
| Mecanum wheels | 4 | Mobile platform movement |
| Motor driver board with 74HCT595 shift register | 1 | Motor direction and PWM control |
| MG90S positional servomotors | 3 | Gripper, arm elevation and base rotation |
| Trigger/echo ultrasonic distance sensor | 1 | Front obstacle detection |
| Mobile chassis and robotic arm assembly | 1 each | Mechanical structure and object handling |
| 3.7 V rechargeable cells | 2 | Robot power supply |
| Battery holder, suitable power regulation, wiring and mounting hardware | As needed | Power and assembly |
| USB cables and suitable R4 power supply | As needed | Programming and gateway power |

### Arduino UNO R3 pin mapping

| Pins | Function |
|---|---|
| D0 / D1 | UART RX / TX, 9600 baud |
| D2 / D4 / D8 | Shift register clock / latch / data |
| D7 | Motor driver enable |
| D5 / D6 | Motor PWM |
| D9 | Gripper servo |
| D10 | Arm elevation servo |
| D11 | Arm base rotation servo |
| D12 / D13 | Ultrasonic trigger / echo |

Servo home position: 0°, 0°, 100°. Mission movement uses PWM 200. Battery voltage monitoring is disabled in the current firmware; it requires an appropriate measurement circuit.

## Software requirements

- Python 3.10+ with Tkinter and Matplotlib.
- Arduino IDE 2.x, Arduino AVR Boards and Arduino UNO R4 Boards packages.
- Arduino libraries: Servo, ArduinoBLE and WiFiS3 (provided by the R4 board package).
- A modern web browser. No external web server or Node.js installation is required.

## Repository structure

Suggested layout using the existing firmware and simulator files:

```text
.
├── Robot_R3/Robot_R3.ino
├── Gateway_R4/Gateway_R4.ino
├── BitmiSimulator/
│   ├── app.py
│   ├── model.py
│   ├── iot.py
│   ├── live.py
│   ├── calibration.py
│   ├── timed_cal.py
│   ├── rounded.py
│   └── test_*.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Getting started

### Firmware

1. Install the Arduino board packages and libraries listed above.
2. Open `Robot_R3/Robot_R3.ino`, select UNO R3 and upload. Disconnect the BLE UART module during upload if it interferes with programming.
3. Open `Gateway_R4/Gateway_R4.ino`, select UNO R4 WiFi and upload. Ensure the configured BLE peripheral address matches your module.
4. Power both boards and connect the client to the `Bitmi-Control` Wi-Fi network using the password configured in the gateway sketch.
5. Open `http://192.168.4.1` in a browser.

### Python application

From the repository root on Windows:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe BitmiSimulator/app.py
```

On Linux/macOS, use `python3 -m venv .venv` and `.venv/bin/python` instead. Some Linux distributions require Tkinter to be installed separately (e.g. `python3-tk`).

## User guide

**Web interface:** inspect live telemetry, use the manual movement controls and servo sliders, or create a sequence in the mission editor. Set the linear and angular calibration, add steps, and execute. Save named missions in the local library and reload them when needed. Loading a mission does not start movement.

**Simulation:** select Simulare, configure the environment and mission, then press Execută. The map and charts update automatically. Adjust simulation speed, pause, reset or stop as needed.

**Physical execution:** connect to the robot Wi-Fi, select Execuție robot and use Monitorizare for passive telemetry. Stop monitoring before selecting Execută fizic to upload the current mission. Use STOP to interrupt execution. Do not send simultaneous movement commands from the browser and desktop application.

**Calibration:** select a movement direction, press RUN, then STOP. Enter the measured distance in cm or angle in degrees and apply the timed measurement. The test is bounded to 30 seconds. Apply the resulting parameters to the mission editor; copy them manually to the web interface if required.

## Communication protocol

HTTP endpoints: `GET /status` returns JSON telemetry; `GET /cmd?c=<command>` forwards commands through the gateway.

| Command | Purpose |
|---|---|
| `B,n` | Begin upload of n mission steps |
| `P,index,kind,value` | Upload one step (milliseconds or servo degrees) |
| `GO` | Start uploaded mission |
| `K` | Heartbeat |
| `STOP` | Cancel movement and mission |
| `D,direction,pwm` | Manual movement |
| `S,pin,angle` | Servo positioning |
| `HOME` | Return servos to home position |

The R3 returns acknowledgements (`A,value`) and telemetry (`T,state,distance,battery,step,count`). The onboard watchdog stops active motion when the heartbeat is absent for more than 1.2 seconds.

## Kinematic model and charts

The model uses calibrated linear and angular velocities: `v = 100 / lc` cm/s and `omega = 90 / tc` degrees/s, where `lc` is seconds per metre and `tc` is seconds per 90 degrees.

| Chart | Interpretation |
|---|---|
| X–Y trajectory | Path through the industrial environment |
| Linear velocity | Forward, reverse and stationary phases |
| Orientation | Heading changes during rotations |
| Ultrasonic distance | Distance to obstacles; 15 cm safety threshold |

In physical execution mode, ultrasonic distance and mission progress come from telemetry. Position, velocity and heading are estimates based on calibration and reported mission steps, not direct localization measurements. Simulated pickup and delivery are symbolic.

## Industrial use cases

- Transporting small goods between warehouse storage and processing stations.
- Supplying components to assembly workstations along repeatable routes.
- Transferring lightweight objects between inspection and packaging stations.
- Simulating material transport routes before physical execution.

## Running tests

```powershell
cd BitmiSimulator
py -m unittest discover -v
```

The tests cover the simulation model, calibration calculations, mission command conversion and live motion estimation. Test physical movement initially with wheels lifted and keep the power disconnect accessible. Software STOP is not a hardware emergency stop.

## Author

**Oltean Patrik** — Systems Engineering, Politehnica University Timișoara.
