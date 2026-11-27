# Ağ Topolojisi

Buradaki amaç, hangi cihazın hangi IP adresini kullandığını ve bağlantının
nasıl ilerlediğini tek ekranda göstermektir.

## Cihaz ve IP Tablosu

| Cihaz | Görevi | IP adresi |
|---|---|---|
| YKİ | Okul bilgisayarındaki yer kontrolü | 192.168.1.60 |
| YYKİ | Yedek/toprak bilgisayarı | 192.168.1.45 |
| Tracker UBQ | Tracker Yer ağı cihazı | 192.168.1.22 |
| HPC | Yer bilgisayarı | 192.168.1.80 |
| Uçak UBQ | Uçaktaki ağ cihazı | 192.168.1.23 |
| Jetson | Uçaktaki bilgisayar | 192.168.1.12 |
| R_İÇ | İç ağ routeri | 192.168.1.1 |
| R_DIŞ | Router dış ağı | 192.168.11.1 |
| VS_İÇ | Firewall/NAT iç arayüzü | 192.168.11.2 |
| VS_DIŞ | Firewall/NAT dış arayüzü | 10.0.0.125 |
| TEKNOFEST YS | TEKNOFEST yer sistemi | 10.0.0.10 |

## Ağların Anlamı

- `192.168.1.0/24`: Yer ve uçak içindeki normal yerel ağ
- `192.168.11.0/24`: Router ile Firewall PC arasındaki ara ağ
- `10.0.0.0/24`: TEKNOFEST dış ağ
- `10.8.0.0/24`: WireGuard VPN ağı

`/24` ifadesi o ağda 254 cihaz IP'si kullanılabileceğini gösterir.

## Basit Bağlantı Şeması

```text
192.168.1.0/24
|
|- YKİ .............. 192.168.1.60
|- YYKİ ............. 192.168.1.45
|- Tracker UBQ ...... 192.168.1.22
|- HPC .............. 192.168.1.80
|- Uçak Jetson ...... 192.168.1.12
`- R_İÇ Router ...... 192.168.1.1
                      |
                      `- R_DIŞ ... 192.168.11.1
                                  |
                                  `- VS_İÇ ... 192.168.11.2
                                               |
                                               `- VS_DIŞ ... 10.0.0.125
                                                               |
                                                               `- YS ... 10.0.0.10

10.8.0.0/24 WireGuard
|
|- WireGuard Sunucu . 10.8.0.1
|- Jetson-Super ..... 10.8.0.2
|- RPi5 ............. 10.8.0.5
`- Jetson-NX ........ 10.8.0.6
```

## Bağlantı Nasıl İlerler?

1. Jetson, uçakta `192.168.1.1` routerına erişir.
2. İç ağdaki verilere önce `192.168.1.0/24` üzerinden ulaşılır.
3. Dış ağ veya TEKNOFEST için veri `192.168.11.0/24` ağına gider.
4. Firewall PC, ilgili trafiği `10.0.0.0/24` ağına yönlendirir.
5. WireGuard üzerinden bağlanan cihazlar `10.8.0.0/24` ağını kullanır.

## Kendi Ağ Kartını Öğrenme

Linux'ta ağ kartı ismini bulmak için:

```bash
ip -brief link
```

Çıktıda `eth0`, `eno1`, `enp...` veya `enx...` gibi isimler görülebilir.
Bu isimler, WireGuard veya firewall ayarlarında kullanılır.

Ağ IP'lerini ve yönlendirme kurallarını görmek için:

```bash
ip -brief address
ip route
```
