#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <ArduinoJson.h>
#include <driver/i2s.h>
#include "config.h"

// ================================================================
// Global Peripherals & Objects
// ================================================================
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

// State Variables
unsigned long lastHeartbeat = 0;
unsigned long lastStatusPoll = 0;
bool isRecording = false;

// Audio buffer: 16000Hz * 2 bytes * 4 seconds = 128,000 bytes
// PSRAM or Internal DRAM
const size_t WAV_BUFFER_SIZE = SAMPLE_RATE * sizeof(int16_t) * MAX_RECORD_SEC;
uint8_t *wavBuffer = nullptr;
size_t recordedAudioBytes = 0;

// ================================================================
// Display & LED Functions
// ================================================================
void updateOLED(String header, String line1, String line2, String line3) {
  display.clearDisplay();
  
  // Header bar
  display.fillRect(0, 0, 128, 13, SSD1306_WHITE);
  display.setTextColor(SSD1306_BLACK, SSD1306_WHITE);
  display.setTextSize(1);
  display.setCursor(4, 3);
  display.print(header);

  // Content lines
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(2, 18);
  display.print(line1);

  display.setCursor(2, 33);
  display.print(line2);

  display.setCursor(2, 49);
  display.print(line3);

  display.display();
}

void setLEDs(bool greenState, bool redState) {
  digitalWrite(PIN_LED_GREEN, greenState ? HIGH : LOW);
  digitalWrite(PIN_LED_RED, redState ? HIGH : LOW);
}

// ================================================================
// I2S Audio Setup (INMP441 Microphone & MAX98357A Speaker)
// ================================================================
void setupI2SMicrophone() {
  i2s_config_t i2s_mic_config = {
    .mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX),
    .sample_rate = SAMPLE_RATE,
    .bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT, // INMP441 outputs 24-bit in 32-bit slot
    .channel_format = I2S_CHANNEL_FMT_ONLY_LEFT,
    .communication_format = I2S_COMM_FORMAT_STAND_I2S,
    .intr_alloc_flags = ESP_INTR_FLAG_LEVEL1,
    .dma_buf_count = 8,
    .dma_buf_len = 512,
    .use_apll = false,
    .tx_desc_auto_clear = false,
    .fixed_mclk = 0
  };

  i2s_pin_config_t i2s_mic_pins = {
    .bck_io_num = I2S_MIC_SCK,
    .ws_io_num = I2S_MIC_WS,
    .data_out_num = I2S_PIN_NO_CHANGE,
    .data_in_num = I2S_MIC_SD
  };

  esp_err_t err = i2s_driver_install(I2S_MIC_PORT, &i2s_mic_config, 0, NULL);
  if (err == ESP_OK) {
    i2s_set_pin(I2S_MIC_PORT, &i2s_mic_pins);
    Serial.println("[I2S Mic] INMP441 initialized successfully.");
  } else {
    Serial.printf("[I2S Mic] Initialization failed: %d\n", err);
  }
}

void setupI2SSpeaker() {
  i2s_config_t i2s_spk_config = {
    .mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX),
    .sample_rate = 16000,
    .bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT,
    .channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT,
    .communication_format = I2S_COMM_FORMAT_STAND_I2S,
    .intr_alloc_flags = ESP_INTR_FLAG_LEVEL1,
    .dma_buf_count = 6,
    .dma_buf_len = 256,
    .use_apll = false,
    .tx_desc_auto_clear = true,
    .fixed_mclk = 0
  };

  i2s_pin_config_t i2s_spk_pins = {
    .bck_io_num = I2S_SPK_BCLK,
    .ws_io_num = I2S_SPK_LRC,
    .data_out_num = I2S_SPK_DIN,
    .data_in_num = I2S_PIN_NO_CHANGE
  };

  esp_err_t err = i2s_driver_install(I2S_SPK_PORT, &i2s_spk_config, 0, NULL);
  if (err == ESP_OK) {
    i2s_set_pin(I2S_SPK_PORT, &i2s_spk_pins);
    Serial.println("[I2S Speaker] MAX98357A initialized successfully.");
  } else {
    Serial.printf("[I2S Speaker] Initialization failed: %d\n", err);
  }
}

// Play simple synthetic beep/tone through MAX98357A
void playBeep(int frequency, int durationMs, float volume = 0.3) {
  int samples = (16000 * durationMs) / 1000;
  int16_t buffer[256];
  float amplitude = 32767.0 * volume;

  for (int i = 0; i < samples; ) {
    int chunk = min((int)(sizeof(buffer) / (2 * sizeof(int16_t))), samples - i);
    for (int j = 0; j < chunk; j++) {
      float t = (float)(i + j) / 16000.0;
      int16_t sample = (int16_t)(sin(2.0 * PI * frequency * t) * amplitude);
      buffer[j * 2] = sample;     // Left
      buffer[j * 2 + 1] = sample; // Right
    }
    size_t bytesWritten = 0;
    i2s_write(I2S_SPK_PORT, buffer, chunk * 2 * sizeof(int16_t), &bytesWritten, portMAX_DELAY);
    i += chunk;
  }
}

// ================================================================
// WAV Audio Creation Helper
// ================================================================
void writeWavHeader(uint8_t *header, uint32_t pcmDataBytes) {
  uint32_t totalDataLen = pcmDataBytes + 36;
  uint32_t byteRate = SAMPLE_RATE * 1 * sizeof(int16_t);

  // RIFF chunk descriptor
  header[0] = 'R'; header[1] = 'I'; header[2] = 'F'; header[3] = 'F';
  header[4] = (uint8_t)(totalDataLen & 0xff);
  header[5] = (uint8_t)((totalDataLen >> 8) & 0xff);
  header[6] = (uint8_t)((totalDataLen >> 16) & 0xff);
  header[7] = (uint8_t)((totalDataLen >> 24) & 0xff);
  header[8] = 'W'; header[9] = 'A'; header[10] = 'V'; header[11] = 'E';

  // "fmt " sub-chunk
  header[12] = 'f'; header[13] = 'm'; header[14] = 't'; header[15] = ' ';
  header[16] = 16; header[17] = 0; header[18] = 0; header[19] = 0; // Subchunk1Size (16 for PCM)
  header[20] = 1; header[21] = 0; // AudioFormat (1 = PCM)
  header[22] = 1; header[23] = 0; // NumChannels (1 = Mono)
  header[24] = (uint8_t)(SAMPLE_RATE & 0xff);
  header[25] = (uint8_t)((SAMPLE_RATE >> 8) & 0xff);
  header[26] = (uint8_t)((SAMPLE_RATE >> 16) & 0xff);
  header[27] = (uint8_t)((SAMPLE_RATE >> 24) & 0xff);
  header[28] = (uint8_t)(byteRate & 0xff);
  header[29] = (uint8_t)((byteRate >> 8) & 0xff);
  header[30] = (uint8_t)((byteRate >> 16) & 0xff);
  header[31] = (uint8_t)((byteRate >> 24) & 0xff);
  header[32] = 2; header[33] = 0; // BlockAlign (NumChannels * BitsPerSample / 8)
  header[34] = 16; header[35] = 0; // BitsPerSample (16-bit)

  // "data" sub-chunk
  header[36] = 'd'; header[37] = 'a'; header[38] = 't'; header[39] = 'a';
  header[40] = (uint8_t)(pcmDataBytes & 0xff);
  header[41] = (uint8_t)((pcmDataBytes >> 8) & 0xff);
  header[42] = (uint8_t)((pcmDataBytes >> 16) & 0xff);
  header[43] = (uint8_t)((pcmDataBytes >> 24) & 0xff);
}

// ================================================================
// Voice Recording & Backend Transmission
// ================================================================
void recordAndProcessVoice() {
  Serial.println("[Voice] Starting recording from INMP441...");
  updateOLED("LISTENING...", "Speak clearly:", "'59 absent' OR", "'Start calling'");
  setLEDs(true, false);
  playBeep(880, 80); // Short high prompt beep

  recordedAudioBytes = 0;
  uint8_t *pcmBuffer = wavBuffer + 44; // Reserve first 44 bytes for WAV header
  size_t maxPcmBytes = WAV_BUFFER_SIZE - 44;

  int32_t rawSample[128];
  size_t bytesRead = 0;
  unsigned long startRecordTime = millis();

  // Record while Button 1 is held down or until max time (4s)
  while ((digitalRead(PIN_BTN_PTT) == LOW || (millis() - startRecordTime < 1500)) &&
         (millis() - startRecordTime < (MAX_RECORD_SEC * 1000)) &&
         (recordedAudioBytes + sizeof(int16_t) * 128 < maxPcmBytes)) {

    esp_err_t result = i2s_read(I2S_MIC_PORT, &rawSample, sizeof(rawSample), &bytesRead, 100 / portTICK_PERIOD_MS);
    if (result == ESP_OK && bytesRead > 0) {
      int samplesCount = bytesRead / sizeof(int32_t);
      for (int i = 0; i < samplesCount; i++) {
        // INMP441 24-bit data sits in the upper bits of 32-bit slot; shift down to 16-bit
        int16_t sample16 = (int16_t)(rawSample[i] >> 14);
        memcpy(pcmBuffer + recordedAudioBytes, &sample16, sizeof(int16_t));
        recordedAudioBytes += sizeof(int16_t);
      }
    }
  }

  playBeep(440, 80); // End beep

  if (recordedAudioBytes < 8000) {
    Serial.println("[Voice] Audio too short, cancelled.");
    updateOLED("AIoT READY", "Audio too short", "Hold BTN1 to speak", "System Ready");
    setLEDs(true, false);
    return;
  }

  // Prepend 44-byte WAV header
  writeWavHeader(wavBuffer, recordedAudioBytes);
  size_t totalWavBytes = recordedAudioBytes + 44;

  Serial.printf("[Voice] Uploading %u bytes of WAV audio to backend...\n", totalWavBytes);
  updateOLED("PROCESSING...", "Transcribing audio", "Parsing command...", "Please wait");
  setLEDs(true, true);

  if (WiFi.status() != WL_CONNECTED) {
    updateOLED("ERROR", "WiFi Disconnected", "Check network", "System Ready");
    setLEDs(false, true);
    return;
  }

  HTTPClient http;
  String url = "http://" + String(BACKEND_HOST) + ":" + String(BACKEND_PORT) + "/api/iot/audio-command";
  http.begin(url);
  http.addHeader("Content-Type", "audio/wav");
  http.addHeader("X-Device-ID", DEVICE_ID);

  int httpCode = http.POST(wavBuffer, totalWavBytes);
  if (httpCode == 200) {
    String payload = http.getString();
    Serial.println("[Voice Response] " + payload);

    StaticJsonDocument<512> doc;
    deserializeJson(doc, payload);

    String status = doc["status"].as<String>();
    String text = doc["recognized_text"].as<String>();
    String msg = doc["message"].as<String>();

    if (status == "CALLING_TRIGGERED") {
      playBeep(660, 100);
      delay(50);
      playBeep(880, 150);
      updateOLED("AUTOMATION", "Calling Started!", "Contacting parents", "Check dashboard");
      setLEDs(false, true);
    } else if (status == "ABSENT_MARKED") {
      playBeep(520, 100);
      int rollNo = doc["roll_number"].as<int>();
      String sName = doc["student_name"].as<String>();
      if (sName.length() > 18) sName = sName.substring(0, 18);
      updateOLED("ABSENT MARKED", "Roll: " + String(rollNo), sName, "Saved to DB");
      setLEDs(true, true);
    } else {
      updateOLED("VOICE RESULT", text.substring(0, 20), msg.substring(0, 20), "System Ready");
      setLEDs(true, false);
    }
  } else {
    Serial.printf("[HTTP Error] Code: %d\n", httpCode);
    updateOLED("ERROR", "Backend Error", "Code: " + String(httpCode), "Try again");
    setLEDs(false, true);
  }
  http.end();
}

// ================================================================
// Button 2: Start Automation Command
// ================================================================
void triggerCallingAutomation() {
  Serial.println("[BTN2] Start Automation Pressed");
  updateOLED("START CALLING", "Contacting absentees", "Connecting Twilio...", "Please wait");
  setLEDs(false, true);
  playBeep(587, 80);
  delay(40);
  playBeep(880, 150);

  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  String url = "http://" + String(BACKEND_HOST) + ":" + String(BACKEND_PORT) + "/api/iot/command";
  http.begin(url);
  http.addHeader("Content-Type", "application/json");

  StaticJsonDocument<200> doc;
  doc["action"] = "START_AUTOMATION";
  doc["device_id"] = DEVICE_ID;
  String reqBody;
  serializeJson(doc, reqBody);

  int httpCode = http.POST(reqBody);
  if (httpCode == 200) {
    String payload = http.getString();
    Serial.println("[Start Calls] " + payload);
    updateOLED("CALLS ACTIVE", "Calling all absentees", "Live status on web", "BTN1 to speak");
  } else {
    updateOLED("CALLS ERROR", "HTTP Code: " + String(httpCode), "Check backend", "Ready");
  }
  http.end();
}

// ================================================================
// Periodic Telemetry & Heartbeat
// ================================================================
void sendHeartbeat() {
  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  String url = "http://" + String(BACKEND_HOST) + ":" + String(BACKEND_PORT) + "/api/iot/heartbeat";
  http.begin(url);
  http.addHeader("Content-Type", "application/json");

  StaticJsonDocument<200> doc;
  doc["device_id"] = DEVICE_ID;
  doc["wifi_status"] = "CONNECTED";
  doc["ip_address"] = WiFi.localIP().toString();
  String reqBody;
  serializeJson(doc, reqBody);

  http.POST(reqBody);
  http.end();
}

// ================================================================
// Setup
// ================================================================
void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\n[AIoT] Initializing ESP32-S3 Smart Classroom Assistant...");

  // Buttons (Active LOW with internal pull-up)
  pinMode(PIN_BTN_PTT, INPUT_PULLUP);
  pinMode(PIN_BTN_START, INPUT_PULLUP);

  // LEDs
  pinMode(PIN_LED_GREEN, OUTPUT);
  pinMode(PIN_LED_RED, OUTPUT);
  setLEDs(false, false);

  // I2C OLED Display
  Wire.begin(OLED_SDA_PIN, OLED_SCL_PIN);
  if (display.begin(SSD1306_SWITCHCAPVCC, SCREEN_ADDRESS)) {
    Serial.println("[OLED] SSD1306 initialized.");
  } else {
    Serial.println("[OLED] Warning: SSD1306 initialization failed.");
  }

  updateOLED("AIoT SMART CLASS", "Connecting Wi-Fi...", WIFI_SSID, "Please wait");

  // Allocate WAV Buffer in PSRAM or Heap
  if (psramFound()) {
    wavBuffer = (uint8_t *)ps_malloc(WAV_BUFFER_SIZE);
    Serial.printf("[Memory] Allocated %u bytes in PSRAM\n", WAV_BUFFER_SIZE);
  } else {
    wavBuffer = (uint8_t *)malloc(WAV_BUFFER_SIZE);
    Serial.printf("[Memory] Allocated %u bytes in DRAM\n", WAV_BUFFER_SIZE);
  }

  // Setup I2S Peripherals
  setupI2SMicrophone();
  setupI2SSpeaker();

  // Connect to WiFi
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  int retries = 0;
  while (WiFi.status() != WL_CONNECTED && retries < 25) {
    delay(400);
    Serial.print(".");
    retries++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\n[Wi-Fi] Connected! IP: " + WiFi.localIP().toString());
    setLEDs(true, false);
    playBeep(1046, 120); // High C chime
    updateOLED("AIoT READY", "WiFi: Connected", "IP: " + WiFi.localIP().toString(), "BTN1: Talk | BTN2: Call");
  } else {
    Serial.println("\n[Wi-Fi] Connection failed. Offline mode active.");
    setLEDs(false, true);
    updateOLED("AIoT OFFLINE", "WiFi Failed", "Check SSID & Pass", "System Ready");
  }
}

// ================================================================
// Main Loop
// ================================================================
void loop() {
  // 1. Button 1: PTT Voice Attendance Trigger
  if (digitalRead(PIN_BTN_PTT) == LOW) {
    delay(40); // Debounce
    if (digitalRead(PIN_BTN_PTT) == LOW) {
      recordAndProcessVoice();
      while (digitalRead(PIN_BTN_PTT) == LOW) delay(10);
    }
  }

  // 2. Button 2: Start Automation Trigger
  if (digitalRead(PIN_BTN_START) == LOW) {
    delay(40); // Debounce
    if (digitalRead(PIN_BTN_START) == LOW) {
      triggerCallingAutomation();
      while (digitalRead(PIN_BTN_START) == LOW) delay(10);
    }
  }

  // 3. Heartbeat
  if (millis() - lastHeartbeat > HEARTBEAT_INTERVAL_MS) {
    lastHeartbeat = millis();
    sendHeartbeat();
  }

  delay(20);
}

