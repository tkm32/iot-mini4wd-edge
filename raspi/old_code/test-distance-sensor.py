import RPi.GPIO as GPIO
import time
import sys

trig_pin = 24
echo_pin = 23                           # GPIO 14
speed_of_sound = 343594             # 20℃での音速(mm/s)
travel_time_thresh = 40.0 / speed_of_sound * 2     # 40 mm

GPIO.setmode(GPIO.BCM)                  # GPIOをBCMモードで使用
GPIO.setwarnings(False)                 # BPIO警告無効化
GPIO.setup(trig_pin, GPIO.OUT)          # Trigピン出力モード設定
GPIO.setup(echo_pin, GPIO.IN)           # Echoピン入力モード設定

def get_travel_time(): 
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

    return t2 - t1  # 距離に比例した時間差


while True:
    try:
        t = get_travel_time()
        # print(t)
        if t < travel_time_thresh: # 何かが通過した
            print(time.time())
        time.sleep(0.005)

    except KeyboardInterrupt:                       # Ctrl + C押されたたら
        GPIO.cleanup()                              # GPIOお片付け
        sys.exit()                                  # プログラム終了
