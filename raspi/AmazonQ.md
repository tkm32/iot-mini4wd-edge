## 利用できるツール

是非積極的に利用してください。

### ラズパイへのソースコード転送

使い方
scp -r ./* raspi-ct:/home/user/raspi/

### ラズパイに転送したソースコードを実行して、出力結果を得る

使い方
ssh raspi-ct "cd raspi && source .env/bin/activate && python main.py"

### URLスクレイピングツール

RequestsでURLをスクレイピングします。

使い方
python q_tools/request.py "https://www.google.com"

