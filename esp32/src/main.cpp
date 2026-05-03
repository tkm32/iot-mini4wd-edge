#include <Arduino.h>
#include <ArduinoJson.h>
#include <MQTTClient.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <WiFiMulti.h>
#include <esp_timer.h>
#include <time.h>

#include "Accelerometer.h"
#include "StatusLed.h"
#include "certificates.h"
#include "esp_pm.h"
#include "esp_system.h"

// ピン定義
const int PIN_PWM_FW = A18;      // 前進用PWM出力ピン
const int PIN_PWM_BK = A19;      // 後退用PWM出力ピン
const int PIN_HALL_SENSOR = 16;  // ホールセンサー入力ピン
const int PIN_VBAT = 32;         // バッテリー電圧測定ピン
const int PIN_THERMISTOR = 33;   // サーミスタ（温度センサー）ピン
const int PIN_ACC_X = 39;        // X軸加速度センサーピン
const int PIN_ACC_Y = 34;        // Y軸加速度センサーピン
const int PIN_ACC_Z = 35;        // Z軸加速度センサーピン
const int PIN_STATUS = 19;       // ステータスLEDピン

// デバッグモード設定
#define DEBUG_TIMING 0  // タイミングデバッグを有効化

// サンプリング設定
#define SAMPLE_PERIOD_US 20000    // 20ms = 50Hz
#define SAMPLES_PER_PAYLOAD 125   // 2.5秒分のサンプル数 (50Hz * 2.5s = 125)
#define TIMING_DEBUG_SAMPLES 500  // デバッグ用処理時間測定サンプル数

// ADC変換係数
const float VBAT_ADC_GAIN = 1.5 * 0.001;
const float MOTOR_TEMP_ADC_GAIN = 0.044371;
const float MOTOR_TEMP_OFFSET = -10.773;

// スロットル制御定数
// #define THROTTLE_FW_MAX 255
// #define THROTTLE_FW_MIN 150
// #define THROTTLE_BK_MAX 235
// #define THROTTLE_BK_MIN 150
#define THROTTLE_FW_MAX 63
#define THROTTLE_FW_MIN 50
#define THROTTLE_BK_MAX 60
#define THROTTLE_BK_MIN 42

// 小数点以下2桁で四捨五入するインライン関数
inline float round2(float value) { return (int)(value * 100 + 0.5) / 100.0; }
inline float round1(float value) { return (int)(value * 10 + 0.5) / 10.0; }

// NTP時刻同期用基準時刻（関数定義より前に宣言）
time_t g_ntp_reference_time = 0;  // NTP同期時の実時刻（秒）
int64_t g_esp_reference_time_us =
    0;  // NTP同期時のESP32システム時刻（マイクロ秒）

// NTP時刻同期の設定
void setupNTP() {
  // NTPサーバーとタイムゾーンを設定（UTC）
  configTime(0 * 3600, 0, "ntp.nict.jp", "time.google.com", "pool.ntp.org");

  Serial.print("Waiting for NTP time sync");
  struct tm timeinfo;
  int retry = 0;
  const int max_retry = 10;

  while (!getLocalTime(&timeinfo) && retry < max_retry) {
    Serial.print(".");
    delay(1000);
    retry++;
  }

  if (retry >= max_retry) {
    Serial.println("\nFailed to obtain time from NTP server");
    g_ntp_reference_time = 0;  // NTP同期失敗を示す
    g_esp_reference_time_us = 0;
  } else {
    Serial.println("\nNTP time synchronized successfully");
    Serial.printf("Current time: %04d-%02d-%02d %02d:%02d:%02d\n",
                  timeinfo.tm_year + 1900, timeinfo.tm_mon + 1,
                  timeinfo.tm_mday, timeinfo.tm_hour, timeinfo.tm_min,
                  timeinfo.tm_sec);

    // 基準時刻を保存
    g_ntp_reference_time = mktime(&timeinfo);
    g_esp_reference_time_us = esp_timer_get_time();

    Serial.printf("Reference time saved: NTP=%ld, ESP=%lld\n",
                  g_ntp_reference_time, g_esp_reference_time_us);
  }
}

// マイクロ秒をISO8601形式に変換する関数（NTP同期済み時刻を使用）
void formatTimestamp(int64_t timestamp_us, char* buffer, size_t buffer_size) {
  // NTP同期が失敗している場合のフォールバック
  if (g_ntp_reference_time == 0 || g_esp_reference_time_us == 0) {
    Serial.println("Warning: NTP not synchronized, using system time");
    int64_t seconds = timestamp_us / 1000000;
    int64_t microseconds = timestamp_us % 1000000;
    int64_t milliseconds = microseconds / 1000;
    snprintf(buffer, buffer_size, "1970-01-01T00:%02lld:%02lld.%03lldZ",
             (seconds / 60) % 60, seconds % 60, milliseconds);
    return;
  }

  // 実際のタイムスタンプを計算（マイクロ秒精度）
  int64_t timestamp_total_us = (int64_t)g_ntp_reference_time * 1000000LL +
                               timestamp_us - g_esp_reference_time_us;

  // 秒とマイクロ秒に分離
  time_t timestamp_sec = timestamp_total_us / 1000000LL;
  int64_t remaining_us = timestamp_total_us % 1000000LL;
  // if (remaining_us < 0) {
  //   timestamp_sec--;
  //   remaining_us += 1000000LL;
  // }
  int64_t milliseconds = remaining_us / 1000;

  struct tm* timestamp_tm = localtime(&timestamp_sec);

  // ISO8601形式でフォーマット（JST）
  snprintf(buffer, buffer_size, "%04d-%02d-%02dT%02d:%02d:%02d.%03lldZ",
           timestamp_tm->tm_year + 1900, timestamp_tm->tm_mon + 1,
           timestamp_tm->tm_mday, timestamp_tm->tm_hour, timestamp_tm->tm_min,
           timestamp_tm->tm_sec, milliseconds);
}

// グローバル変数
WiFiClientSecure net = WiFiClientSecure();
MQTTClient client = MQTTClient(256);
StaticJsonDocument<10240> telemetry_doc;  // 30KB -> 10KB (安全率約1.5倍)
char jsonBuffer[10240];                   // 30KB -> 10KB (安全率約1.5倍)
String commandTopic = String("cmd/") + DEVICE_ID + "/throttle";
String telemetryTopic = String("data/") + DEVICE_ID + "/telemetry";
String testTopic = String("data/") + DEVICE_ID + "/test";

Preferences preferences;
StatusLed statusLed(PIN_STATUS);
WiFiMulti wifiMulti;
Accelerometer accelerometer(PIN_ACC_X, PIN_ACC_Y, PIN_ACC_Z, preferences);

String ssid = "YOUR_SSID";
String password = "YOUR_PASSWORD";

volatile int g_throttle = 0;
volatile uint32_t g_hall_interrupt_count = 0;
volatile uint32_t g_lastIsrAt = 0;

// サンプリング用変数（改修版）
int64_t g_next_target_time_us = 0;    // 次のサンプル目標時刻
int64_t g_payload_start_time_us = 0;  // 現在のペイロードの開始時刻
int g_payload_sample_count = 0;       // ペイロード内のサンプル数
bool g_payload_ready = false;
int64_t g_last_speed_calc_time_us = 0;  // 前回の速度計算時刻（マイクロ秒）

// デバッグ用処理時間測定
long g_loop_times[TIMING_DEBUG_SAMPLES];
int g_timing_sample_count = 0;

#if DEBUG_TIMING
// タイミングデバッグ用変数
long g_timing_errors[TIMING_DEBUG_SAMPLES];  // サンプリング時刻のズレ記録
int g_timing_error_count = 0;
#endif

// GPIO割り込みハンドラ
void IRAM_ATTR handleHallInterrupt() {
  uint32_t current_time = millis();
  if (current_time - g_lastIsrAt > 5) {  // 5ms debounce
    g_lastIsrAt = current_time;
    g_hall_interrupt_count++;
  }
}

// PWM比率計算（volatile変数の安全な読み取り）
int pwm_ratio() {
  int throttle = g_throttle;  // 一度だけ読み取り
  int t = 0;
  if (throttle > 0) {
    if (throttle > 100) throttle = 100;
    t = (THROTTLE_FW_MIN * (100 - throttle) + THROTTLE_FW_MAX * throttle) / 100;
  } else if (throttle < 0) {
    if (throttle < -100) throttle = -100;
    t = (THROTTLE_BK_MIN * (100 + throttle) - THROTTLE_BK_MAX * throttle) / 100;
  }
  return t;
}

// WiFi/MQTT接続
void connect() {
  // WiFi状態チェックのみ（再接続は行わない）
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi not connected - skipping MQTT connection");
    return;
  }

  Serial.print("\nconnecting to AWS IoT ");
  while (!client.connect(DEVICE_ID)) {
    Serial.print(".");
    delay(1000);
  }

  Serial.println("\nconnected!");
  client.subscribe(commandTopic, 1);
}

// MQTTメッセージハンドラ
void messageHandler(String& topic, String& payload) {
  Serial.println("incoming: " + topic + " - " + payload);

  if (topic == commandTopic) {
    StaticJsonDocument<200> doc;
    deserializeJson(doc, payload);
    if (doc.containsKey("command")) {
      int th_cmd = doc["command"].as<int>();
      g_throttle = th_cmd;
      Serial.println("Throttle set to: " + String(th_cmd));
    }
  }
}

// テレメトリデータ送信
void sendTelemetryData() {
  // MQTT送信成功を通知するために予めLEDをOFF
  statusLed.setStatus(0);
  if (!g_payload_ready) return;

  // JSONをシリアライズして送信
  size_t jsonSize = serializeJson(telemetry_doc, jsonBuffer);

  if (client.publish(telemetryTopic, jsonBuffer)) {
#if DEBUG_TIMING
    Serial.println("Telemetry data sent successfully");
    Serial.print("JSON size: ");
#endif
    Serial.println(jsonSize);
    // MQTT送信成功時：LEDをON
    statusLed.setStatus(1);
  } else {
    Serial.println("Failed to send telemetry data");
  }

  g_payload_ready = false;
}

// デバッグ用処理時間統計出力
void printTimingStats() {
  if (g_timing_sample_count < TIMING_DEBUG_SAMPLES) return;

  Serial.println("=== Loop Processing Time Stats (us) ===");
  for (int i = 0; i < TIMING_DEBUG_SAMPLES; i++) {
    Serial.println(g_loop_times[i]);
  }

  g_timing_sample_count = 0;  // リセット
}

#if DEBUG_TIMING
// タイミングエラー統計出力
void printTimingErrorStats() {
  if (g_timing_error_count < TIMING_DEBUG_SAMPLES) return;

  Serial.println("=== Sampling Timing Error Stats (us) ===");
  for (int i = 0; i < TIMING_DEBUG_SAMPLES; i++) {
    Serial.println(g_timing_errors[i]);
  }

  g_timing_error_count = 0;  // リセット
}
#endif

void setup() {
  Serial.begin(115200);
  delay(500);

  esp_pm_config_esp32_t pm_config;
  pm_config.max_freq_mhz = 80;
  pm_config.min_freq_mhz = 80;
  pm_config.light_sleep_enable = false;
  esp_pm_configure(&pm_config);

  Serial.print("CPU Frequency: ");
  Serial.print(ESP.getCpuFreqMHz());
  Serial.println(" MHz");

  // PWMピン設定
  ledcAttach(PIN_PWM_FW, 12000, 6);
  ledcAttach(PIN_PWM_BK, 12000, 6);
  pinMode(PIN_HALL_SENSOR, INPUT);
  pinMode(PIN_VBAT, ANALOG);
  pinMode(PIN_THERMISTOR, ANALOG);

  // 割り込み設定
  attachInterrupt(digitalPinToInterrupt(PIN_HALL_SENSOR), handleHallInterrupt,
                  FALLING);

  statusLed.setStatus(1);
  statusLed.blink(500, 6);

  // 加速度センサー初期化
  if (!accelerometer.loadCalibration()) {
    Serial.println(
        "加速度センサーのキャリブレーション値が保存されていませんでした");
    accelerometer.calibrate();
  }
  accelerometer.setFilter(true, 0.2);

  // Wi-Fi Start
  Serial.print("SSID (hardcoded): ");
  Serial.println(ssid);
  Serial.print("Password (hardcoded): ");
  Serial.println(password);

  preferences.begin("credentials", false);

  // フラッシュメモリにSSIDとパスワードを保存（初回のみ実行）
  preferences.putString("ssid", ssid);
  preferences.putString("password", password);

  ssid = preferences.getString("ssid", "");
  password = preferences.getString("password", "");

  preferences.end();

  if (ssid == "" || password == "") {
    Serial.println("No Wi-Fi credentials found in flash memory!");
    Serial.println("Please run the credentials storage sketch first.");
    return;  // 認証情報がない場合は実行を停止
  }

  // 認証情報が見つかったため、接続を試みる
  Serial.println("Found Wi-Fi credentials in flash memory:");
  Serial.print("SSID: ");
  Serial.println(ssid);
  Serial.print("Password: ");
  Serial.println(password);

  delay(1500);
  statusLed.setStatus(0);  // LOW

  // WiFi/MQTT接続を有効化
  Serial.println("Starting WiFi connection...");
  wifiMulti.addAP(ssid.c_str(), password.c_str());
  while (wifiMulti.run() != WL_CONNECTED) {
    statusLed.setStatus(1 - statusLed.getStatus());
    Serial.print(".");
    delay(500);
  }
  Serial.print("Local IP Address: ");
  Serial.println(WiFi.localIP());

  // NTP時刻同期の準備
  delay(500);
  Serial.println("Starting NTP time synchronization...");
  setupNTP();
  Serial.println("NTP synchronization process completed.");

  net.setCACert(rootCA);
  net.setCertificate(certificate);
  net.setPrivateKey(privateKey);

  client.begin(AWS_IOT_ENDPOINT, AWS_IOT_PORT, net);
  client.onMessage(messageHandler);
  connect();

  statusLed.setStatus(1);

  Serial.println("Setup complete, starting sampling loop");
#if DEBUG_TIMING
  Serial.println("DEBUG_TIMING enabled - detailed timing analysis active");
#endif

  // 初期時刻設定（setup()の最後尾で実行）
  g_next_target_time_us =
      esp_timer_get_time() + 100000;  // 100msの猶予を持たせる
  g_payload_sample_count = 0;
}

void loop() {
#if DEBUG_TIMING
  int64_t loop_start_time = esp_timer_get_time();
#endif

  // MQTT処理（サンプリング前に実行）
  if (!client.connected()) {
    Serial.println("Reconnect ...");
    connect();
  }
  client.loop();

  // ペイロード初期化
  if (g_payload_sample_count == 0) {
    // JSONクリアして初期化
    telemetry_doc.clear();
    telemetry_doc["device_id"] = DEVICE_ID;
    JsonArray sensors = telemetry_doc.createNestedArray("sensors");

    // 加速度センサー用オブジェクト作成（50Hz、125サンプル）
    JsonObject accSensor = sensors.createNestedObject();
    accSensor["sensor_id"] = "accelerometer";
    accSensor["sampling_period"] = SAMPLE_PERIOD_US / 1000;  // 20ms
    accSensor.createNestedArray("values");

    // バッテリー電圧用オブジェクト作成（1サンプル/ペイロード）
    JsonObject battSensor = sensors.createNestedObject();
    battSensor["sensor_id"] = "battery_voltage";
    battSensor["sampling_period"] =
        (SAMPLE_PERIOD_US * SAMPLES_PER_PAYLOAD) / 1000;  // 2500ms
    battSensor.createNestedArray("values");

    // モーター温度用オブジェクト作成（1サンプル/ペイロード）
    JsonObject tempSensor = sensors.createNestedObject();
    tempSensor["sensor_id"] = "motor_temperature";
    tempSensor["sampling_period"] =
        (SAMPLE_PERIOD_US * SAMPLES_PER_PAYLOAD) / 1000;  // 2500ms
    tempSensor.createNestedArray("values");

    // 速度用オブジェクト作成（10Hz、25サンプル）
    JsonObject speedSensor = sensors.createNestedObject();
    speedSensor["sensor_id"] = "speed";
    speedSensor["sampling_period"] = SAMPLE_PERIOD_US * 5 / 1000;  // 100ms
    speedSensor.createNestedArray("values");
  }

  // 次のサンプル時刻まで待機（精密なタイミング制御）
  int64_t delay_needed = g_next_target_time_us - esp_timer_get_time();
#if DEBUG_TIMING
  long _delay_needed = delay_needed;
#endif

  if (delay_needed > 0) {
    if (delay_needed >= 1000) {
      delay((unsigned long)(delay_needed / 1000));
      delay_needed = delay_needed % 1000;
    }
    if (delay_needed > 0) {
      delayMicroseconds((unsigned int)delay_needed);
    }
  }

  // サンプリング実行時刻を記録（delay直後）
  int64_t actual_sample_time = esp_timer_get_time();
  int64_t timing_error = actual_sample_time - g_next_target_time_us;

  // センサー値取得（タイミング制御直後に実行）
  float acc_x, acc_y, acc_z;
  accelerometer.readAll(acc_x, acc_y, acc_z);

  // JSONに直接格納

  // 加速度センサー: 50Hz（全サンプル）
  JsonArray accValues = telemetry_doc["sensors"][0]["values"];
  JsonObject accValue = accValues.createNestedObject();
  accValue["x"] = round2(acc_x);
  accValue["y"] = round2(acc_y);
  accValue["z"] = round2(acc_z);

  // 速度センサー: 10Hz（5サンプルに1回）
  if (g_payload_sample_count % 5 == 3) {
    // 現在時刻と前回の速度計算時刻の差分から経過時間を計算
    int64_t elapsed_time_us;

    if (g_last_speed_calc_time_us == 0) {
      // 初回の速度計算時は、デフォルトの0.1秒を使用
      elapsed_time_us = 100000;
    } else {
      // 経過時間をマイクロ秒から秒に変換（浮動小数点数）
      elapsed_time_us = actual_sample_time - g_last_speed_calc_time_us;
    }

    // 実際の経過時間を使用して速度を計算
    float speed = g_hall_interrupt_count * KPH_PER_HALL_COUNT * 1000000.0 /
                  elapsed_time_us;

    // 前回の速度計算時刻を更新
    g_last_speed_calc_time_us = actual_sample_time;

    g_hall_interrupt_count = 0;  // リセット
    JsonArray speedValues = telemetry_doc["sensors"][3]["values"];
    JsonObject speedValue = speedValues.createNestedObject();
    speedValue["speed"] = round1(speed);
  }

  // バッテリー電圧・モーター温度: 1サンプル/ペイロード（28サンプル目のみ）
  if (g_payload_sample_count == 27) {
    float vbat = VBAT_ADC_GAIN * analogReadMilliVolts(PIN_VBAT);
    float motor_temp =
        MOTOR_TEMP_ADC_GAIN * analogReadMilliVolts(PIN_THERMISTOR) +
        MOTOR_TEMP_OFFSET;

    JsonArray battValues = telemetry_doc["sensors"][1]["values"];
    JsonObject battValue = battValues.createNestedObject();
    battValue["voltage"] = round2(vbat);

    JsonArray tempValues = telemetry_doc["sensors"][2]["values"];
    JsonObject tempValue = tempValues.createNestedObject();
    tempValue["temperature"] = round1(motor_temp);
  }

  // ペイロード開始時の時刻記録
  if (g_payload_sample_count == 0) {
    g_payload_start_time_us = actual_sample_time;
    char timeStr[32];
    formatTimestamp(g_payload_start_time_us, timeStr, sizeof(timeStr));

    telemetry_doc["sensors"][0]["start_time"] = timeStr;  // accelerometer
    telemetry_doc["sensors"][1]["start_time"] = timeStr;  // battery_voltage
    telemetry_doc["sensors"][2]["start_time"] = timeStr;  // motor_temperature
    telemetry_doc["sensors"][3]["start_time"] = timeStr;  // speed
  }

  // ペイロード送信後（次のペイロードの最初のサンプルの準備）
  if (g_payload_sample_count == 0) {
    g_next_target_time_us = actual_sample_time + SAMPLE_PERIOD_US;
  } else {
    // ペイロード内の2番目以降のサンプルは忠実にSAMPLE_PERIOD_USずつ増加
    g_next_target_time_us += SAMPLE_PERIOD_US;
  }

  // カウンタ更新
  g_payload_sample_count++;

#if DEBUG_TIMING
  // タイミングエラー記録（デバッグモード）
  if (g_timing_error_count < TIMING_DEBUG_SAMPLES) {
    g_timing_errors[g_timing_error_count] = (long)timing_error;
    g_timing_error_count++;
  } else {
    printTimingErrorStats();
  }
#endif

  // PWM制御
  if (g_throttle > 0) {
    ledcWrite(PIN_PWM_FW, pwm_ratio());
    ledcWrite(PIN_PWM_BK, 0);
  } else {
    ledcWrite(PIN_PWM_FW, 0);
    ledcWrite(PIN_PWM_BK, pwm_ratio());
  }

  // ペイロード送信
  if (g_payload_sample_count >= SAMPLES_PER_PAYLOAD) {
    g_payload_ready = true;
    g_payload_sample_count = 0;  // ペイロード内カウンタのみリセット

#if DEBUG_TIMING
    Serial.println("Payload ready for transmission");
#endif

    // MQTT送信を有効化
    sendTelemetryData();
  }

#if DEBUG_TIMING
  // 処理時間測定
  int64_t loop_end_time = esp_timer_get_time();
  // unsigned long processing_time_us =
  //     (unsigned long)(loop_end_time - loop_start_time);

  // デバッグ用処理時間記録
  if (g_timing_sample_count < TIMING_DEBUG_SAMPLES) {
    g_loop_times[g_timing_sample_count] = _delay_needed;
    g_timing_sample_count++;
  } else {
    printTimingStats();
  }
#endif
}
