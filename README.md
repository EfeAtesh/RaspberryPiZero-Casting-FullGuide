# Raspberry Pi Zero 2 W Casting

Turn a Pi Zero 2 W into an HDMI receiver for **Miracast** (Samsung Smart View or Windows) and optional **Android USB mirroring**.

[Türkçe](README_TR.md) · [USB setup](scripts/tablet/README.md) · [Architecture and troubleshooting](docs/DOCUMENTATION_EN.md)

## 1. Prepare the microSD card on your computer

Use Raspberry Pi Imager to write **Raspberry Pi OS Lite (32-bit Bullseye)**. Select the Bullseye image through **Use custom** if it is missing from the list. [Bullseye Lite image](https://downloads.raspberrypi.org/raspios_lite_armhf/images/raspios_lite_armhf-2023-05-03/2023-05-03-raspios-bullseye-armhf-lite.img.xz)

In Imager, set the hostname to `raspberrypi`, create the user `chromecast` with a password you choose, enable SSH with password authentication, and configure your **2.4 GHz Wi-Fi** and Wi-Fi country.

Open `config.txt` on the card’s boot partition before inserting it into the Pi. Set the following values. If `dtoverlay=vc4-kms-v3d` is enabled, replace it with the Fake KMS line below.

```ini
dtoverlay=vc4-fkms-v3d
gpu_mem=256
```

## 2. Connect from your computer over SSH

Connect HDMI, insert the card and power the Pi through **PWR IN**. Connect your computer to the same local network. Open **Terminal** on macOS/Linux or **PowerShell** on Windows. Mine is called chromecast

```bash
ssh chromecast@raspberrypi.local
```

Accept the host key on the first connection, then enter the password you set in Imager. When the prompt shows `chromecast@raspberrypi`, you're in the Pi's shell.

If `raspberrypi.local` fails to resolve, find the Pi’s IP under **Connected devices** in your router and run `ssh chromecast@PI_IP`, replacing `PI_IP` with that address. If the connection times out before asking for a password, check that the Pi joined Wi-Fi and that SSH is enabled.

**Make sure that you are on 2.4GHz network of your wifi. Other wise you will not connect to your raspberry pi.**

## 3. Install on the Pi over SSH

Run these commands in the **Pi shell**. The installer uses `sudo` for system changes.

```bash
sudo apt update
sudo apt install -y git
git clone https://github.com/EfeAtesh/RaspberryPiZero-Casting-FullGuide.git
cd RaspberryPiZero-Casting-FullGuide
bash scripts/install.sh
```

After the installer succeeds, run `sudo reboot`. SSH will close. Reconnect using the same SSH command once the Pi starts again.

## 4. Start casting

- **Wi-Fi:** Open Smart View on the tablet or press **Win + K** on Windows. Select the Pi and enter `31415926` if prompted.
- **USB:** Follow the [USB tablet setup](scripts/tablet/README.md) to configure host mode and authorize Android USB debugging. Keep SSH on Wi-Fi for this setup.

If casting fails, check the service from the Pi shell.

```bash
systemctl is-active lazycast.service
sudo journalctl -u lazycast.service -b -n 40 --no-pager
```
