#!/bin/bash
set -e

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
lazycast_dir="$HOME/lazycast_setup/lazycast"

echo "=== Raspberry Pi Zero 2 W - Wireless Cast Automated Installer (ﾉ◕ヮ◕)ﾉ*:･ﾟ✧ ==="

# 1. Expand Filesystem & Enable Console Autologin
sudo raspi-config nonint do_expand_rootfs
sudo raspi-config nonint do_boot_behaviour B2

# 2. Configure Silent Boot (Hide kernel text & blinking cursor)
sudo sed -i 's/console=tty1/console=tty3 quiet loglevel=3 vt.global_cursor_default=0 logo.nologo/' /boot/cmdline.txt 2>/dev/null || true

# 3. Mask tty1 login output to prevent console overwriting TV
sudo systemctl stop getty@tty1.service 2>/dev/null || true
sudo systemctl disable getty@tty1.service 2>/dev/null || true
sudo systemctl mask getty@tty1.service 2>/dev/null || true

# 4. Install Required Packages
sudo apt update
sudo apt install -y build-essential cmake git libx11-dev libasound2-dev libavformat-dev libavcodec-dev python3-evdev busybox python3-pygame fonts-dejavu-core fbi python3-pil bluez bluez-tools gpm iw net-tools wireless-tools

# 5. Build Userland OpenMAX Libraries
if [ ! -d "$HOME/userland" ]; then
    git clone --depth 1 https://github.com/raspberrypi/userland.git "$HOME/userland"
fi
if [ ! -r /opt/vc/src/hello_pi/hello_video/video.c ] || [ ! -r /opt/vc/lib/libopenmaxil.so ]; then
    (cd "$HOME/userland" && ./buildme)
fi
sudo make -C /opt/vc/src/hello_pi/libs/ilclient
sudo make -C /opt/vc/src/hello_pi/hello_video

# 6. Build LazyCast
mkdir -p "$HOME/lazycast_setup"
if [ ! -d "$HOME/lazycast_setup/lazycast" ]; then
    git clone https://github.com/homeworkc/lazycast.git "$HOME/lazycast_setup/lazycast"
fi
cd "$HOME/lazycast_setup/lazycast" && make

# 7. Apply Production Quality Settings (Player 2 + HDMI Audio + Continuous Stream)
sed -i 's/player_select = .*/player_select = 2/' "$HOME/lazycast_setup/lazycast/d2.py"
sed -i 's/disable_1920_1080_60fps = .*/disable_1920_1080_60fps = 1/' "$HOME/lazycast_setup/lazycast/d2.py"
sed -i 's/sound_output_select = .*/sound_output_select = 0/' "$HOME/lazycast_setup/lazycast/d2.py"

# Deploy from this repository after building upstream LazyCast.
install -m 0755 "$script_dir/boot_splash.py" "$script_dir/cast_gui.py" "$script_dir/all.sh" "$lazycast_dir/"
python3 "$script_dir/make_splash.py"
sudo install -m 0644 "$script_dir/lazycast.service" /etc/systemd/system/lazycast.service
sudo systemctl daemon-reload
sudo systemctl enable lazycast.service

# 11. Apply Network & Power Tweaks
sudo sysctl -w net.core.rmem_max=26214400
sudo sysctl -w net.core.rmem_default=26214400
sudo iwconfig wlan0 power off 2>/dev/null || true

echo "=== Installation Completed Successfully! (•̀ᴗ•́)و ̑̑ ==="
echo "Your Raspberry Pi will now automatically boot with the minimalist Apple loader into the Wireless Display Receiver!"
