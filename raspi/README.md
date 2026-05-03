# IoT Mini 4WD Control Tower

このリポジトリには、IoTミニ四駆プロジェクトのラズベリーパイ側コードが含まれています。

## 概要

このシステムは、ミニ四駆サーキットのコントロールタワーとして機能し、以下の機能を提供します：

1. **ラップタイム計測**: ゴールラインに設置されたホールセンサーを使用して、車両がゴールを通過した時間を計測
2. **AWS IoT連携**: デバイスIDに紐づいたラップタイムをAWS IoTに送信
3. **ユーザインタラクション**: ユーザが押せるスイッチを設置し、押されたイベントをAWS IoTに送信

## ハードウェア

- Raspberry Pi 3 Model B
- 外部センサー回路（ゴールライン検出用）
- プッシュボタンスイッチ（ユーザインタラクション用）
- 7セグLED表示器（車両番号表示＋ステータス表示用）
- 接続ケーブル類

## ハードウェア接続

### GPIOアサイン

#### ホールセンサとユーザスイッチ

|機能	|Car No. 1	|Car No. 2	|Car No. 3	|Car No. 4	|
|---	|---	|---	|---	|---	|
|ホールセンサ	|GPIO 16	|GPIO 25	|GPIO 24	|GPIO 23	|
|ユーザスイッチ	|GPIO 27	|GPIO 22	|GPIO 12	|GPIO 6	|
|スイッチLED	|GPIO 13	|GPIO 26	|GPIO 18	|GPIO 17	|

#### 7セグ表示用シフトレジスタ

|機能	|ピン番号	|
|---	|---	|
|シリアルデータ (data_pin)	|GPIO 21	|
|ラッチクロック (latch_pin)	|GPIO 20	|
|シフトレジスタクロック (clock_pin)	|GPIO 19	|

### 前提条件

- Raspberry Pi OSがインストールされていること
- AWS IoTでの証明書とポリシーの設定が完了していること

### 環境構築

1. pyenvのインストール

```bash
sudo apt update
sudo apt install -y build-essential libssl-dev zlib1g-dev libbz2-dev \
libreadline-dev libsqlite3-dev wget curl llvm libncurses5-dev libncursesw5-dev \
xz-utils tk-dev libffi-dev liblzma-dev git
curl https://pyenv.run | bash
echo 'export PATH="$HOME/.pyenv/bin:$PATH"' >> ~/.bashrc
echo 'eval "$(pyenv init --path)"' >> ~/.bashrc
echo 'eval "$(pyenv virtualenv-init -)"' >> ~/.bashrc
```

2. RPi.GPIOとgpiozeroのインストール
注意: 低レイヤのRPi.GPIOはvenv内でインストールしてもうまくいかないため、下記手順が必要

```bash
sudo apt-get install python3-rpi.gpio
mkdir $HOME/raspi
cd $HOME/raspi
pyenv local system # system Python (3.11.2) を使用
python -m venv .env --system-site-packages
source .env/bin/activate
pip install gpiozero
pip install AWSIoTPythonSDK
```

3. AWS IoT証明書の配置:

AWS IoTコンソールから取得した証明書ファイルを`certs/`ディレクトリに配置してください。

## 使用方法

### 基本的な起動

```bash
python main.py
```

### TODO: サービスとして自動起動

1. まず、作成したサービスファイルをラズパイに転送します：

bash
scp mini4wd.service user@raspi-host:/home/user/


2. 次に、SSH接続してサービスをセットアップします：

bash
ssh user@raspi-host


3. ラズパイにログインしたら、以下のコマンドを実行します：

bash
sudo mv /home/user/mini4wd.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable mini4wd.service
sudo systemctl start mini4wd.service


4. サービスの状態を確認するには：

bash
sudo systemctl status mini4wd.service

### 設定ファイル

`config.json`ファイルで以下の設定が可能です:

#### AWS IoT設定
```json
"aws_iot": {
  "endpoint": "your-iot-endpoint.iot.ap-northeast-1.amazonaws.com",
  "cert_path": "certs/certificate.pem.crt",
  "private_key_path": "certs/private.pem.key",
  "root_ca_path": "certs/AmazonRootCA1.pem",
  "client_id": "mini4wd_control_tower"
}
```

- `endpoint`: AWS IoTのエンドポイント（AWS IoTコンソールから取得）
- `cert_path`: デバイス証明書のパス
- `private_key_path`: プライベートキーのパス
- `root_ca_path`: Amazon Root CA証明書のパス
- `client_id`: MQTTクライアントID

#### デバイス設定
```json
"device": {
  "id": "control-tower"
}
```

- `id`: コントロールタワーのデバイス識別子（AWS IoTのThing名と一致）

#### トピック設定
```json
"topics": {
  "lap_time": "data/{device_id}/lap_time",
  "user_btn": "cmd/{device_id}/user_btn"
}
```

- `lap_time`: ラップタイム情報を送信するトピック
- `user_btn`: ユーザーボタンイベントを送信するトピック
- `{device_id}` はミニ四駆のデバイスID（例: mini4wd-001）に置換されます

#### 車両設定
```json
"cars": [
  {
    "id": 1,
    "hall_sensor_pin": 16,
    "user_switch_pin": 27,
    "switch_led_pin": 13
  },
  // 他の車両設定...
]
```

- `id`: 車両ID
- `hall_sensor_pin`: ホールセンサーのGPIOピン番号
- `user_switch_pin`: ユーザースイッチのGPIOピン番号
- `switch_led_pin`: スイッチLEDのGPIOピン番号

#### 7セグメント表示設定
```json
"seven_segment": {
  "data_pin": 21,
  "latch_pin": 20,
  "clock_pin": 19
}
```

- `data_pin`: シリアルデータピン
- `latch_pin`: ラッチクロックピン
- `clock_pin`: シフトレジスタクロックピン

#### その他の設定
```json
"settings": {
  "debounce_time": 0.5,
  "button_cooldown": 30,
  "led_blink_interval": 0.1
}
```

- `debounce_time`: センサーのデバウンス時間（秒）
- `button_cooldown`: ボタン押下後のクールダウン時間（秒）
- `led_blink_interval`: LED点滅間隔（秒）

## ファイル構成

- `main.py`: メインプログラム
- `config.json`: 設定ファイル
- `lap_timer.py`: ラップタイム計測モジュール
- `iot_client.py`: AWS IoT接続クライアント
- `button_handler.py`: ユーザスイッチ処理モジュール

## AWS IoTとの連携

このシステムは以下のトピックにメッセージを発行します:

1. `data/mini4wd-{car_id}/lap_time`: 車両がゴールを通過した際のラップタイム情報
   ```json
   {
     "device_id": "control-tower",
     "car_id": "mini4wd-001",
     "lap_time": 12.345,
     "timestamp": "2023-09-05 19:00:00.000498"
   }
   ```

2. `cmd/mini4wd-{car_id}/user_btn`: ユーザがスイッチを押した際のイベント（レースの振り返り処理をキックするため）
   ```json
   {
     "device_id": "control-tower",
     "timestamp": "2023-09-05 19:00:00.000498"
   }
   ```
