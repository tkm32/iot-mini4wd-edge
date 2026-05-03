#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import time
import signal
import sys
import os
from datetime import datetime

# 自作モジュールのインポート
from iot_client import IoTClient
from lap_timer import LapTimer
from button_handler import ButtonHandler
from seven_segment import SevenSegmentDisplay

class ControlTower:
    """IoTミニ四駆コントロールタワーのメインクラス"""
    
    def __init__(self, config_path='config.json'):
        """
        コントロールタワーの初期化
        
        Args:
            config_path (str): 設定ファイルのパス
        """
        # 設定ファイルの読み込み
        self.config = self._load_config(config_path)
        
        # 各モジュールの初期化
        self.iot_client = IoTClient(self.config)
        self.seven_segment = SevenSegmentDisplay(self.config)
        self.lap_timer = LapTimer(self.config, self.iot_client, self.seven_segment)  # 7セグメント表示器への参照を追加
        self.button_handler = ButtonHandler(self.config, self.iot_client)
        
        # シグナルハンドラの設定
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        print("IoTミニ四駆コントロールタワーを初期化しました")
    
    def _load_config(self, config_path):
        """
        設定ファイルを読み込む
        
        Args:
            config_path (str): 設定ファイルのパス
            
        Returns:
            dict: 設定情報
        """
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            print(f"設定ファイルを読み込みました: {config_path}")
            return config
        except Exception as e:
            print(f"設定ファイルの読み込みに失敗しました: {e}")
            sys.exit(1)
    
    def _signal_handler(self, sig, frame):
        """
        シグナルハンドラ（Ctrl+Cなどで呼ばれる）
        
        Args:
            sig: シグナル番号
            frame: 現在のスタックフレーム
        """
        print(f"\n[DEBUG] シグナル {sig} を受信しました。プログラムを終了します...")
        self.stop()
        sys.exit(0)
    
    def start(self):
        """コントロールタワーを起動"""
        print("IoTミニ四駆コントロールタワーを起動します...")
        
        # AWS IoTに接続（リトライ機能付き）
        max_retries = 5
        retry_interval = 10  # 秒
        
        for attempt in range(max_retries):
            print(f"AWS IoT接続試行 {attempt + 1}/{max_retries}")
            if self.iot_client.connect():
                print("AWS IoTへの接続に成功しました")
                break
            else:
                if attempt < max_retries - 1:
                    print(f"接続に失敗しました。{retry_interval}秒後に再試行します...")
                    time.sleep(retry_interval)
                else:
                    print("AWS IoTへの接続に失敗しました。プログラムを終了します。")
                    sys.exit(1)
        
        # 7セグメント表示器の起動アニメーション（3,2,1,0のカウントダウン）
        self.seven_segment.start_animation()
        
        # 各モジュールを起動
        self.lap_timer.start()
        self.button_handler.start()
        
        print("すべてのモジュールが起動しました。Ctrl+Cで終了します。")
        
        # メインループ
        try:
            while True:
                # ここでは何もせず、各モジュールのコールバックに任せる
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nプログラムを終了します...")
            self.stop()
    
    def stop(self):
        """コントロールタワーを停止"""
        # 各モジュールを停止
        print("[DEBUG] ボタンハンドラーの停止を開始...")
        self.button_handler.stop()
        print("[DEBUG] ラップタイマーの停止を開始...")
        self.lap_timer.stop()
        print("[DEBUG] 7セグメント表示器の停止を開始...")
        self.seven_segment.stop()
        print("[DEBUG] AWS IoTからの切断を開始...")
        self.iot_client.disconnect()
        
        print("IoTミニ四駆コントロールタワーを停止しました")

if __name__ == "__main__":
    # カレントディレクトリを取得
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 設定ファイルのパスを構築
    config_path = os.path.join(current_dir, 'config.json')
    
    # コントロールタワーを初期化して起動
    tower = ControlTower(config_path)
    tower.start()
