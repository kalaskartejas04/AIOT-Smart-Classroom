# ESP32-S3 Smart Classroom Hardware Schematics & Breadboard Wiring Guide

## 1. Components List
1. **ESP32-S3 Development Board** (N16R8 / N16RD, 16MB Flash, 8MB Octal PSRAM)
2. **INMP441 Omnidirectional Digital MEMS Microphone** (I2S Input)
3. **MAX98357A I2S Class-D Audio Amplifier** + 4–8Ω 3W Speaker
4. **0.96 inch SSD1306 I2C OLED Display** (128x64 pixels, 4-pin: VCC, GND, SCL, SDA)
5. **2x Momentary Tactile Push Buttons** (Button 1: PTT Voice Attendance, Button 2: Start Calling Automation)
6. **2x 5mm LEDs** (1x Green LED for System Ready/Listening, 1x Red LED for Absent/Calling Active)
7. **2x 330Ω Resistors** (Current limiting for LEDs)
8. **Half-size or Full-size Breadboard & Male-to-Male Jumper Wires**

---

## 2. Complete ESP32-S3 Master Pinout Table

| Component | Pin Label | ESP32-S3 Pin | Function / Description |
| :--- | :--- | :--- | :--- |
| **INMP441 Mic** | **VDD** | **3.3V** | Power (3.3V from ESP32) |
| | **GND** | **GND Rail** | System Ground |
| | **L/R** | **GND Rail** | Left Channel select (Tied to GND) |
| | **SD** | **GPIO 4** | I2S0 Data In (Microphone Serial Data) |
| | **SCK** | **GPIO 5** | I2S0 Bit Clock (BCLK) |
| | **WS** | **GPIO 6** | I2S0 Word Select (LRCK / WS) |
| **MAX98357A Amp** | **Vin** | **5V / VIN** | 5V from USB/VIN pin (or 3.3V) |
| | **GND** | **GND Rail** | System Ground |
| | **DIN** | **GPIO 7** | I2S1 Data Out (Speaker Serial Data) |
| | **BCLK** | **GPIO 15** | I2S1 Bit Clock |
| | **LRC** | **GPIO 16** | I2S1 Left/Right Clock (WS) |
| | **GAIN** | **GND Rail** | Sets Gain to 9dB (or leave unconnected for 12dB) |
| | **SD** | *Leave Open* | ShutDown (Unconnected = Enabled) |
| | **+ / -** | **Speaker +/-** | Connect to 4Ω–8Ω 3W Speaker terminals |
| **SSD1306 OLED** | **VCC** | **3.3V** | Power (3.3V) |
| | **GND** | **GND Rail** | System Ground |
| | **SDA** | **GPIO 8** | I2C Data Line |
| | **SCL** | **GPIO 9** | I2C Clock Line |
| **Push Button 1 (PTT)** | **Pin 1** | **GPIO 1** | Push-To-Talk Voice Input (INPUT_PULLUP) |
| | **Pin 2** | **GND Rail** | Ground |
| **Push Button 2 (Call)** | **Pin 1** | **GPIO 2** | Start Automation Calling (INPUT_PULLUP) |
| | **Pin 2** | **GND Rail** | Ground |
| **Green LED** | **Long Leg (+)** | **GPIO 17** | Anode |
| | **Short Leg (-)** | **330Ω $\rightarrow$ GND** | Through 330Ω Resistor to GND Rail |
| **Red LED** | **Long Leg (+)** | **GPIO 18** | Anode |
| | **Short Leg (-)** | **330Ω $\rightarrow$ GND** | Through 330Ω Resistor to GND Rail |

---

## 3. Breadboard Step-by-Step Wiring Sequence

```
                      +-------------------+
                      |   ESP32-S3 Dev    |
                      |      N16R8        |
                      +-------------------+
                       | | | | | | | | | |
                       | | | | | | | | | |
  [INMP441 Mic]        | | | | | | | | | |       [MAX98357A Speaker Amp]
   VDD  -----> 3.3V ---+ | | | | | | | | +--- 5V/VIN ---> Vin
   GND  -----> GND Rail--+ | | | | | | | +--- GND Rail--> GND
   L/R  -----> GND Rail--+ | | | | | | | +--- GND Rail--> GAIN (9dB)
   SD   -----> GPIO 4 -----+ | | | | | | |
   SCK  -----> GPIO 5 -------+ | | | | | +--- GPIO 7 ---> DIN
   WS   -----> GPIO 6 ---------+ | | | +----- GPIO 15 --> BCLK
                                 | | +------- GPIO 16 --> LRC
  [SSD1306 OLED]                 | |
   VCC  -----> 3.3V -------------+ |             [Buttons & LEDs]
   GND  -----> GND Rail------------+             GPIO 1  ---> Button 1 (PTT) ---> GND
   SDA  -----> GPIO 8 ------------------------- GPIO 8 (I2C SDA)
   SCL  -----> GPIO 9 ------------------------- GPIO 9 (I2C SCL)
                                                 GPIO 2  ---> Button 2 (Start) -> GND
                                                 GPIO 17 ---> Green LED (+)[330Ω](-) GND
                                                 GPIO 18 ---> Red LED (+)[330Ω](-) GND
```

### Step 1: Power & Ground Rails
1. Connect ESP32-S3 **GND pin** to the Blue (-) Ground Rail on your breadboard.
2. Connect ESP32-S3 **3.3V pin** to the Red (+) 3.3V Power Rail.

### Step 2: INMP441 Microphone Connection
- `VDD` $\rightarrow$ Breadboard 3.3V Rail
- `GND` $\rightarrow$ Breadboard GND Rail
- `L/R` $\rightarrow$ Breadboard GND Rail (Selects Left channel)
- `SD`  $\rightarrow$ ESP32-S3 **GPIO 4**
- `SCK` $\rightarrow$ ESP32-S3 **GPIO 5**
- `WS`  $\rightarrow$ ESP32-S3 **GPIO 6**

### Step 3: MAX98357A Amplifier & Speaker Connection
- `Vin`  $\rightarrow$ ESP32-S3 **5V / VIN pin** (Provides 3W audio power output)
- `GND`  $\rightarrow$ Breadboard GND Rail
- `DIN`  $\rightarrow$ ESP32-S3 **GPIO 7**
- `BCLK` $\rightarrow$ ESP32-S3 **GPIO 15**
- `LRC`  $\rightarrow$ ESP32-S3 **GPIO 16**
- `GAIN` $\rightarrow$ Breadboard GND Rail (Default 9dB gain)
- `+ / -` $\rightarrow$ Wire to 3W 4Ω/8Ω Speaker terminals

### Step 4: SSD1306 0.96" I2C OLED Display
- `VCC` $\rightarrow$ Breadboard 3.3V Rail
- `GND` $\rightarrow$ Breadboard GND Rail
- `SDA` $\rightarrow$ ESP32-S3 **GPIO 8**
- `SCL` $\rightarrow$ ESP32-S3 **GPIO 9**

### Step 5: Push Buttons (Active LOW with internal pull-up)
- **Button 1 (PTT Voice Record)**:
  - Leg A $\rightarrow$ ESP32-S3 **GPIO 1**
  - Leg B $\rightarrow$ Breadboard GND Rail
- **Button 2 (Start Automation Calling)**:
  - Leg A $\rightarrow$ ESP32-S3 **GPIO 2**
  - Leg B $\rightarrow$ Breadboard GND Rail

### Step 6: Status Indicator LEDs
- **Green LED**:
  - Anode (Long leg) $\rightarrow$ ESP32-S3 **GPIO 17**
  - Cathode (Short leg) $\rightarrow$ **330Ω Resistor** $\rightarrow$ Breadboard GND Rail
- **Red LED**:
  - Anode (Long leg) $\rightarrow$ ESP32-S3 **GPIO 18**
  - Cathode (Short leg) $\rightarrow$ **330Ω Resistor** $\rightarrow$ Breadboard GND Rail

---

## 4. Classroom Attendance & Automation Flow

```
1. Presenty Taking:
   Teacher presses Button 1 (PTT) & speaks into INMP441 mic:
   "Roll 59 absent" or "59 absent" (or "59 गैरहजर" / "59 अनुपस्थित")
   │
   ▼
   ESP32 captures I2S audio -> Streams WAV to POST /api/iot/audio-command
   │
   ▼
   Backend transcribes audio -> Marks Roll 59 Absent in DB
   -> Updates Web UI Dashboard via WebSocket
   -> ESP32 OLED shows: "ABSENT MARKED | Roll: 59 | KADAM PRATIK TANAJI"
   -> Speaker plays confirmation tone & Red LED blinks

2. Start Automation:
   When presenty is completed, Teacher either:
   a) Speaks into Mic: "Start calling" / "Start automation" (or "कॉलिंग सुरू करा")
      OR
   b) Presses Button 2 (Start Calling Automation)
   │
   ▼
   Backend triggers automated Twilio calls to parents of all absent students!
   -> ESP32 OLED shows: "AUTOMATION | Calling Started! | Contacting parents"
```

