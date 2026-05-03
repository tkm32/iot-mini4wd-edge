# IoT Mini 4WD Edge Devices

このリポジトリは、IoTミニ四駆プロジェクトのエッジデバイス部分を管理するmonorepoです。

## プロジェクト構成

```
iot-mini4wd-edge/
├── esp32/          # ESP32マイコン用のコード
├── raspi/          # Raspberry Pi用のコード
└── README.md       # このファイル
```

## 各デバイスの役割

### ESP32 (`esp32/`)
- ミニ四駆本体に搭載されるマイコン
- センサーデータの収集
- モーター制御
- AWS IoT Coreとの通信

### Raspberry Pi (`raspi/`)
- エッジコンピューティング処理
- データ処理・解析
- ESP32との連携

## 開発環境

### ESP32
- PlatformIO を使用
- 詳細は `esp32/README.md` を参照

### Raspberry Pi
- 詳細は `raspi/README.md` を参照

## 貢献

各デバイスのコードを変更する際は、対応するディレクトリ内で作業してください。

## ライセンス

[ライセンス情報を記載]
