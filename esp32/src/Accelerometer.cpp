#include "Accelerometer.h"

Accelerometer::Accelerometer(uint8_t x_pin, uint8_t y_pin, uint8_t z_pin,
                             Preferences& preferences)
    : pin_x(x_pin),
      pin_y(y_pin),
      pin_z(z_pin),
      x_offset(DEFAULT_OFFSET),
      y_offset(DEFAULT_OFFSET),
      z_offset(DEFAULT_OFFSET),
      gain(DEFAULT_GAIN),
      prefs(preferences),
      last_x(0),
      last_y(0),
      last_z(0),
      last_read_time(0),
      filter_enabled(false),
      filter_alpha(DEFAULT_FILTER_ALPHA),
      filtered_x(0),
      filtered_y(0),
      filtered_z(0) {
  // アナログピンの設定
  pinMode(pin_x, ANALOG);
  pinMode(pin_y, ANALOG);
  pinMode(pin_z, ANALOG);
}

bool Accelerometer::loadCalibration() {
  prefs.begin("acc_calib", true);

  x_offset = prefs.getFloat("acc_x_offset", DEFAULT_OFFSET);
  y_offset = prefs.getFloat("acc_y_offset", DEFAULT_OFFSET);
  z_offset = prefs.getFloat("acc_z_offset", DEFAULT_OFFSET);
  gain = prefs.getFloat("acc_gain", DEFAULT_GAIN);

  prefs.end();

  // デフォルト値と同じ場合はキャリブレーションが必要
  if (x_offset == DEFAULT_OFFSET || y_offset == DEFAULT_OFFSET ||
      z_offset == DEFAULT_OFFSET || gain == DEFAULT_GAIN) {
    Serial.println(
        "加速度センサーのキャリブレーション値が見つかりませんでした");
    return false;
  }

  Serial.println("加速度センサーのキャリブレーション値を読み込みました:");
  Serial.print("X軸オフセット: ");
  Serial.println(x_offset);
  Serial.print("Y軸オフセット: ");
  Serial.println(y_offset);
  Serial.print("Z軸オフセット: ");
  Serial.println(z_offset);
  Serial.print("ゲイン: ");
  Serial.println(gain);

  return true;
}

void Accelerometer::calibrate() {
  Serial.println("加速度センサーのキャリブレーションを開始します...");

  // 複数回の測定値の平均を取る
  const int numSamples = 5;
  uint32_t sum_x = 0, sum_y = 0, sum_z = 0;

  for (int i = 0; i < numSamples; i++) {
    sum_x += analogRead(pin_x);
    sum_y += analogRead(pin_y);
    sum_z += analogRead(pin_z);
    delay(20);  // サンプリング間隔
  }

  // 平均値を計算
  x_offset = (float)sum_x / numSamples;
  y_offset = (float)sum_y / numSamples;
  z_offset = (x_offset + y_offset) * 0.5;  // Z軸オフセットはX,Y軸の平均を使用
  gain = 9.8 / ((float)sum_z / numSamples -
                z_offset);  // 重力加速度に基づいてゲインを計算

  // キャリブレーション値を保存
  prefs.begin("acc_calib", false);
  prefs.putFloat("acc_x_offset", x_offset);
  prefs.putFloat("acc_y_offset", y_offset);
  prefs.putFloat("acc_z_offset", z_offset);
  prefs.putFloat("acc_gain", gain);
  prefs.end();

  Serial.println("加速度センサーのキャリブレーション値を保存しました:");
  Serial.print("X軸オフセット: ");
  Serial.println(x_offset);
  Serial.print("Y軸オフセット: ");
  Serial.println(y_offset);
  Serial.print("Z軸オフセット: ");
  Serial.println(z_offset);
  Serial.print("ゲイン: ");
  Serial.println(gain);
}

void Accelerometer::readAll(float& x, float& y, float& z) {
  // すべての軸を読み取り、結果をキャッシュ
  last_x = readX();
  last_y = readY();
  last_z = readZ();
  last_read_time = millis();

  // 結果を参照渡しで返す
  x = last_x;
  y = last_y;
  z = last_z;
}

void Accelerometer::getCalibrationValues(float& x_off, float& y_off,
                                         float& z_off, float& g) {
  x_off = x_offset;
  y_off = y_offset;
  z_off = z_offset;
  g = gain;
}

void Accelerometer::setFilter(bool enabled, float alpha) {
  filter_enabled = enabled;
  filter_alpha = constrain(alpha, 0.0, 1.0);

  if (enabled) {
    // フィルタを有効にする場合、現在の値で初期化
    filtered_x = readX();
    filtered_y = readY();
    filtered_z = readZ();
  }
}

float Accelerometer::getFilteredX() {
  float raw_x = readX();

  if (!filter_enabled) {
    return raw_x;
  }

  // ローパスフィルタを適用
  filtered_x = filtered_x * (1.0 - filter_alpha) + raw_x * filter_alpha;
  return filtered_x;
}

float Accelerometer::getFilteredY() {
  float raw_y = readY();

  if (!filter_enabled) {
    return raw_y;
  }

  // ローパスフィルタを適用
  filtered_y = filtered_y * (1.0 - filter_alpha) + raw_y * filter_alpha;
  return filtered_y;
}

float Accelerometer::getFilteredZ() {
  float raw_z = readZ();

  if (!filter_enabled) {
    return raw_z;
  }

  // ローパスフィルタを適用
  filtered_z = filtered_z * (1.0 - filter_alpha) + raw_z * filter_alpha;
  return filtered_z;
}

void Accelerometer::getFilteredAll(float& x, float& y, float& z) {
  x = getFilteredX();
  y = getFilteredY();
  z = getFilteredZ();
}
