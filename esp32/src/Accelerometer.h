#ifndef ACCELEROMETER_H
#define ACCELEROMETER_H

#include <Arduino.h>
#include <Preferences.h>

class Accelerometer {
 private:
  uint8_t pin_x, pin_y, pin_z;
  float x_offset, y_offset, z_offset;
  float gain;
  Preferences& prefs;

  // 最後の読み取り値をキャッシュ
  float last_x, last_y, last_z;
  unsigned long last_read_time;

  // フィルタリング用変数
  bool filter_enabled;
  float filter_alpha;  // 0.0-1.0の値（小さいほど強いフィルタリング）
  float filtered_x, filtered_y, filtered_z;

  // デフォルト値
  static constexpr float DEFAULT_OFFSET = 2048.0;
  static constexpr float DEFAULT_GAIN = 9.8 / 1024;
  static constexpr float DEFAULT_FILTER_ALPHA = 0.2;

 public:
  /**
   * コンストラクタ
   * @param x_pin X軸加速度センサーのピン番号
   * @param y_pin Y軸加速度センサーのピン番号
   * @param z_pin Z軸加速度センサーのピン番号
   * @param preferences Preferencesオブジェクトの参照
   */
  Accelerometer(uint8_t x_pin, uint8_t y_pin, uint8_t z_pin,
                Preferences& preferences);

  /**
   * キャリブレーション値を読み込む
   * @return キャリブレーション値が正常に読み込まれたかどうか
   */
  bool loadCalibration();

  /**
   * 加速度センサーをキャリブレーションする
   */
  void calibrate();

  /**
   * X軸の加速度を読み取る（高速アクセス用）
   * @return X軸の加速度値 (m/s^2)
   */
  inline float readX() {
    return -(analogRead(pin_x) - x_offset) * gain;  // X軸は反転
  }

  /**
   * Y軸の加速度を読み取る（高速アクセス用）
   * @return Y軸の加速度値 (m/s^2)
   */
  inline float readY() { return (analogRead(pin_y) - y_offset) * gain; }

  /**
   * Z軸の加速度を読み取る（高速アクセス用）
   * @return Z軸の加速度値 (m/s^2)
   */
  inline float readZ() { return (analogRead(pin_z) - z_offset) * gain; }

  /**
   * すべての軸の加速度を一度に読み取る
   * @param x X軸の加速度値を格納する変数への参照
   * @param y Y軸の加速度値を格納する変数への参照
   * @param z Z軸の加速度値を格納する変数への参照
   */
  void readAll(float& x, float& y, float& z);

  /**
   * キャリブレーション値を取得する
   */
  void getCalibrationValues(float& x_off, float& y_off, float& z_off, float& g);

  /**
   * ローパスフィルタの設定
   * @param enabled フィルタを有効にするかどうか
   * @param alpha フィルタ係数（0.0-1.0、小さいほど強いフィルタリング）
   */
  void setFilter(bool enabled, float alpha = DEFAULT_FILTER_ALPHA);

  /**
   * フィルタリングされたX軸の加速度を取得
   * @return フィルタリングされたX軸の加速度値 (m/s^2)
   */
  float getFilteredX();

  /**
   * フィルタリングされたY軸の加速度を取得
   * @return フィルタリングされたY軸の加速度値 (m/s^2)
   */
  float getFilteredY();

  /**
   * フィルタリングされたZ軸の加速度を取得
   * @return フィルタリングされたZ軸の加速度値 (m/s^2)
   */
  float getFilteredZ();

  /**
   * すべての軸のフィルタリングされた加速度を一度に取得
   * @param x フィルタリングされたX軸の加速度値を格納する変数への参照
   * @param y フィルタリングされたY軸の加速度値を格納する変数への参照
   * @param z フィルタリングされたZ軸の加速度値を格納する変数への参照
   */
  void getFilteredAll(float& x, float& y, float& z);
};

#endif  // ACCELEROMETER_H
