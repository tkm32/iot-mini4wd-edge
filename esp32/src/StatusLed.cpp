#include "StatusLed.h"

StatusLed::StatusLed(uint8_t ledPin) : pin(ledPin), status(0) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);  // 初期状態はOFF
}

void StatusLed::setStatus(uint8_t newStatus) {
    status = newStatus ? 1 : 0;  // 0または1に正規化
    digitalWrite(pin, status);
}

uint8_t StatusLed::getStatus() const {
    return status;
}

void StatusLed::blink(unsigned long interval_ms, uint8_t count) {
    // 現在のLEDの状態を保存
    uint8_t originalStatus = status;
    
    for (uint8_t i = 0; i < count; i++) {
        // 点灯
        setStatus(1);
        delay(interval_ms / 2);
        
        // 消灯
        setStatus(0);
        delay(interval_ms / 2);
    }
    
    // 元の状態に戻す
    setStatus(originalStatus);
}
