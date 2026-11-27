# Sorun Giderme

Sorun çıktığında hepsini aynı anda değiştirme.
Önce aşağıdan küçük kontroller yap. Sorunun nerede olduğunu bul.

## 1. Bilgisayarın Ağda Olup Olmadığını Kontrol Et

```bash
ip route
ip -brief address
ping -c 4 192.168.1.1
ping -c 4 192.168.1.60
```

- `ping` cevap veriyorsa ağ adresine ulaşılabiliyor.
- Cevap yoksa IP, kablo veya router ayarını kontrol et.
- `%100 packet loss` paketlerin hiç karşıya ulaşmadığını gösterir.

## 2. Seri Cihazı Kontrol Et

```bash
ls -l /dev/serial/by-id/
ls -l /dev/ttyACM* /dev/ttyUSB* 2>/dev/null
sudo dmesg | tail -n 30
```

Seri cihaz görünmüyorsa:

- USB kablosunu çıkarıp tekrar tak.
- Farklı USB portu dene.
- Cihazın güç aldığını kontrol et.
- `dmesg` satırlarında hata var mı bak.

İzin hatası varsa:

```bash
sudo usermod -aG dialout "$USER"
newgrp dialout
```

Ardından oturumu yeniden aç.

## 3. Seri Port Başka Program Tarafından Açılmış mı?

```bash
sudo lsof /dev/ttyUSB0
sudo lsof /dev/ttyACM0
ps -ef | grep -E '[m]avproxy|[m]avlink-router'
```

- `lsof`: Hangi programın seri portu kullandığını gösterir.
- `ps -ef`: Çalışan MAVProxy veya MAVLink Router programlarını listeler.

Seri portu tek bir program açmalıdır.
MAVProxy ile MAVLink Router ikisi de aynı USB cihazını açıyorsa
`Device or resource busy` hatası alınabilir.

## 4. MAVProxy Çalışıyor mu?

```bash
which mavproxy.py
mavproxy.py --help
ps -ef | grep '[m]avproxy'
```

Kontrol edilecekler:

- MAVProxy kurulduğu için `which mavproxy.py` bir yol göstermeli.
- Cihaz yolu doğru olmalı.
- Baud hızı cihazla aynı olmalı.
- MAVProxy çıkış IP adresleri ağdan erişilebilir olmalı.

## 5. MAVLink Router Çalışıyor mu?

```bash
which mavlink-routerd
sudo mavlink-routerd -c /etc/mavlink-router/main.conf
sudo ss -lunp | grep -E '14570|14600|15001|15002'
```

- `which`: Router binary dosyasının yerini bulur.
- `ss -lunp`: Dinlenen UDP portlarını gösterir.
- Config dosyasında portların doğru yazıldığını kontrol et.
- Seri cihaz yolu tekrar takılınca değişmediyse config dosyasını güncelle.

## 6. WireGuard Açıldı mı?

```bash
sudo wg show
sudo wg-quick up wg0
ping -c 4 10.8.0.1
ping -c 4 10.8.0.2
ping -c 4 10.8.0.5
ping -c 4 10.8.0.6
```

### Handshake Satırı Yoksa

Şunları kontrol et:

- Sunucu ve peer public key doğrusu karşıdaki config'te mi?
- Preshared key iki tarafta aynı mı?
- Peer'daki `Endpoint` dış IP veya DNS adresini doğru gösteriyor mı?
- Routerda UDP 51820 dışa yönlendirildi mi?
- Sunucu 51820 portunu dinliyor mu?

```bash
sudo ss -lunp | grep 51820
```

### Ping Gitmiyor Ama Handshake Varsa

```bash
sudo ip route
sudo sysctl net.ipv4.ip_forward
sudo iptables -L FORWARD -v -n
```

- `AllowedIPs` doğru IP aralığını içeriyor mu?
- Sunucuda IP forwarding açıldı mı?
- Peer NAT arkasındaysa keepalive ayarı var mı?
- Çıkış ağ kartı doğru seçildi mi?

IP forwarding gerekiyorsa:

```bash
echo 'net.ipv4.ip_forward=1' | sudo tee /etc/sysctl.d/99-wireguard.conf
sudo sysctl --system
```

## Hızlı Karar Tablosu

| Ne oluyor? | Önce bakılacak yer |
|---|---|
| Seri cihaz görünmüyor | USB kablo, USB port, `dmesg`, `by-id` |
| Permission veya busy hatası | dialout grubu, çalışan processler |
| Heartbeat gelmiyor | Seri yol, baud hızı, uçuş kontrolcüsü |
| UDP portu görünmüyor | MAVProxy veya Router çalışıyor mu |
| WireGuard açılmıyor | Config, private key, firewall |
| Handshake yok | Public key, PSK, Endpoint, UDP 51820 |
| Ping yok | AllowedIPs, forwarding, route, NAT |
