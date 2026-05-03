from gpiozero import DigitalInputDevice, LED
import time
from datetime import datetime

PIN_LED_1 = 13
PIN_LED_2 = 26
PIN_LED_3 = 18
PIN_LED_4 = 17


led1 = LED(PIN_LED_1)
led2 = LED(PIN_LED_2)
led3 = LED(PIN_LED_3)
led4 = LED(PIN_LED_4)

switch1 = DigitalInputDevice(27)
switch2 = DigitalInputDevice(22)
switch3 = DigitalInputDevice(12)
switch4 = DigitalInputDevice(6)  # 4つ目のセンサー用に新しいピンを追加


led1.on()
led2.on()
led3.on()
led4.on()

def sensor_activated():
    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    print(f"センサーが反応しました{timestamp}")

# 各センサーにコールバック関数を設定
switch1.when_activated = sensor_activated
switch2.when_activated = sensor_activated
switch3.when_activated = sensor_activated
switch4.when_activated = sensor_activated

print("ラップタイマーを開始しました。Ctrl+Cで終了します。")

# プログラムを実行し続ける
try:
    while True:
        time.sleep(0.1)
        led1.toggle()
        led2.toggle()
        led3.toggle()
        led4.toggle()
except KeyboardInterrupt:
    print("プログラムを終了します")
