CON_NAME="YOUR_CONNECTION_NAME"
SSID="YOUR_SSID"
PASSWORD="YOUR_PASSWORD"
PRIORITY=300 # 大きい方が優先度高

# 設定の追加
sudo nmcli connection add type wifi \
    con-name "$CON_NAME" \
    ifname wlan0 \
    ssid "$SSID" \
    wifi-sec.key-mgmt wpa-psk \
    wifi-sec.psk $(wpa_passphrase "$SSID" "$PASSWORD" | grep "psk=" | grep -v "#" | awk -F= '{print $2}') \
    connection.autoconnect yes \
    connection.autoconnect-priority $PRIORITY \
    802-11-wireless.hidden false
