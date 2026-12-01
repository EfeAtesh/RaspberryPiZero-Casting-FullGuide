# USB tablet yansıtma

32 bit Bullseye çalışan Raspberry Pi Zero 2 W üzerinde önce [temel LazyCast kurulumunu](../../README_TR.md#1-hızlı-kurulum-kılavuzu) tamamlayın. USB kurucusu mevcut systemd servisini, bekleme görselini ve derlenmiş OpenMAX `ilclient` kütüphanesini kullanır. Animasyon RGB565 framebuffer gerektirir.

## 1. Pi’nin USB veri portunu hazırlayın

Pi'ye `PWR IN` üzerinden güç verin. Ayarı değiştirmeden önce Pi'ye Wi-Fi üzerinden SSH ile bağlanabildiğinizden emin olun. Bullseye'da ayar dosyaları `/boot` altındadır.

- `/boot/config.txt` içindeki etkin `dtoverlay=dwc2` satırını `dtoverlay=dwc2,dr_mode=host` olarak değiştirin. Satır yoksa ekleyin.
- `/boot/cmdline.txt` içinde `modules-load=dwc2,g_ether` varsa `modules-load=dwc2` olarak değiştirin. Dosyanın tamamı tek satır kalmalı. Önceden USB Ethernet için etkinleştirilmiş `g_ether`, host modunda devre dışı kalır.

```bash
sudo reboot
```

## 2. USB yansıtmayı yükleyin

Yeniden bağlanıp Pi’de klonladığınız proje dizinine dönün.

```bash
cd ~/RaspberryPiZero-Casting-FullGuide
sudo apt update
sudo apt install -y adb curl build-essential python3-numpy python3-pil fonts-dejavu-core
sudo bash scripts/tablet/install.sh
```

## 3. Tableti bağlayın

Tablette USB hata ayıklamayı açın. Tableti OTG adaptörü ve veri kablosuyla Pi’nin `USB` veri portuna takın. İlk bağlantıda tabletin kilidini açıp USB hata ayıklama iznini onaylayın.

Kurucu scrcpy 3.3.4 Android sunucusunu indirir ve SHA-256 özetini doğrular.
Çevrimdışı kurulumda aynı dosyayı bu dizine `scrcpy-server-3.3.4.jar` adıyla koyun.
ADB hizmeti, varsayılan olarak `chromecast` kullanıcısının mevcut yetkilendirmesini
kullanır. Başka bir kurulum hesabı için LazyCast systemd ortamında
`LAZYCAST_ADB_USER` değerini ayarlayın.

Tablet bağlanınca bekleme ekranı bağlantı veya izin durumunu gösterir.
Yansıtma kapanınca menüye dönülür. Aynı tablet yeniden takıldığında oturum açılır.
USB oturumu açılırken akışın uzun kenarı HDMI ekran boyutuna ve tabletin en-boy oranına göre hesaplanır. H.264 akışı en fazla 30 FPS gönderilir.
Tablet döndüğünde donanım oynatıcısı yeni video biçimiyle yeniden başlatılır.
USB yayını sırasında HDMI arka planı siyahtır.
Bu akış görüntü taşır. HDMI çıkış modu Pi’nin mevcut ekran ayarından gelir.

```bash
journalctl -u lazycast.service -f
```
