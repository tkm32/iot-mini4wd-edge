#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from gpiozero import DigitalInputDevice
import time
import threading
from datetime import datetime

class LapTimer:
    """ラップタイム計測を管理するクラス"""
    
    def __init__(self, config, iot_client=None, seven_segment=None):
        """
        ラップタイマーの初期化
        
        Args:
            config (dict): 設定情報を含む辞書
            iot_client (IoTClient, optional): AWS IoT通信用クライアント
            seven_segment (SevenSegmentDisplay, optional): 7セグメント表示器
        """
        self.config = config
        self.iot_client = iot_client
        self.seven_segment = seven_segment  # 7セグメント表示器への参照を追加
        self.cars = config['cars']
        self.debounce_time = config['settings']['debounce_time']
        
        # センサーの初期化
        self.hall_sensors = {}
        self.last_activation_times = {}
        self.last_sensor_activation = {}
        
        # 各車両のセンサーを初期化
        for car in self.cars:
            car_id = car['id']
            sensor_key = f"car_{car_id}"
            
            # ホールセンサーの初期化
            self.hall_sensors[sensor_key] = DigitalInputDevice(car['hall_sensor_pin'])
            
            # 最終アクティベーション時刻の初期化
            self.last_activation_times[sensor_key] = None
            self.last_sensor_activation[sensor_key] = 0
            
            # センサーのコールバック設定
            self.hall_sensors[sensor_key].when_activated = lambda car_id=car_id: self._sensor_activated(car_id)
        
        # 最後のラップ完了時刻（車両ごと）
        self.last_lap_times = {f"car_{car['id']}": None for car in self.cars}
        
        # 表示リセットタイマー用のスレッド
        self.display_timer = None
        self.running = True
        
        print("ラップタイマーを初期化しました")
    
    def _sensor_activated(self, car_id):
        """
        センサーがアクティブになった時のコールバック
        
        Args:
            car_id (int): 車両ID
        """
        sensor_key = f"car_{car_id}"
        current_time = time.time()
        
        # 不感時間チェック
        if current_time - self.last_sensor_activation.get(sensor_key, 0) > self.debounce_time:
            timestamp = datetime.utcnow().strftime("%H:%M:%S.%f")[:-3]
            print(f"車両 {car_id} のセンサーが反応しました - {timestamp}")
            
            # 最終アクティベーション時刻を更新
            self.last_activation_times[sensor_key] = current_time
            self.last_sensor_activation[sensor_key] = current_time
            
            # 7セグメント表示器に車両IDを表示（1秒間）
            if self.seven_segment:
                # 既存のタイマーがあればキャンセル
                if self.display_timer and self.display_timer.is_alive():
                    self.display_timer.cancel()
                
                # 車両IDを表示（アニメーションは一時停止される）
                self.seven_segment.display_car_number(car_id)
                print(f"7セグメント表示器に車両ID {car_id} を表示します（1秒間）")
                
                # 1秒後にアニメーションを再開するタイマーを設定
                self.display_timer = threading.Timer(1.0, self._resume_animation)
                self.display_timer.daemon = True
                self.display_timer.start()
            
            # ラップタイムの計算と送信
            self._calculate_lap_time(car_id)
    
    def _resume_animation(self):
        """1秒後に7セグメント表示のアニメーションを再開"""
        if self.seven_segment and self.running:
            self.seven_segment.resume_animation()
            print("7セグメント表示器のアニメーションを再開しました")
    
    def _calculate_lap_time(self, car_id):
        """
        ラップタイムを計算し、必要に応じてIoTに送信
        
        Args:
            car_id (int): 車両ID
        """
        sensor_key = f"car_{car_id}"
        current_time = time.time()
        
        # 前回のラップタイムがある場合は計算
        if self.last_lap_times[sensor_key] is not None:
            lap_time = current_time - self.last_lap_times[sensor_key]
            print(f"車両 {car_id} のラップタイム: {lap_time:.3f} 秒")
            
            # IoTクライアントが設定されている場合はラップタイムを送信
            if self.iot_client:
                # 実際のレースでは、スタート地点速度を計測する機能を追加する可能性がある
                # 現在はダミーの値として None を設定
                self.iot_client.publish_lap_time(car_id, lap_time)
        
        # 最終ラップタイムを更新
        self.last_lap_times[sensor_key] = current_time
    
    def start(self):
        """ラップタイマーを開始"""
        self.running = True
        print("ラップタイマーを開始しました。Ctrl+Cで終了します。")
    
    def stop(self):
        """ラップタイマーを停止"""
        self.running = False
        # タイマーが実行中なら停止
        if self.display_timer and self.display_timer.is_alive():
            self.display_timer.cancel()
        print("ラップタイマーを停止しました。")
