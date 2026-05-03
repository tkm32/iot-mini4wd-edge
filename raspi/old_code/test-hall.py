from gpiozero import DigitalInputDevice, DistanceSensor
import time

# 3つのホールセンサーを異なるピンに接続
hall_sensor1 = DigitalInputDevice(16)
hall_sensor2 = DigitalInputDevice(18)
hall_sensor3 = DigitalInputDevice(27)

distance_sensor = DistanceSensor(echo=23, trigger=24)

# 共通のコールバック関数
def sensor_activated(device):
    # deviceパラメータからどのセンサーが反応したかを判別
    if device == hall_sensor1:
        print("センサー1が反応しました (PIN 16)")
    elif device == hall_sensor2:
        print("センサー2が反応しました (PIN 18)")
    elif device == hall_sensor3:
        print("センサー3が反応しました (PIN 27)")

# 各センサーに同じコールバック関数を設定
hall_sensor1.when_activated = sensor_activated
hall_sensor2.when_activated = sensor_activated
hall_sensor3.when_activated = sensor_activated

# プログラムを実行し続ける
try:
    while True:
        if distance_sensor.distance < 0.04:
            print(time.time())
        time.sleep(0.005)
except KeyboardInterrupt:
    print("プログラムを終了します")