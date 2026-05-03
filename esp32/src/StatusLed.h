#ifndef STATUS_LED_H
#define STATUS_LED_H

#include <Arduino.h>

class StatusLed {
private:
    uint8_t pin;       // LEDが接続されているピン
    uint8_t status;    // LEDの現在の状態 (0=OFF, 1=ON)
    
public:
    /**
     * コンストラクタ
     * @param ledPin LEDが接続されているピン番号
     */
    StatusLed(uint8_t ledPin);
    
    /**
     * LEDの状態を設定する
     * @param newStatus 新しい状態 (0=OFF, 1=ON)
     */
    void setStatus(uint8_t newStatus);
    
    /**
     * 現在のLEDの状態を取得する
     * @return 現在の状態 (0=OFF, 1=ON)
     */
    uint8_t getStatus() const;
    
    /**
     * LEDを指定した間隔と回数で点滅させる
     * @param interval_ms 点滅の間隔（ミリ秒）
     * @param count 点滅回数（1回は点灯→消灯）
     */
    void blink(unsigned long interval_ms, uint8_t count);
};

#endif // STATUS_LED_H
