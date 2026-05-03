import RPi.GPIO as GPIO
from gpiozero import DigitalInputDevice
import time
import sys
import datetime

# GPIO設定
trig_pin = 24
echo_pin = 23
HALL_SENSOR_PIN = 21
speed_of_sound = 343594                 # 20℃での音速(mm/s)
travel_time_thresh = 40.0 / speed_of_sound * 2     # 40 mm

# 3つのホールセンサーを異なるピンに接続
hall_sensor1 = DigitalInputDevice(16)
hall_sensor2 = DigitalInputDevice(18)
hall_sensor3 = DigitalInputDevice(27)

# 共通のコールバック関数
def sensor_activated(device):
    # deviceパラメータからどのセンサーが反応したかを判別
    if device == hall_sensor1:
        print("センサー1が反応しました (PIN 16)")
    elif device == hall_sensor2:
        print("センサー2が反応しました (PIN 18)")
    elif device == hall_sensor3:
        print("センサー3が反応しました (PIN 27)")



def main():

    # 各センサーに同じコールバック関数を設定
    hall_sensor1.when_activated = sensor_activated
    hall_sensor2.when_activated = sensor_activated
    hall_sensor3.when_activated = sensor_activated


    # ラップタイム計測用の変数
    last_pass_time = None
    lap_count = 0

    GPIO.setmode(GPIO.BCM)                  # GPIOをBCMモードで使用
    GPIO.setwarnings(False)                 # GPIO警告無効化
    GPIO.setup(trig_pin, GPIO.OUT)          # Trigピン出力モード設定
    GPIO.setup(echo_pin, GPIO.IN)           # Echoピン入力モード設定

    print("ラップタイマーを開始します。Ctrl+Cで終了します。")
    print("物体が通過するのを待機中...")

    # デバウンス用の変数
    last_detection_time = 0
    debounce_time = 0.5  # デバウンス時間（同じ物体の複数検出を防ぐ）

    try:
        while True:
            current_time = time.time()
            
            # 物体が検出され、かつデバウンス時間が経過している場合
            if is_passing() and (current_time - last_detection_time) > debounce_time:
                last_detection_time = current_time
                
                if last_pass_time is None:
                    # 最初の通過
                    last_pass_time = current_time
                    lap_count = 1
                    print(f"スタート! ラップ {lap_count} 開始")
                else:
                    # 2回目以降の通過
                    lap_time = current_time - last_pass_time
                    lap_count += 1
                    
                    # ラップタイムを表示
                    print(f"ラップ {lap_count-1} 完了: {format_time(lap_time)}")
                    print(f"ラップ {lap_count} 開始")
                    
                    # 次のラップのために時間を更新
                    last_pass_time = current_time
            
            time.sleep(0.005)  # 短い待機時間

    except KeyboardInterrupt:
        # 最終結果の表示
        print("\nラップタイマー終了")
        print(f"合計ラップ数: {lap_count}")
        GPIO.cleanup()  # GPIOお片付け
        sys.exit()      # プログラム終了


def callback_hall(channel):
    print(channel)


# 物体が通過しているか判定
def is_passing(): 
    # Trigピンを10μsだけHIGHにして超音波の発信開始
    GPIO.output(trig_pin, GPIO.HIGH)
    time.sleep(0.000010)
    GPIO.output(trig_pin, GPIO.LOW)

    while not GPIO.input(echo_pin):
        pass
    t1 = time.time() # 超音波発信時刻（EchoピンがHIGHになった時刻）格納

    while GPIO.input(echo_pin):
        pass
    t2 = time.time() # 超音波受信時刻（EchoピンがLOWになった時刻）格納

    return t2 - t1 < travel_time_thresh

def format_time(seconds):
    """秒数を分:秒.ミリ秒の形式にフォーマットする"""
    minutes = int(seconds // 60)
    seconds_part = seconds % 60
    return f"{minutes:02d}:{seconds_part:06.3f}"

if __name__ == "__main__":
    main()