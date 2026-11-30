import ctypes
import math
import mmap
import os
import time
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

root = Path(__file__).resolve().parent
status_file = Path("/run/lazycast-tablet-state")
fb = Path("/sys/class/graphics/fb0")
width, height = map(int, (fb / "virtual_size").read_text().strip().split(","))
stride = int((fb / "stride").read_text())
if int((fb / "bits_per_pixel").read_text()) != 16 or stride != width * 2:
    raise RuntimeError("Unsupported framebuffer layout")


def rgb565(image):
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint16)
    return ((rgb[:,:,0] >> 3) << 11) | ((rgb[:,:,1] >> 2) << 5) | (rgb[:,:,2] >> 3)


def frames():
    with Image.open("splash.png") as source:
        base = source.convert("RGB").resize((width, height), Image.BILINEAR)
    mask = Image.new("L", base.size)
    ImageDraw.Draw(mask).ellipse(
        (round(width*.12), round(height*.21), round(width*.88), round(height*.88)),
        fill=255,
    )
    mask = mask.filter(ImageFilter.GaussianBlur(max(8, round(height*.095))))
    panel = Image.new("L", base.size)
    ImageDraw.Draw(panel).rectangle(
        (round(width*.23), round(height*.325), round(width*.77), round(height*.80)),
        fill=255,
    )
    mask = ImageChops.subtract(mask, panel.filter(ImageFilter.GaussianBlur(5)))
    black = Image.new("RGB", base.size)
    return [
        rgb565(ImageChops.add(base, Image.composite(Image.new("RGB", base.size, tint), black, mask)))
        for tint in ((12, 17, 27), (36, 49, 72))
    ]


messages = {
    "closed": "Yansıtma kapandı. Tekrar başlatmak için tableti çıkarıp takın.",
    "idle": "USB üzerinden Android cihaz bulunamadı.",
    "connecting": "Tablet bağlanıyor…",
    "authorize": "Tabletten USB hata ayıklamasına izin verin.",
    "starting": "Yansıtma başlatılıyor…",
    "error": "Görüntü başlatılamadı. Yeniden deneniyor…",
    "debug": "USB bağlantısı algılandı. Tablette USB hata ayıklamayı açın.",
    "adb": "USB bağlantısı kontrol ediliyor…",
}
soft, bright = frames()
mix = ctypes.CDLL(str(root / "blend.so")).blend565
mix.argtypes = [ctypes.c_void_p]*3 + [ctypes.c_size_t, ctypes.c_uint]
mix.restype = None
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", max(14, height // 34))
labels = {}
for state, message in messages.items():
    box = font.getbbox(message)
    w, h = box[2]-box[0]+40, box[3]-box[1]+20
    label = Image.new("RGB", (w,h), "#1c1c1e")
    ImageDraw.Draw(label).text((20-box[0],10-box[1]), message, font=font, fill="#f5f5f7")
    labels[state] = rgb565(label)

with open("/dev/fb0", "r+b", buffering=0) as device:
    memory = mmap.mmap(device.fileno(), stride*height)
    screen = np.ndarray((height,width), dtype=np.uint16, buffer=memory)
    # Compose offscreen so only a finished frame is copied to scanout.
    back = np.empty_like(screen)
    print("Standby animation ready", flush=True)
    last = None
    while True:
        now = time.monotonic()
        try:
            state = status_file.read_text().strip()
        except FileNotFoundError:
            state = "adb"
        # 32 blend levels, sampled on a continuous six-second cosine curve.
        alpha = round(16 * (1 - math.cos(now * math.tau / 6)))
        if (alpha, state) != last:
            mix(back.ctypes.data, soft.ctypes.data, bright.ctypes.data, back.size, alpha)
            label = labels.get(state, labels["adb"])
            h,w = label.shape
            x,y = (width-w)//2, round(height*.838)-h//2
            back[y:y+h, x:x+w] = label
            screen[:] = back
            last = (alpha, state)
        time.sleep(max(.002, 1/30 - (time.monotonic()-now)))
