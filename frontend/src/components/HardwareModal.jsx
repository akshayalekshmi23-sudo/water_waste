import React from 'react';
import { X, Cpu, Wifi, ArrowRight, ShieldCheck, Code2 } from 'lucide-react';

export default function HardwareModal({ isOpen, onClose }) {
  if (!isOpen) return null;

  const esp32Code = `// AquaGuard AI - ESP32 + YF-S201 Water Flow Telemetry Client
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

const char* ssid = "CAMPUS_IOT_WIFI";
const char* password = "WIFI_PASSWORD";
const char* serverUrl = "http://192.168.1.100:8000/api/sensor-data";
const char* SENSOR_ID = "S001"; // Hostel A Ground Floor

const byte FLOW_PIN = 4; // GPIO 4 (Yellow pulse wire via voltage divider)
volatile int pulseCount = 0;
float flowRateLPM = 0.0;
unsigned long oldTime = 0;

void IRAM_ATTR pulseCounter() {
  pulseCount++;
}

void setup() {
  Serial.begin(115200);
  pinMode(FLOW_PIN, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(FLOW_PIN), pulseCounter, FALLING);

  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\\nWiFi Connected. IP: " + WiFi.localIP().toString());
}

void loop() {
  // Compute flow every 3 seconds
  if ((millis() - oldTime) > 3000) {
    detachInterrupt(digitalPinToInterrupt(FLOW_PIN));
    
    // YF-S201 calibration factor: Pulse frequency (Hz) = 7.5Q (Q in L/min)
    // Flow Rate (L/min) = (pulseCount / 3.0 sec) / 7.5
    flowRateLPM = ((float)pulseCount / 3.0) / 7.5;
    
    pulseCount = 0;
    oldTime = millis();
    attachInterrupt(digitalPinToInterrupt(FLOW_PIN), pulseCounter, FALLING);

    // Send HTTP POST to FastAPI backend
    if (WiFi.status() == WL_CONNECTED) {
      HTTPClient http;
      http.begin(serverUrl);
      http.addHeader("Content-Type", "application/json");

      StaticJsonDocument<200> doc;
      doc["sensor_id"] = SENSOR_ID;
      doc["flow_rate_lpm"] = flowRateLPM;
      doc["duration_seconds"] = 3.0;

      String requestBody;
      serializeJson(doc, requestBody);

      int httpResponseCode = http.POST(requestBody);
      Serial.printf("Flow: %.2f LPM | HTTP Code: %d\\n", flowRateLPM, httpResponseCode);
      http.end();
    }
  }
}`;

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Cpu size={22} color="#06b6d4" />
            <h2 style={{ fontSize: '1.2rem', fontWeight: 700, color: '#ffffff' }}>
              Hardware Integration Architecture: ESP32 + YF-S201
            </h2>
          </div>
          <button
            onClick={onClose}
            className="btn btn-secondary"
            style={{ padding: '6px', borderRadius: '50%' }}
          >
            <X size={18} />
          </button>
        </div>

        <div style={{ fontSize: '0.86rem', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={{ background: 'rgba(6, 182, 212, 0.08)', border: '1px solid rgba(6, 182, 212, 0.25)', borderRadius: '8px', padding: '12px 16px' }}>
            <div style={{ fontWeight: 600, color: '#38bdf8', marginBottom: '4px' }}>
              Seamless Transition from Simulation to Physical Hardware
            </div>
            AquaGuard AI is intentionally architected with identical payload contracts.
            The exact same REST endpoint <code>POST /api/sensor-data</code> that receives synthetic pulses will directly accept physical telemetry from ESP32 IoT nodes without backend code modification.
          </div>

          <div>
            <h3 style={{ fontSize: '0.95rem', fontWeight: 600, color: '#f8fafc', marginBottom: '8px' }}>
              1. Physical Flow Sensor & Microcontroller Specifications
            </h3>
            <ul style={{ paddingLeft: '20px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
              <li><strong>Microcontroller:</strong> ESP32 DevKit V1 (32-bit dual-core, onboard 2.4 GHz Wi-Fi).</li>
              <li><strong>Flow Sensor:</strong> YF-S201 Hall-Effect Turbine Water Flow Sensor (1/2" pipe thread, 1–30 LPM capacity, 5V supply).</li>
              <li><strong>Pulse Characteristic:</strong> 450 pulses per liter (Frequency <code>f = 7.5 × Q</code>, where Q is in LPM).</li>
              <li><strong>Logic Level Consideration:</strong> YF-S201 signal is 5V; use a simple resistive voltage divider (1kΩ + 2kΩ) to scale signal to ESP32 3.3V GPIO safe level.</li>
            </ul>
          </div>

          <div>
            <h3 style={{ fontSize: '0.95rem', fontWeight: 600, color: '#f8fafc', marginBottom: '8px' }}>
              2. Wiring Concept
            </h3>
            <pre className="code-block" style={{ color: '#a5f3fc' }}>
{`  +------------------+         +-------------------------------+
  | YF-S201 Sensor   |         | ESP32 DevKit V1               |
  |                  |         |                               |
  |  Red   (5V VCC)  +-------->+ VIN (5V Supply from USB)      |
  |  Black (GND)     +-------->+ GND                           |
  |  Yellow (Pulse)  +--[1kΩ]--+ GPIO 4 (Interrupt pin)        |
  |                  |    |    |                               |
  +------------------+  [2kΩ]  +-------------------------------+
                          |
                         GND`}
            </pre>
          </div>

          <div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
              <h3 style={{ fontSize: '0.95rem', fontWeight: 600, color: '#f8fafc' }}>
                3. Ready-to-Flash Arduino C++ Code
              </h3>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Libraries: WiFi.h, HTTPClient.h, ArduinoJson</span>
            </div>
            <pre className="code-block" style={{ maxHeight: '240px' }}>
              <code>{esp32Code}</code>
            </pre>
          </div>
        </div>

        <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '16px' }}>
          <button onClick={onClose} className="btn btn-primary">
            Close Guide
          </button>
        </div>
      </div>
    </div>
  );
}

