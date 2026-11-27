# WireGuard Kurulumu

WireGuard, iki veya daha fazla cihazı güvenli özel bir ağda birbirine bağlayan
VPN yazılımıdır. Bu ağdaki adresler örneğin `10.8.0.1`, `10.8.0.2` şeklindedir.

## 1. Programı Kurma

```bash
sudo apt update
sudo apt install wireguard wireguard-tools -y
```

Kurulumun çalıştığını kontrol et:

```bash
which wg
which wg-quick
```

İki komutun yolu yazıyorsa kurulum tamamlanmıştır.

## 2. Anahtar Oluşturma

Her cihazın kendine ait gizli anahtarı olmalıdır.
Gizli anahtar diğer kişilere verilmez.

```bash
umask 077
mkdir -p ~/wireguard-keys
wg genkey | tee ~/wireguard-keys/private.key | wg pubkey > ~/wireguard-keys/public.key
chmod 600 ~/wireguard-keys/private.key
```

Bu komutların anlamı:

- `umask 077`: Yeni dosyalara başkalarının erişememesini sağlar.
- `mkdir -p`: Anahtar klasörünü oluşturur.
- `wg genkey`: Gizli anahtar oluşturur.
- `wg pubkey`: Gizli anahtardan açık anahtar çıkarır.
- `chmod 600`: Dosyayı yalnızca sahibi okuyup yazabilecek şekilde ayarlar.

Açık anahtarı göster:

```bash
cat ~/wireguard-keys/public.key
```

Açık anahtar, sunucu config dosyasına eklenebilir.
Gizli anahtarı repoya veya sohbetlere ekleme.

İki cihaz arasında ek gizli anahtar istenirse:

```bash
wg genpsk > ~/wireguard-keys/preshared.key
chmod 600 ~/wireguard-keys/preshared.key
```

Bu ortak anahtar, sunucu ve peer config dosyalarında birebir aynı olmalıdır.

## 3. Temel Terimler

- **Interface:** WireGuard'un oluşturduğu sanal ağ kartı
- **Peer:** VPN'e bağlanan başka bir cihaz
- **PrivateKey:** Cihaza ait gizli anahtar
- **PublicKey:** Başka cihazların kullanacağı açık anahtar
- **PresharedKey:** İki cihaz arasında ek ortak sır
- **AllowedIPs:** Hangi IP'nin hangi cihazın arkasında olduğu
- **Endpoint:** Peer'ın sunucuya bağlanacağı dış IP ve port
- **Handshake:** Anahtarların doğrulamasıyla gerçekleşen VPN bağlantısı

## 4. Sunucu Config Dosyası

Bu örnek merkezi WireGuard sunucusudur:

```ini
[Interface]
Address = 10.8.0.1/24
ListenPort = 51820
PrivateKey = <SUNUCU_GIZLI_ANAHTARI>

PostUp = iptables -I INPUT -p udp --dport 51820 -j ACCEPT
PostUp = iptables -A FORWARD -i wg0 -j ACCEPT
PostUp = iptables -A FORWARD -i <CIKIS_AG_KARTI> -o wg0 -j ACCEPT
PostUp = iptables -t nat -A POSTROUTING -o <CIKIS_AG_KARTI> -j MASQUERADE

PostDown = iptables -D INPUT -p udp --dport 51820 -j ACCEPT
PostDown = iptables -D FORWARD -i wg0 -j ACCEPT
PostDown = iptables -D FORWARD -i <CIKIS_AG_KARTI> -o wg0 -j ACCEPT
PostDown = iptables -t nat -D POSTROUTING -o <CIKIS_AG_KARTI> -j MASQUERADE

[Peer]
# Jetson-Super
PublicKey = <JETSON_SUPER_ACIK_ANAHTARI>
PresharedKey = <JETSON_SUPER_ORTAK_ANAHTARI>
AllowedIPs = 10.8.0.2/32

[Peer]
# RPi5
PublicKey = <RPI5_ACIK_ANAHTARI>
PresharedKey = <RPI5_ORTAK_ANAHTARI>
AllowedIPs = 10.8.0.5/32

[Peer]
# Jetson-NX
PublicKey = <JETSON_NX_ACIK_ANAHTARI>
PresharedKey = <JETSON_NX_ORTAK_ANAHTARI>
AllowedIPs = 10.8.0.6/32
```

Dosya yolunu aç:

```bash
sudo nano /etc/wireguard/wg0.conf
```

Anahtarları ve `<CIKIS_AG_KARTI>` alanını bu cihazın gerçek değerleriyle değiştir.

Çıkış ağ kartını bul:

```bash
ip route show default
ip -brief link
```

Varsayılan ağ kartı `eno1`, `eth0`, `enp...` veya `enx...` şeklinde olabilir.
Bulduğun ismi `<CIKIS_AG_KARTI>` yerine yaz.

## 5. Peer Config Dosyası

Peer, Jetson veya RPi5 olabilir. Örnek:

```ini
[Interface]
Address = 10.8.0.2/24
PrivateKey = <CIHAZ_GIZLI_ANAHTARI>

[Peer]
PublicKey = <SUNUCU_ACIK_ANAHTARI>
PresharedKey = <ORTAK_ANAHTAR>
Endpoint = <SUNUCU_IP_ADRESI>:51820
AllowedIPs = 10.8.0.0/24
PersistentKeepalive = 25
```

- RPi5 için `Address = 10.8.0.5/24`
- Jetson-NX için `Address = 10.8.0.6/24`
- `Endpoint`: Sunucunun internette görünen IP adresi veya DNS adı
- `PersistentKeepalive`: Cihaz 4G veya NAT arkasındaysa bağlantıyı canlı tutar

## 6. Ağdan Geçiş ve NAT

Sunucu, peer verisini diğer ağa taşıyabilmelidir:

```bash
echo 'net.ipv4.ip_forward=1' | sudo tee /etc/sysctl.d/99-wireguard.conf
sudo sysctl --system
```

- `ip_forward=1`: Linux'un bir ağdan gelen veriyi başka ağa yönlendirmesine izin verir.
- `sysctl --system`: Bu ayarı hemen uygular.

## 7. WireGuard'ı Açma

```bash
sudo chmod 600 /etc/wireguard/wg0.conf
sudo wg-quick up wg0
sudo wg show
```

- `chmod 600`: Config dosyasını yalnızca sahibi okuyabilsin.
- `wg-quick up wg0`: VPN bağlantısını açar.
- `wg show`: Bağlantı, anahtar ve handshake durumunu gösterir.

Açılışta otomatik çalıştırma:

```bash
sudo systemctl enable wg-quick@wg0
sudo systemctl start wg-quick@wg0
sudo systemctl status wg-quick@wg0
```

Kapatma:

```bash
sudo wg-quick down wg0
```
