#!/usr/bin/env bash
set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_DIR="$HOME/.config/anafarta-yki-json"

mkdir -p "$CONFIG_DIR"

if [[ ! -f "$CONFIG_DIR/config.json" ]]; then
    cp "$SRC_DIR/config.json" "$CONFIG_DIR/config.json"
    echo "Config oluşturuldu: $CONFIG_DIR/config.json"
else
    echo "Mevcut config korundu: $CONFIG_DIR/config.json"
fi

MODDIR="$(python3 - <<'PY'
import os
import MAVProxy.modules
print(os.path.dirname(os.path.realpath(MAVProxy.modules.__file__)))
PY
)"

install -m 644 \
    "$SRC_DIR/mavproxy_ykijson.py" \
    "$MODDIR/mavproxy_ykijson.py"

echo
echo "Kurulum tamamlandı."
echo "MAVProxy modülü : $MODDIR/mavproxy_ykijson.py"
echo "Config          : $CONFIG_DIR/config.json"
echo
echo "MAVProxy'yi --load-module=ykijson ile başlat."
