#include <WiFi.h>
#include <Firebase_ESP_Client.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_NeoPixel.h>
// Helper headers for Firebase
#include "addons/TokenHelper.h"
#include "addons/RTDBHelper.h"

// --- Credentials ---
#define WIFI_SSID "PROXIMA_CENTAURI"
#define WIFI_PASSWORD "135792468"
#define API_KEY "yXlmlSiSdkUHY3VV683yIiehqN6i4NRqbeNIUXpi"
#define DATABASE_URL "database-92ee7-default-rtdb.asia-southeast1.firebasedatabase.app"

// --- Hardware Pins ---
#define PIR_PIN        4
#define RELAY_PIN      5
#define RGB_PIN        48 
#define SDA_PIN        8
#define SCL_PIN        9
#define ACS_PIN        1  

// --- 20A Calibration ---
const float sensitivity = 100.0;
const float dcVoltage = 5.0; 
float offsetVoltage = 2.25; 
const float noiseThreshold = 0.20; 

// --- Cloud & State Timing ---
unsigned long lastPushTime = 0;
const unsigned long PUSH_INTERVAL = 10000; // 10,000 milliseconds = 10 seconds; // 5 Minutes
bool lastRelayState = false;

// Objects
FirebaseData fbdo;
FirebaseAuth auth;
FirebaseConfig config;
Adafruit_SSD1306 display(128, 64, &Wire, -1);
Adafruit_NeoPixel pixels(1, RGB_PIN, NEO_GRB + NEO_KHZ800);

void setup() {
  pixels.begin();
  pixels.setBrightness(20);
  
  Wire.begin(SDA_PIN, SCL_PIN);
  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  display.clearDisplay();

  pinMode(PIR_PIN, INPUT);
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, LOW); 
  
  analogReadResolution(12);
  analogSetAttenuation(ADC_11db); 

  // --- CRITICAL HOTSPOT STABILITY FIXES ---
  WiFi.disconnect(true); 
  delay(1000);
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false); // Disables radio power saving for stable hotspot connection
  
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  
  int timeout = 0;
  while (WiFi.status() != WL_CONNECTED && timeout < 60) {
    delay(500);
    timeout++;
    
    // Visual feedback on OLED during connection
    display.clearDisplay();
    display.setTextColor(WHITE);
    display.setTextSize(1);
    display.setCursor(0, 10);
    display.print("Connecting to WiFi...");
    display.setCursor(0, 30);
    display.print("SSID: "); display.print(WIFI_SSID);
    display.setCursor(0, 50);
    display.print("Attempt: "); display.print(timeout);
    display.display();

    pixels.setPixelColor(0, pixels.Color(0, 0, 255)); // Blink Blue
    pixels.show();
    delay(100);
    pixels.setPixelColor(0, pixels.Color(0, 0, 0));
    pixels.show();
  }

  // Final connection status on LED
  if (WiFi.status() == WL_CONNECTED) {
    pixels.setPixelColor(0, pixels.Color(0, 255, 0)); // Green
  } else {
    pixels.setPixelColor(0, pixels.Color(255, 0, 255)); // Purple (Failed)
  }
  pixels.show();

  // --- Firebase Configuration ---
  config.api_key = API_KEY;
  config.database_url = DATABASE_URL;
  config.signer.test_mode = true; 

  Firebase.begin(&config, &auth);
  Firebase.reconnectWiFi(true);
}

float getAmpsDC() {
  long sumRaw = 0;
  int samples = 1500; 
  for (int i = 0; i < samples; i++) {
    sumRaw += analogRead(ACS_PIN);
  }
  float avgRaw = (float)sumRaw / samples;
  float pinVoltage = (avgRaw / 4095.0) * 3.3;
  float sensorVoltage = pinVoltage * 1.5; 
  float current = (sensorVoltage - offsetVoltage) / (sensitivity / 1000.0);
  
  if (abs(current) < noiseThreshold) current = 0.00;
  return abs(current);
}

void loop() {
  int motion = digitalRead(PIR_PIN);
  bool currentRelayState = (motion == HIGH);

  // --- OLED & RELAY RECOVERY (Fixes "White Line" Issue) ---
  if (currentRelayState != lastRelayState) {
    digitalWrite(RELAY_PIN, currentRelayState);
    
    // Give the electrical spark time to settle
    delay(150); 
    
    // Re-initialize OLED to clear any interference-induced lines
    display.begin(SSD1306_SWITCHCAPVCC, 0x3C); 
    display.clearDisplay();
    
    lastRelayState = currentRelayState;
  }

  // --- Auto-Healing WiFi ---
  if (WiFi.status() != WL_CONNECTED) {
    WiFi.reconnect();
  }

  // RGB Status: Green = Motion, Red = No Motion
  pixels.setPixelColor(0, motion ? pixels.Color(0, 255, 0) : pixels.Color(255, 0, 0));
  pixels.show();

  float amps = getAmpsDC();
  float watts = amps * dcVoltage;

  // Local Display Update
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(WHITE);
  display.setCursor(0, 0);
  display.print(motion ? "LOAD: ACTIVE" : "LOAD: IDLE");
  display.setCursor(85, 0);
  display.print(WiFi.status() == WL_CONNECTED ? "CLOUD" : "DISC");
  display.drawFastHLine(0, 10, 128, WHITE);

  display.setCursor(0, 22);
  display.setTextSize(2);
  display.print(amps, 2); display.print(" A");
  display.setCursor(0, 46);
  display.print(watts, 1); display.print(" W");
  display.display();

  // --- Firebase Cloud Push (Only when load is drawing current) ---
  if (millis() - lastPushTime >= PUSH_INTERVAL || lastPushTime == 0) {
    FirebaseJson json;
    json.add("amps", amps);
    json.add("watts", watts);
    json.add("motion", (bool)motion);
    json.set("timestamp/.sv", "timestamp"); 
    
    if (Firebase.RTDB.pushJSON(&fbdo, "/energy_logs", &json)) {
      lastPushTime = millis();
      // Blue Flash = Data Sent
      pixels.setPixelColor(0, pixels.Color(0, 0, 255));
      pixels.show();
    }
  }

  delay(50); 
}