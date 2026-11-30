# USB tablet yansıtma

Raspberry Pi Zero 2 W üzerindeki 32 bit Bullseye, mevcut LazyCast systemd kurulumu,
RGB565 framebuffer ve derlenmiş Raspberry Pi OpenMAX ilclient kütüphanesi gerekir.
Pi’nin USB veri portu host modunda, tabletin USB hata ayıklaması açık olmalıdır.

```bash
sudo apt-get install adb curl build-essential python3-numpy python3-pil fonts-dejavu-core
sudo bash scripts/tablet/install.sh
```

Kurucu scrcpy 3.3.4 Android sunucusunu indirir ve SHA-256 özetini doğrular.
Çevrimdışı kurulumda aynı dosyayı bu dizine `scrcpy-server-3.3.4.jar` adıyla koyun.
ADB hizmeti, varsayılan olarak `chromecast` kullanıcısının mevcut yetkilendirmesini
kullanır. Başka bir kurulum hesabı için LazyCast systemd ortamında
`LAZYCAST_ADB_USER` değerini ayarlayın.

Tablet bağlanınca bekleme ekranı bağlantı veya izin durumunu gösterir.
Yansıtma kapanınca menüye dönülür. Aynı tablet yeniden takıldığında oturum açılır.
Video uzun kenarı en fazla 1024 piksel, 30 FPS ve 3 Mb/sn H.264 olarak ayarlanır.
Bu akış görüntü taşır. HDMI çıkış modu Pi’nin mevcut ekran ayarından gelir.

```bash
journalctl -u lazycast.service -f
```
