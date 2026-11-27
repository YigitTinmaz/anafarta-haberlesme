# YKİ JSON Modülü

Bu modül, MAVProxy üzerinden gelen link durumlarını YKİ ekranına UDP JSON
paketi olarak gönderir.

## Depodaki Dosyalar

```text
tools/anafarta_yki_json_sender/
|- mavproxy_ykijson.py
|- config.json
`- install.sh
```

- `mavproxy_ykijson.py`: Asıl modül
- `config.json`: Hedef IP, port ve link isimleri
- `install.sh`: Modülü MAVProxy'nin modül klasörüne kurar

## 1. MAVProxy'yi Kur

Modülü kurmadan önce MAVProxy kurulu olmalıdır:

```bash
python3 -m pip install mavproxy --user --break-system-packages
```

Kurulumun bulunduğu yolu doğrula:

```bash
which mavproxy.py
python3 -m pip show mavproxy
```

## 2. Modülü Kur

Depo klasöründeyken:

```bash
cd tools/anafarta_yki_json_sender
chmod +x install.sh
./install.sh
```

`install.sh` şu işleri yapar:

1. MAVProxy modül klasörünü bulur.
2. Config dosyasını `~/.config/anafarta-yki-json/` altına kopyalar.
3. `mavproxy_ykijson.py` dosyasını MAVProxy modül klasörüne kopyalar.
4. Sonunda nasıl başlatılacağını yazdırır.

Zaten config dosyan varsa installer onu değiştirmez.

## 3. Config Dosyasını Düzenle

```bash
nano ~/.config/anafarta-yki-json/config.json
```

Önemli bölüm:

```json
{
  "target": {
    "host": "192.168.1.60",
    "port": 14660
  },
  "period_s": 1.0,
  "window_s": 5.0,
  "down_after_s": 3.0,
  "rf_stale_s": 3.0
}
```

- `host`: JSON paketi gönderilecek YKİ IP adresi
- `port`: YKİ uygulamasının dinlediği UDP portu
- `period_s`: Kaç saniyede bir paket gönderileceği
- `window_s`: Bağlantı kalitesi hesaplaması için kullanılan süre
- `down_after_s`: Mesaj gelmezse bağlantının kaç saniyeden sonra kesik sayılacağı

Config dosyasını değiştirdikten sonra MAVProxy'yi yeniden başlat.

## 4. Modülü MAVProxy ile Başlat

```bash
mavproxy.py \
  --master=udp:0.0.0.0:15001 \
  --master=udp:0.0.0.0:15002 \
  --load-module=ykijson
```

Seri cihaz da eklenecekse:

```bash
mavproxy.py \
  --master=udp:0.0.0.0:15001 \
  --master=udp:0.0.0.0:15002 \
  --master=/dev/serial/by-id/<CIHAZ_YOLU>,57600 \
  --load-module=ykijson
```

MAVProxy başlamadan önce `<CIHAZ_YOLU>` gerçek cihaz yoluyla değiştirilmelidir.

Logda şu satır görünmelidir:

```text
[ykijson] dashboard-compatible JSON -> 192.168.1.60:14660/UDP
```

Bu satır modülün config dosyasını okuyup hedefe paket hazırladığını gösterir.

## 5. UDP Paketini Kontrol Et

Başka bir Terminalde YKİ hedefinin 14660 portunu dinleyebilirsin:

```bash
sudo tcpdump -n -A -i any udp port 14660
```

- `tcpdump`: Ağ paketlerini gösterir.
- `-n`: IP adreslerini isimlere çevirmeden yazdırır.
- `-A`: Paket içeriğini okunabilir şekilde gösterir.
- `-i any`: Tüm ağ kartlarını dinler.
- `udp port 14660`: Yalnızca bu UDP portunu seçer.

## 6. Modül Bulunamazsa

Şu hata görünebilir:

```text
No module named ykijson
```

Modülü tekrar kur:

```bash
cd tools/anafarta_yki_json_sender
./install.sh
```

Modül klasörünü bulmak için:

```bash
python3 -c "import MAVProxy.modules, os; print(os.path.dirname(MAVProxy.modules.__file__))"
```

Çıkan klasörde `mavproxy_ykijson.py` dosyasının olduğunu kontrol et.

## 7. UDP Paketleri Gitmiyorsa

Kontrol et:

- `target.host` YKİ bilgisayarının gerçek IP adresi mi?
- `target.port` YKİ uygulamasının dinlediği port ile aynı mı?
- İki bilgisayar ağ üzerinden birbirine ping atabiliyor mu?
- Güvenlik duvarı UDP 14660 portunu engelliyor mu?
