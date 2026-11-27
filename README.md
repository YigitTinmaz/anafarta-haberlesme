# ANAFARTA Haberleşme

Bu depo, ANAFARTA uçağının haberleşme kurulumu için Linux'ta gerekenleri anlatır.
Buradaki anlatım; Terminal'i veya MAVLink'i hiç kullanmamış birinin takip edebilmesi
için kısa ve basit tutulmuştur.

## Bu Depoda Ne Var?

Bu sistemde üç ana iş vardır:

1. **MAVLink verisini almak ve yönlendirmek**
2. **MAVProxy modülünü kurmak**
3. **Uzaktaki bilgisayarlara güvenli bağlanmak**

ANAFARTA kurulumunda kullanılan parçalar:

- MAVProxy: MAVLink mesajlarını bir yerden alıp başka yerlere aktaran program
- MAVLink Router: Seri port ile UDP veya TCP ağ bağlantıları arasındaki köprüyü yöneten program
- WireGuard: İnternetten güvenli özel ağ kuran VPN programı
- YKİ JSON Modülü: MAVProxy'den YKİ ekranına bağlantı durumlarını gönderen ek modül

## Adım Adım Takip

1. [Ağda hangi cihazın hangi IP'yi kullandığını öğren](docs/02-ag-topolojisi.md)
2. [MAVProxy ve MAVLink Router kur](docs/03-mavlink.md)
3. [WireGuard kur](docs/04-wireguard.md)
4. [Kurulumda sorun olursa bu kontrol listesini kullan](docs/05-sorun-giderme.md)
5. [YKİ JSON Modülünü kur](docs/06-yki-json-modulu.md)

## Hazır Config Dosyaları

- [MAVLink Router örneği](configs/mavlink-router.conf.example)
- [WireGuard örneği](configs/wg0.conf.example)

Config dosyası, bir programın ayarlarını içeren metin dosyasıdır.
Dosyaları sistemdeki asıl isimlere göre değiştirmeden kullanma.

## İlk Kurulumda Değiştirilmesi Gerekenler

Her komut çalışmayabilir. Önce şu bilgilerin sende olduğunu kontrol et:

- USB cihazının gerçek yolu
- Seri portun baud hızı
- Cihazların IP adresleri
- WireGuard anahtarları
- Sunucunun internetden görünen adresi
- Linux'taki internet çıkış ağ kartının adı

Bu bilgilere sahip olmadan gerçek config dosyası oluşturma.

## Kısa Terimler

- **Terminal:** Linux'ta komut yazılan pencere
- **IP adresi:** Bir cihazın ağdaki adı
- **Port:** Bir servisin ağdaki kapısı
- **UDP:** Veri göndermek için kullanılan hızlı, bağlantısız ağ yöntemi
- **MAVLink:** İHA ve yer cihazlarının birbirine gönderdiği mesaj standardı
- **Seri port:** USB veya kablo üzerinden verinin geldiği bağlantı
- **Baud hızı:** Seri bağlantıda saniyedeki veri aktarım hızı ayarı
- **Anahtar:** WireGuard için cihazın kimliğini doğrulayan gizli ve açık değerler
