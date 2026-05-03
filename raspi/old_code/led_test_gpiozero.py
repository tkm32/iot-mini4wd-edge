from gpiozero import OutputDevice
import time

interval_time = 0.5
loop_num = 3

# 各GPIOの番号
SCK_PIN = 19
RCK_PIN = 20
SI_PIN = 21

# gpiozeroのOutputDeviceを使用してピンを設定
SCK = OutputDevice(SCK_PIN)
RCK = OutputDevice(RCK_PIN)
SI = OutputDevice(SI_PIN)

def reset():
    SCK.off()
    RCK.off()
    SI.off()

def shift(pin):
    pin.on()
    pin.off()

def send_bits(data):
    # 元のデータ値をデバッグ用に表示
    print(f"送信する元データ: {bin(data)} (10進数: {data})")
    
    # アノードコモンの場合は論理を反転（0を送ると点灯、1を送ると消灯）
    data = ~data & 0xFF
    
    # 反転後のデータ値をデバッグ用に表示
    print(f"反転後のデータ: {bin(data)} (10進数: {data})")
    
    for i in range(8):
        bit_value = 1 if ((1 << i) & data) != 0 else 0
        print(f"ビット {i}: {bit_value} を送信")
        
        if ((1 << i) & data) == 0:
            SI.off()
        else:
            SI.on()
        
        shift(SCK)
    
    shift(RCK)

def lighting():
    reset()
    
    num = 1
    for i in range(9):
        print(f"\n--- ステップ {i+1} ---")
        print(f"送信値: {num} (2進数: {bin(num)})")
        send_bits(num)
        num = num << 1
        time.sleep(interval_time)
    
    print("\n--- 終了処理 ---")
    print("全LEDをオフにします")
    send_bits(0)

try:
    print("start")
    for num in range(loop_num):
        lighting()
finally:
    print("finish")
    reset()
    # gpiozeroではcleanupは不要（自動的に行われる）
