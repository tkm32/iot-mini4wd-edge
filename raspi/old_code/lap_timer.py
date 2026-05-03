from gpiozero import DigitalInputDevice
import time
from datetime import datetime

# 4つのホールセンサーを異なるピンに接続
# hall_sensor1 = DigitalInputDevice(16)
# hall_sensor2 = DigitalInputDevice(23)
# hall_sensor3 = DigitalInputDevice(24)
# hall_sensor4 = DigitalInputDevice(25)  # 4つ目のセンサー用に新しいピンを追加

hall_sensor1 = DigitalInputDevice(16)
hall_sensor2 = DigitalInputDevice(25)
hall_sensor3 = DigitalInputDevice(24)
hall_sensor4 = DigitalInputDevice(23)  # 4つ目のセンサー用に新しいピンを追加

# センサーの最終アクティベーション時刻を記録する辞書
last_activation_times = {
    'sensor1': None,
    'sensor2': None,
    'sensor3': None,
    'sensor4': None
}

# 最後のラップ完了時刻
last_lap_time = None

# 不感時間（秒）
debounce_time = 0.5

# 各センサーの最終アクティベーション時刻
last_sensor_activation = {
    'sensor1': 0,
    'sensor2': 0,
    'sensor3': 0,
    'sensor4': 0
}

# センサー1のコールバック関数
def sensor1_activated():
    current_time = time.time()
    # 不感時間チェック
    if current_time - last_sensor_activation['sensor1'] > debounce_time:
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"センサー1が反応しました (PIN 16) - {timestamp}")
        last_activation_times['sensor1'] = current_time
        last_sensor_activation['sensor1'] = current_time
        check_lap_completion()

# センサー2のコールバック関数
def sensor2_activated():
    current_time = time.time()
    # 不感時間チェック
    if current_time - last_sensor_activation['sensor2'] > debounce_time:
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"センサー2が反応しました (PIN 18) - {timestamp}")
        last_activation_times['sensor2'] = current_time
        last_sensor_activation['sensor2'] = current_time
        check_lap_completion()

# センサー3のコールバック関数
def sensor3_activated():
    current_time = time.time()
    # 不感時間チェック
    if current_time - last_sensor_activation['sensor3'] > debounce_time:
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"センサー3が反応しました (PIN 27) - {timestamp}")
        last_activation_times['sensor3'] = current_time
        last_sensor_activation['sensor3'] = current_time
        check_lap_completion()

# センサー4のコールバック関数
def sensor4_activated():
    current_time = time.time()
    # 不感時間チェック
    if current_time - last_sensor_activation['sensor4'] > debounce_time:
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"センサー4が反応しました (PIN 22) - {timestamp}")
        last_activation_times['sensor4'] = current_time
        last_sensor_activation['sensor4'] = current_time
        check_lap_completion()

# ラップ完了をチェックする関数
def check_lap_completion():
    global last_lap_time
    
    # すべてのセンサーが少なくとも1回は反応しているか確認
    if all(last_activation_times.values()):
        current_time = time.time()
        
        if last_lap_time is not None:
            lap_time = current_time - last_lap_time
            print(f"ラップタイム: {lap_time:.3f} 秒")
        
        last_lap_time = current_time

# 各センサーにコールバック関数を設定
hall_sensor1.when_activated = sensor1_activated
hall_sensor2.when_activated = sensor2_activated
hall_sensor3.when_activated = sensor3_activated
hall_sensor4.when_activated = sensor4_activated

print("ラップタイマーを開始しました。Ctrl+Cで終了します。")

# プログラムを実行し続ける
try:
    while True:
        time.sleep(0.01)
except KeyboardInterrupt:
    print("プログラムを終了します")
