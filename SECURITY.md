# Güvenlik

## Saklanmaması Gerekenler

- WireGuard private key
- WireGuard pre-shared key
- SSH private key
- API token ve parola
- Gerçek servis kimlikleri

Anahtar dosyaları sürüm kontrolüne eklenmemelidir. Örnekler `<PRIVATE_KEY_OLUSTUR>` gibi yer tutucular kullanmalıdır.

## Mevcut Anahtarların Yenilenmesi

Depoya eklenmiş olması ihtimaline karşı, önceki WireGuard private ve pre-shared key'ler hemen kullanılmamalı ve aşağıdaki şekilde yenilenmelidir:

```bash
umask 077
wg genkey | tee server_private.key | wg pubkey > server_public.key
```

Her peer için ayrı private key üret, public key'i sunucu yapılandırmasında kullan ve pre-shared key'i yeniden üret:

```bash
wg genpsk > peer.preshared.key
```

`*.key`, private yapılandırmalar ve üretilen dosyalar için `.gitignore` kullan.
