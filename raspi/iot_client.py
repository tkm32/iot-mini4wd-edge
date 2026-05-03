#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import time
from datetime import datetime
from AWSIoTPythonSDK.MQTTLib import AWSIoTMQTTClient

class IoTClient:
    """AWS IoT Coreとの通信を管理するクラス"""
    
    def __init__(self, config):
        """
        AWS IoT Clientの初期化
        
        Args:
            config (dict): 設定情報を含む辞書
        """
        self.config = config
        self.device_id = config['device']['id']
        self.client = None
        self.connected = False
        
        # スイッチ設定を保存（トピック名取得用）
        self.switches_config = config['switches']
        
        # デバッグ情報を出力
        print(f"[DEBUG] デバイスID: {self.device_id}")
        print(f"[DEBUG] AWS IoTエンドポイント: {config['aws_iot']['endpoint']}")
        print(f"[DEBUG] クライアントID: {config['aws_iot']['client_id']}")
        print(f"[DEBUG] 証明書パス: {config['aws_iot']['cert_path']}")
        
        self._setup_client()
    
    def _setup_client(self):
        """AWS IoT MQTTクライアントのセットアップ"""
        aws_config = self.config['aws_iot']
        
        # クライアントの初期化
        self.client = AWSIoTMQTTClient(aws_config['client_id'])
        self.client.configureEndpoint(aws_config['endpoint'], 8883)
        
        # 証明書の設定
        self.client.configureCredentials(
            aws_config['root_ca_path'],
            aws_config['private_key_path'],
            aws_config['cert_path']
        )
        
        # MQTT接続パラメータの設定
        self.client.configureAutoReconnectBackoffTime(1, 32, 20)
        self.client.configureOfflinePublishQueueing(-1)  # 無制限のキューイング
        self.client.configureDrainingFrequency(2)  # 2Hzでドレイン
        self.client.configureConnectDisconnectTimeout(10)  # 10秒
        self.client.configureMQTTOperationTimeout(5)  # 5秒
        
        print(f"[DEBUG] MQTT設定完了: タイムアウト={5}秒, 接続タイムアウト={10}秒")
    
    def connect(self):
        """AWS IoTに接続"""
        try:
            print(f"[DEBUG] AWS IoTに接続を試みています: {self.config['aws_iot']['endpoint']}")
            self.connected = self.client.connect()
            if self.connected:
                print(f"AWS IoTに接続しました: {self.config['aws_iot']['endpoint']}")
            else:
                print("AWS IoTへの接続に失敗しました")
        except Exception as e:
            print(f"AWS IoT接続エラー: {e}")
            self.connected = False
        
        return self.connected
    
    def disconnect(self):
        """AWS IoTから切断"""
        if self.client and self.connected:
            try:
                print(f"[DEBUG] AWS IoTから切断を試みています")
                self.client.disconnect()
                self.connected = False
                print("AWS IoTから切断しました")
            except Exception as e:
                print(f"[ERROR] AWS IoT切断エラー: {e}")
        else:
            print("[DEBUG] 既に切断されているか、接続されていません")
    
    def _ensure_connection(self):
        """
        接続状態を確認し、必要に応じて再接続を試行
        
        Returns:
            bool: 接続状態
        """
        if not self.connected:
            print("[DEBUG] 接続が切断されています。再接続を試行します...")
            return self.connect()
        return True
    
    def publish_lap_time(self, car_id, lap_time, start_point_speed=None):
        """
        ラップタイム情報をパブリッシュ
        
        Args:
            car_id (int): 車両ID
            lap_time (float): ラップタイム（秒）
            start_point_speed (float, optional): スタート地点での速度（km/h）
        """
        # 接続確認・再接続
        if not self._ensure_connection():
            print("[ERROR] AWS IoTに接続できません。メッセージは送信されません。")
            return False
        
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S.%f")
        
        # 車両IDをフォーマット
        car_id_str = f"mini4wd-{car_id:03d}"
        
        # トピック名を車両IDに基づいて更新
        topic = self.config['topics']['lap_time'].format(device_id=car_id_str)
        
        # メッセージペイロードの作成
        payload = {
            "device_id": self.device_id,
            "car_id": car_id_str,
            "lap_time": lap_time,
            "timestamp": timestamp
        }
        
        # スタート地点速度が指定されている場合は追加
        if start_point_speed is not None:
            payload["start_point_speed"] = start_point_speed
        
        # JSONに変換
        message = json.dumps(payload)
        
        print(f"[DEBUG] 送信トピック: {topic}")
        print(f"[DEBUG] 送信メッセージ: {message}")
        
        try:
            # メッセージのパブリッシュ
            print(f"[DEBUG] メッセージ送信開始...")
            result = self.client.publish(topic, message, 1)
            if result:
                print(f"ラップタイム情報を送信しました: トピック={topic}")
            else:
                print(f"[ERROR] ラップタイム情報の送信に失敗しました: トピック={topic}")
            return result
        except Exception as e:
            print(f"[ERROR] ラップタイム情報の送信エラー: {e}")
            return False
    
    def publish_user_button_event(self, switch_id):
        """
        ユーザーボタンイベントをパブリッシュ
        
        Args:
            switch_id (int): スイッチID
        """
        # 接続確認・再接続
        if not self._ensure_connection():
            print("[ERROR] AWS IoTに接続できません。メッセージは送信されません。")
            return False
        
        # スイッチIDに対応するトピック名を取得
        topic = None
        for switch in self.switches_config:
            if switch['id'] == switch_id:
                topic = switch['mqtt_topic']
                break
        
        if topic is None:
            print(f"[ERROR] スイッチID {switch_id} に対応するトピックが見つかりません")
            return False
        
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S.%f")
        
        # メッセージペイロードの作成
        payload = {
            "device_id": self.device_id,
            "switch_id": switch_id,
            "timestamp": timestamp
        }
        
        # JSONに変換
        message = json.dumps(payload)
        
        print(f"[DEBUG] 送信トピック: {topic}")
        print(f"[DEBUG] 送信メッセージ: {message}")
        
        try:
            # メッセージのパブリッシュ
            print(f"[DEBUG] ボタンイベント送信開始...")
            result = self.client.publish(topic, message, 1)
            if result:
                print(f"ユーザーボタンイベントを送信しました: トピック={topic}")
            else:
                print(f"[ERROR] ユーザーボタンイベントの送信に失敗しました: トピック={topic}")
            return result
        except Exception as e:
            print(f"[ERROR] ユーザーボタンイベントの送信エラー: {e}")
            return False
