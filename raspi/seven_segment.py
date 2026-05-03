#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from gpiozero import OutputDevice
import time
import threading

class SevenSegmentDisplay:
    """7セグメントLED表示器を制御するクラス"""
    
    # 数字の表示パターン（アノードコモン方式）
    # 各ビットは以下のセグメントに対応: a b c d e f g dp
    DIGIT_PATTERNS = {
        0: 0b11111100,  # 0
        1: 0b01100000,  # 1
        2: 0b11011010,  # 2
        3: 0b11110010,  # 3
        4: 0b01100110,  # 4
        5: 0b10110110,  # 5
        6: 0b10111110,  # 6
        7: 0b11100000,  # 7
        8: 0b11111110,  # 8
        9: 0b11110110,  # 9
        10: 0b11101110, # A
        11: 0b00111110, # b
        12: 0b10011100, # C
        13: 0b01111010, # d
        14: 0b10011110, # E
        15: 0b10001110, # F
        '-': 0b00000010, # -
        ' ': 0b00000000, # 空白
        'E': 0b10011110, # E (エラー)
        'r': 0b00001010, # r
        'o': 0b00111010, # o
    }
    
    # 回転アニメーション用のパターン（0の外周を時計回りに点灯）
    ROTATION_PATTERNS = [
        0b10000000,  # a
        0b01000000,  # b
        0b00100000,  # c
        0b00010000,  # d
        0b00001000,  # e
        0b00000100,  # f
    ]
    
    def __init__(self, config):
        """
        7セグメント表示器の初期化
        
        Args:
            config (dict): 設定情報を含む辞書
        """
        self.config = config
        self.seven_seg_config = config['seven_segment']
        
        # GPIOピンの設定
        self.data_pin = OutputDevice(self.seven_seg_config['data_pin'])   # シリアルデータ
        self.latch_pin = OutputDevice(self.seven_seg_config['latch_pin']) # ラッチクロック
        self.clock_pin = OutputDevice(self.seven_seg_config['clock_pin']) # シフトレジスタクロック
        
        # 表示状態の初期化
        self.current_display = 0
        self.running = True
        self.animation_paused = False
        self.animation_thread = None
        self.rotation_speed = 0.1  # 回転速度（秒）
        
        # 初期化時にすべてのセグメントをオフ
        self.reset()
        self.clear()
        
        print("7セグメント表示器を初期化しました")
    
    def reset(self):
        """ピンをリセット"""
        self.clock_pin.off()
        self.latch_pin.off()
        self.data_pin.off()
    
    def _shift(self, pin):
        """
        指定されたピンをトグル（クロックパルス生成）
        
        Args:
            pin: トグルするピン
        """
        pin.on()
        pin.off()
    
    def send_bits(self, data):
        """
        シフトレジスタにデータを送信
        
        Args:
            data (int): 送信するデータ（8ビット）
        """
        # アノードコモンの場合は論理を反転（0を送ると点灯、1を送ると消灯）
        data = ~data & 0xFF
        
        # 8ビット分のデータを送信
        for i in range(8):
            if ((1 << i) & data) == 0:
                self.data_pin.off()
            else:
                self.data_pin.on()
            
            self._shift(self.clock_pin)
        
        # ラッチクロックをトグルしてデータを確定
        self._shift(self.latch_pin)
        
        # 現在の表示状態を更新
        self.current_display = data
    
    def display_digit(self, digit):
        """
        数字を表示
        
        Args:
            digit: 表示する数字（0-9, 10-15=A-F）または特殊文字
        """
        if digit in self.DIGIT_PATTERNS:
            pattern = self.DIGIT_PATTERNS[digit]
            self.send_bits(pattern)
        else:
            # 未定義の文字の場合は空白を表示
            self.send_bits(self.DIGIT_PATTERNS[' '])
    
    def clear(self):
        """表示をクリア（すべてのセグメントをオフ）"""
        self.send_bits(0)
    
    def display_error(self):
        """エラー表示（'E'を表示）"""
        self.display_digit('E')
    
    def display_car_number(self, car_id):
        """
        車両番号を表示（アニメーションを一時停止）
        
        Args:
            car_id (int): 車両ID
        """
        # アニメーションを一時停止
        self.pause_animation()
        
        if 1 <= car_id <= 15:
            self.display_digit(car_id)
        else:
            self.display_error()
    
    def resume_animation(self):
        """アニメーションを再開"""
        self.animation_paused = False
        print("7セグメント表示器のアニメーションを再開しました")
    
    def pause_animation(self):
        """アニメーションを一時停止"""
        self.animation_paused = True
    
    def blink_digit(self, digit, times=3, interval=0.3):
        """
        数字を点滅表示
        
        Args:
            digit: 点滅表示する数字
            times (int): 点滅回数
            interval (float): 点滅間隔（秒）
        """
        # アニメーションを一時停止
        self.pause_animation()
        
        for _ in range(times):
            self.display_digit(digit)
            time.sleep(interval)
            self.clear()
            time.sleep(interval)
        
        # 最後は点灯状態にする
        self.display_digit(digit)
        
        # アニメーションを再開
        self.resume_animation()
    
    def start_animation(self):
        """起動アニメーション（カウントダウン）を開始"""
        self.animation_thread = threading.Thread(target=self._run_startup_animation)
        self.animation_thread.daemon = True
        self.animation_thread.start()
    
    def _run_startup_animation(self):
        """起動アニメーション（3,2,1,0のカウントダウン）"""
        # 3,2,1,0のカウントダウン
        for i in range(3, -1, -1):
            if not self.running:
                return
            self.display_digit(i)
            time.sleep(0.5)
        
        # カウントダウン後、回転アニメーションを開始
        self._run_rotation_animation()
    
    def _run_rotation_animation(self):
        """0の外周を回転するアニメーション"""
        rotation_index = 0
        
        while self.running:
            # アニメーションが一時停止されていない場合のみ表示を更新
            if not self.animation_paused:
                # 0の外周パターンと回転パターンを組み合わせる
                pattern = self.ROTATION_PATTERNS[rotation_index]
                self.send_bits(pattern)
                
                # 次のパターンへ
                rotation_index = (rotation_index + 1) % len(self.ROTATION_PATTERNS)
            
            time.sleep(self.rotation_speed)
    
    def stop(self):
        """表示を停止"""
        self.running = False
        self.clear()
        
        # アニメーションスレッドが実行中なら終了を待つ
        if self.animation_thread and self.animation_thread.is_alive():
            self.animation_thread.join(1.0)  # 最大1秒待機
        
        print("7セグメント表示器を停止しました")
