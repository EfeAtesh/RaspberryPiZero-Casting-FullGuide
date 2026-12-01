# Raspberry Pi Zero 2 W ile Ekran Yansıtma

Pi Zero 2 W’yi HDMI ekran için **Miracast alıcısına** dönüştürün. Samsung Smart View ve Windows ile kablosuz, Android tabletle USB üzerinden yansıtma yapabilirsiniz.

[English](README.md) · [USB kurulumu](scripts/tablet/README.md) · [Mimari ve sorun giderme](docs/DOCUMENTATION_TR.md)

## 1. Bilgisayarda SD kartı hazırlayın

Raspberry Pi Imager ile karta **Raspberry Pi OS Lite (32 bit Bullseye)** yazın. Bullseye listede yoksa **Özel imaj kullan** seçeneğiyle indirdiğiniz dosyayı seçin. [Bullseye Lite imajı](https://downloads.raspberrypi.org/raspios_lite_armhf/images/raspios_lite_armhf-2023-05-03/2023-05-03-raspios-bullseye-armhf-lite.img.xz)

Imager’da cihaz adını `raspberrypi` yapın, `chromecast` kullanıcısını ve kendi parolanızı oluşturun. Parolayla SSH erişimini açın, **2.4 GHz Wi-Fi** ağınızı ve Wi-Fi ülkenizi ayarlayın.

Kartı Pi’ye takmadan önce açılış bölümündeki `config.txt` dosyasını açın. Aşağıdaki değerleri ayarlayın. `dtoverlay=vc4-kms-v3d` etkinse onu aşağıdaki Fake KMS satırıyla değiştirin.

```ini
dtoverlay=vc4-fkms-v3d
gpu_mem=256
```

## 2. Bilgisayardan Pi’ye SSH ile bağlanın

HDMI’ı bağlayın, kartı takın ve Pi’ye **PWR IN** üzerinden güç verin. Bilgisayar aynı yerel ağda olsun. Mac/Linux’ta **Terminal**, Windows’ta **PowerShell** açın.

```bash
ssh chromecast@raspberrypi.local
```

İlk bağlantıda sunucu anahtarını onaylayın ve Imager’da belirlediğiniz parolayı girin. Komut satırında `chromecast@raspberrypi` görünüyorsa artık Pi’ye bağlısınız.

`raspberrypi.local` açılmazsa modeminizin **Bağlı cihazlar** listesinden Pi’nin IP adresine bakın. `ssh chromecast@PI_IP` komutunda `PI_IP` yerine o adresi yazın. Bağlantı parola sormadan zaman aşımına uğruyorsa Pi’nin Wi-Fi’ye bağlandığını ve SSH’nin açık olduğunu kontrol edin.

## 3. SSH üzerinden Pi’ye kurun

Aşağıdaki komutları **Pi’ye bağlandıktan sonra** çalıştırın. Kurucu sistem ayarları için gerektiğinde `sudo` kullanır.

```bash
sudo apt update
sudo apt install -y git
git clone https://github.com/EfeAtesh/RaspberryPiZero-Casting-FullGuide.git
cd RaspberryPiZero-Casting-FullGuide
bash scripts/install.sh
```

Kurucu tamamlanınca `sudo reboot` çalıştırın. SSH bağlantısı kapanır. Pi yeniden açıldığında aynı SSH komutuyla bağlanabilirsiniz.

## 4. Yansıtmayı başlatın

- **Kablosuz** — Tablette Smart View’u açın veya Windows’ta **Win + K** tuşlarına basın. Pi’yi seçin ve istenirse `31415926` PIN kodunu girin.
- **USB** — Host modu ve Android hata ayıklama izni için [USB tablet kılavuzunu](scripts/tablet/README.md) izleyin. Bu kurulumda SSH için Wi-Fi’yi kullanın.

Yansıtma çalışmazsa Pi’de servis durumuna ve günlüğe bakın.

```bash
systemctl is-active lazycast.service
sudo journalctl -u lazycast.service -b -n 40 --no-pager
```
