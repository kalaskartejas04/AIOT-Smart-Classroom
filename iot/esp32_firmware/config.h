#ifndef CONFIG_H
#define CONFIG_H

// ================================================================
// AIoT Smart Classroom Assistant — ESP32-S3 N16R8 Pin Configuration
// ================================================================

// 1. Wi-Fi Configuration
#define WIFI_SSID       "College_Faculty_WiFi"
#define WIFI_PASSWORD   "YOUR_WIFI_PASSWORD"

// 2. FastAPI Backend Host & Port
#define BACKEND_HOST    "192.168.1.50"
#define BACKEND_PORT    8000
#define DEVICE_ID       "CLASSROOM_01"

// 3. I2C OLED Display (SSD1306 128x64)
#define SCREEN_WIDTH    128
#define SCREEN_HEIGHT   64
#define OLED_RESET      -1
#define SCREEN_ADDRESS  0x3C
#define OLED_SDA_PIN    8
#define OLED_SCL_PIN    9

// 4. Physical Push Buttons (INPUT_PULLUP to GND)
#define PIN_BTN_PTT     1   // Button 1: Push-to-Talk (Record Teacher Voice Command)
#define PIN_BTN_START   2   // Button 2: Start Automation (Twilio Calling Workflow)

// 5. Status Indicators (LEDs with 330 Ohm resistors to GND)
#define PIN_LED_GREEN   17  // Green LED: System Ready / Listening Active
#define PIN_LED_RED     18  // Red LED: Absent Marked / Calling Active

// 6. INMP441 I2S Microphone (I2S0 RX)
#define I2S_MIC_PORT    I2S_NUM_0
#define I2S_MIC_SCK     5   // Serial Clock (BCLK / SCK)
#define I2S_MIC_WS      6   // Word Select (WS / LRCK)
#define I2S_MIC_SD      4   // Serial Data In (SD / DOUT)

// 7. MAX98357A I2S Audio Amplifier (I2S1 TX)
#define I2S_SPK_PORT    I2S_NUM_1
#define I2S_SPK_BCLK    15  // Bit Clock (BCLK)
#define I2S_SPK_LRC     16  // Left/Right Clock (LRC / WS)
#define I2S_SPK_DIN     7   // Data In (DIN)

// 8. Audio Parameters
#define SAMPLE_RATE     16000
#define MAX_RECORD_SEC  4

// 9. Telemetry Timing
#define HEARTBEAT_INTERVAL_MS 15000
#define STATUS_POLL_INTERVAL_MS 3000

#endif // CONFIG_H
