# MAVProxy ve MAVLink Router Kurulumu

Bu rehberde MAVProxy ve MAVLink Router kurulumu Linux'ta sırayla anlatılır.
Komutları kopyalamadan önce gerçek cihaz adlarını ve IP adreslerini değiştir.

## MAVProxy Ne Yapar?

MAVProxy, uçuş kontrolcüsünden gelen MAVLink verisini okuyar.
Daha sonra bu veriyi başka bir uygulamaya veya UDP ağına aktarabilir.

## 1. MAVProxy Kurulumu

Ubuntu veya Debian kullanan bir bilgisayarda:

```bash
sudo apt update
sudo apt install python3-pip python3-dev python3-wxgtk4.0 -y
python3 -m pip install mavproxy future PyYAML --user --break-system-packages
```

Ne yapar:

- `sudo apt update`: Linux paket listesini günceller.
- `sudo apt install`: Programları kurar.
- `python3 -m pip install`: MAVProxy ve Python bağımlılıklarını kurar.
- `--user`: Paketi bilgisayarın tamamına değil kullanıcıya kurar.

Kurulum doğruysa:

```bash
which mavproxy.py
mavproxy.py --help
```

Ekranda bir MAVProxy yardım metni çıkmalıdır.

## 2. USB Seri Cihazını Bulma

USB uçuş kontrolcüsünü veya seri modülü bilgisayara takın.

```bash
lsusb
ls -l /dev/serial/by-id/
```

- `lsusb`: Takılı USB cihazlarını listeler.
- `/dev/serial/by-id/`: Kalıcı USB seri cihaz yolunu verir.

Cihazı takıp çıktıyı incele. Örnek:

```text
/dev/serial/by-id/usb-FTDI_FT232R_USB_UART_A10JYH2S-if00-port0
```

Buradaki cihaz yolunu daha sonra komutlarda kullanacağız.
Kısa yol olan `/dev/ttyUSB0` bazen yeniden takıldığında değişebilir.

Seri cihaz için gerekli izin:

```bash
sudo usermod -aG dialout "$USER"
```

Sonra oturumu kapatıp yeniden aç.
Veya yeni izinlerle çalıştırmak için:

```bash
newgrp dialout
```

## 3. MAVProxy Basit Çalıştırma

Örnek seri bağlantısı:

```bash
mavproxy.py --master=/dev/serial/by-id/<CIHAZ_YOLU>,57600
```

- `--master`: MAVLink verisinin geldiği kaynak
- `<CIHAZ_YOLU>`: Gerçek seri cihaz yolu
- `57600`: Seri bağlantı hızı

Seri hızı 57600 olmayabilir. Cihazın baud ayarı ile burada yazan değer aynı olmalıdır.

Örnek UDP bağlantısı:

```bash
mavproxy.py --master=udp:0.0.0.0:15001
```

- `udp:`: UDP üzerinden bağlantı kurar.
- `0.0.0.0`: Bilgisayardaki tüm ağ kartlarından gelen veriyi dinler.
- `15001`: Dinlenecek kapı numarasıdır.

## 4. MAVProxy Çıktıları

Seri veriyi birden çok bilgisayara göndermek için:

```bash
mavproxy.py \
  --master=/dev/serial/by-id/<CIHAZ_YOLU>,57600 \
  --out=udp:192.168.1.60:14570 \
  --out=udp:192.168.1.45:14570
```

- `--out`: Verinin gönderileceği hedef
- `192.168.1.60`: YKİ bilgisayarının IP adresi
- `14570`: YKİ'nin dinlediği UDP portu

Her `--out` bir yeni hedef ekler.

## 5. MAVLink Router Kurulumu

MAVLink Router, bir seri porttan gelen veriyi birden çok UDP bağlantısına
dağıtır. MAVProxy ile birlikte kullanılabilir.

Gerekli derleme programlarını kur:

```bash
sudo apt install git meson ninja-build pkg-config gcc g++ systemd \
  libsystemd-dev cmake -y
```

Kaynak kodu indir ve derle:

```bash
git clone https://github.com/mavlink-router/mavlink-router.git
cd mavlink-router
git submodule update --init --recursive
meson setup build . -Dsystemdsystemunitdir=/usr/lib/systemd/system
ninja -C build
sudo ninja -C build install
```

Kurulum kontrolü:

```bash
which mavlink-routerd
```

Bir yol yazması beklenir. Yazmıyorsa kurulum tamamlanmamıştır.

## 6. MAVLink Router Config Dosyası

Config klasörünü ve dosyasını aç:

```bash
sudo mkdir -p /etc/mavlink-router
sudo nano /etc/mavlink-router/main.conf
```

Örnek dosya bu depoda:

`configs/mavlink-router.conf.example`

Dosya örneği:

```ini
[General]
MavlinkVersion=2

[UdpEndpoint from_mavproxy]
Mode=Server
Address=0.0.0.0
Port=14600
AllowSrcSysOut=1

[UartEndpoint tracker]
Device=/dev/serial/by-id/<CIHAZ_YOLU>
Baud=57600

[UdpEndpoint tracker_gcs]
Mode=normal
Address=192.168.1.131
Port=14570
```

Bu satırlar ne demek:

- `MavlinkVersion=2`: MAVLink sürüm 2 mesajlarını kullanır.
- `UdpEndpoint`: UDP üzerinden veri alınacak veya gönderilecek yeri tanımlar.
- `Mode=Server`: Router bu portu dinler.
- `Mode=normal`: Router veriyi belirlenen hedefe gönderir.
- `Address=0.0.0.0`: Tüm ağ kartlarından gelen veriyi dinler.
- `UartEndpoint`: USB seri cihazının ayarını tanımlar.
- `Device`: Gerçek seri cihaz yoludur.
- `Baud`: Seri bağlantı hızıdır.

## 7. MAVLink Router'ı Çalıştırma

```bash
sudo mavlink-routerd -c /etc/mavlink-router/main.conf
```

- `-c`: Kullanılacak config dosyasını seçer.

Terminal açık kalabilir. Programı arka planda çalıştırmak için systemd
kullanmak daha kolaydır. Bu depo başlangıç için manuel komutu gösterir.

## 8. MAVProxy ve Router'ı Birlikte Kullanma

Önce Router'ı bir terminalde çalıştır:

```bash
sudo mavlink-routerd -c /etc/mavlink-router/main.conf
```

Yeni bir terminalde MAVProxy başlat:

```bash
mavproxy.py \
  --master=udp:0.0.0.0:15001 \
  --master=udp:0.0.0.0:15002 \
  --master=/dev/serial/by-id/<CIHAZ_YOLU>,57600 \
  --out=udp:192.168.1.60:14570 \
  --out=udp:192.168.1.45:14570 \
  --load-module=ykijson
```

Bu komutta seri ve iki UDP kaynağından veri alınır.
Veriler YKİ ve YYKİ bilgisayarlarına gönderilir.
`ykijson` modülü YKİ ekranı için ek JSON verisi oluşturur.

Modül henüz kurulmadıysa [YKİ JSON Modülü](06-yki-json-modulu.md) bölümünü takip et.

## 9. Çalıştığını Kontrol Etme

```bash
sudo ss -lunp
ps -ef | grep -E '[m]avproxy|[m]avlink-router'
ls -l /dev/serial/by-id/
```

- `ss -lunp`: Hangi UDP portlarının dinlendiğini gösterir.
- `ps -ef`: Çalışan programları listeler.
- `ls -l`: Seri cihazın hala bağlı olduğunu gösterir.
