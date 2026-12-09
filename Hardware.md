# Hardware Requirements

## Bill of Materials (BOM)

| Component | Quantity | Purpose |
|---|---:|---|
| Arduino UNO R3 | 1 | Main robot controller |
| Arduino UNO R4 WiFi | 1 | Wi-Fi and BLE communication gateway |
| BT05 – CC2541 BLE Module | 1 | Wireless communication |
| 74HCT595N Shift Register | 1 | Motor direction control |
| Motor Driver Board | 1 | DC motor control |
| DC Geared Motors | 4 | Robot locomotion |
| Mecanum Wheels | 4 | Mobile robotic platform |
| MG90S Servo Motors | 3 | Robotic arm actuation |
| Ultrasonic Distance Sensor | 1 | Obstacle detection |
| Robotic Gripper | 1 | Object manipulation |
| Robotic Arm Assembly | 1 | Object positioning and transportation |
| Robot Chassis | 1 | Mechanical structure |
| 3.7 V Rechargeable Batteries | 2 | Robot power supply |
| Battery Holder | 1 | Battery mounting |
| USB Cables | — | Programming and power supply |
| Jumper Wires and Connectors | — | Electrical connections |
| Screws, Nuts and Spacers | — | Mechanical assembly |

## Arduino R3 Pin Configuration

| Pin | Function |
|---|---|
| D0 | UART RX |
| D1 | UART TX |
| D2 | Shift register clock (SHCP) |
| D4 | Shift register latch (STCP) |
| D5 | Motor PWM 1 |
| D6 | Motor PWM 2 |
| D7 | Motor output enable |
| D8 | Shift register data |
| D9 | Gripper servo |
| D10 | Arm elevation servo |
| D11 | Arm rotation servo |
| D12 | Ultrasonic TRIG |
| D13 | Ultrasonic ECHO |

## Arduino Libraries

- `Servo.h` — robotic arm control.
- `ArduinoBLE.h` — Bluetooth Low Energy communication.
- `WiFiS3.h` — Wi-Fi access point and HTTP server.

## Communication Protocols

- Wi-Fi — client-to-gateway communication.
- HTTP — command transmission and telemetry retrieval.
- BLE — gateway-to-robot wireless communication.
- UART (9600 baud) — serial communication between the BLE module and Arduino UNO R3.

## Software Requirements

- Arduino IDE 2.x
- Python 3.10+
- Tkinter
- Matplotlib
- Modern web browser
- Git

The robot can be operated independently through the web interface or through the Python desktop application.