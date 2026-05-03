#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from gpiozero import DigitalInputDevice, LED
import time
from datetime import datetime
import threading

class ButtonHandler:
    """来場者用スイッチとLEDを管理するクラス"""
    
    def __init__(self, config, iot_client=None):
        """
        ボタンハンドラーの初期化
        
        Args:
            config (dict): 設定情報を含む辞書
            iot_client (IoTClient, optional): AWS IoT通信用クライアント
        """
        self.config = config
        self.iot_client = iot_client
        self.switches_config = config['switches']
        self.button_cooldown = config['settings']['button_cooldown']
        self.led_blink_interval = config['settings']['led_blink_interval']
        
        # スイッチとLEDの初期化
        self.switches = {}
        self.leds = {}
        self.led_states = {}
        self.last_button_press = {}
        self.button_enabled = {}
        self.led_threads = {}
        
        # 各スイッチとLEDを初期化
        for switch in self.switches_config:
            switch_id = switch['id']
            switch_key = f"switch_{switch_id}"
            
            # スイッチの初期化
            self.switches[switch_key] = DigitalInputDevice(switch['user_switch_pin'])
            
            # LEDの初期化
            self.leds[switch_key] = LED(switch['switch_led_pin'])
            
            # 状態の初期化
            self.led_states[switch_key] = True
            self.last_button_press[switch_key] = 0
            self.button_enabled[switch_key] = True
            
            # スイッチのコールバック設定
            self.switches[switch_key].when_activated = lambda switch_id=switch_id: self._button_pressed(switch_id)
            
            # LEDを点灯
            self.leds[switch_key].on()
        
        # LEDの点滅を制御するスレッド
        self.running = True
        self.blink_thread = threading.Thread(target=self._blink_leds)
        self.blink_thread.daemon = True
        self.blink_thread.start()
        
        print("ボタンハンドラーを初期化しました")
    
    def _button_pressed(self, switch_id):
        """
        ボタンが押された時のコールバック
        
        Args:
            switch_id (int): スイッチID
        """
        switch_key = f"switch_{switch_id}"
        current_time = time.time()
        
        print(f"[DEBUG] スイッチ {switch_id} が押されました - button_enabled: {self.button_enabled[switch_key]}, cooldown_check: {current_time - self.last_button_press.get(switch_key, 0) > self.button_cooldown}")
        
        # ボタンが有効かつクールダウン期間外の場合のみ処理
        if self.button_enabled[switch_key] and current_time - self.last_button_press.get(switch_key, 0) > self.button_cooldown:
            timestamp = datetime.utcnow().strftime("%H:%M:%S.%f")[:-3]
            print(f"スイッチ {switch_id} が押されました - {timestamp}")
            
            # 最終ボタン押下時刻を更新
            self.last_button_press[switch_key] = current_time
            
            # ボタンを一時的に無効化
            self.button_enabled[switch_key] = False
            print(f"[DEBUG] スイッチ {switch_id} を無効化しました - button_enabled: {self.button_enabled[switch_key]}")
            
            # LEDを消灯
            self.led_states[switch_key] = False
            self.leds[switch_key].off()
            
            # IoTクライアントが設定されている場合はボタンイベントを送信
            if self.iot_client:
                self.iot_client.publish_user_button_event(switch_id)
            
            # クールダウン後にボタンを再度有効化するスレッドを開始
            cooldown_thread = threading.Thread(target=self._enable_button_after_cooldown, args=(switch_id,))
            cooldown_thread.daemon = True
            cooldown_thread.start()
        else:
            print(f"[DEBUG] スイッチ {switch_id} の押下は無視されました（クールダウン中またはボタン無効）")
    
    def _enable_button_after_cooldown(self, switch_id):
        """
        クールダウン後にボタンを再度有効化
        
        Args:
            switch_id (int): スイッチID
        """
        switch_key = f"switch_{switch_id}"
        time.sleep(self.button_cooldown)
        self.button_enabled[switch_key] = True
        self.led_states[switch_key] = True
        print(f"スイッチ {switch_id} が再度有効になりました")
    
    def _blink_leds(self):
        """LEDを点滅させるスレッド"""
        debug_counter = 0
        while self.running:
            for switch in self.switches_config:
                switch_id = switch['id']
                switch_key = f"switch_{switch_id}"
                
                # デバッグ出力（10回に1回）
                if debug_counter % 10 == 0:
                    print(f"[DEBUG] LED点滅チェック - スイッチ {switch_id}: button_enabled={self.button_enabled[switch_key]}")
                
                # ボタンが有効な場合のみLEDを点滅
                if self.button_enabled[switch_key]:
                    self.leds[switch_key].toggle()
            
            debug_counter += 1
            time.sleep(self.led_blink_interval)
    
    def start(self):
        """ボタンハンドラーを開始"""
        print("ボタンハンドラーを開始しました")
    
    def stop(self):
        """ボタンハンドラーを停止"""
        self.running = False
        
        # すべてのLEDを消灯
        for led in self.leds.values():
            led.off()
        
        print("ボタンハンドラーを停止しました")
