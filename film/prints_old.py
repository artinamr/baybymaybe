"""The slow phone's page, the inbox's plate and badge (Pillow, Inter). python film/prints_old.py film/tex"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prints import font, text, OUT

os.makedirs(OUT, exist_ok=True)


def page():
    """620 x 1240 cm of screen: a page that has not come yet. Colours as light: the glass is lit from behind."""
    k = 3
    W, H = 620 * k, 1240 * k
    im = Image.new("RGB", (W, H), (244, 243, 240))
    d = ImageDraw.Draw(im)
    ink = (22, 22, 26)
    text(d, (44 * k, 58 * k), "7:38", font("SemiBold", 27 * k), ink, -0.01)
    # signal, battery
    for i in range(4):
        h = (8 + i * 5) * k
        d.rounded_rectangle((470 * k + i * 11 * k, 58 * k - h, 470 * k + i * 11 * k + 7 * k, 58 * k), 2 * k, fill=ink if i < 2 else (196, 195, 192))
    d.rounded_rectangle((532 * k, 38 * k, 574 * k, 58 * k), 5 * k, outline=ink, width=2 * k)
    d.rounded_rectangle((536 * k, 42 * k, 552 * k, 54 * k), 2 * k, fill=ink)
    d.rounded_rectangle((28 * k, 88 * k, 592 * k, 144 * k), 28 * k, fill=(228, 227, 223))
    text(d, (310 * k, 126 * k), "yourbusiness.co.nz", font("Regular", 27 * k), (90, 90, 96), -0.01, "ms")
    # the bar that has stopped
    d.rectangle((0, 160 * k, W, 166 * k), fill=(222, 221, 217))
    d.rectangle((0, 160 * k, int(W * 0.23), 166 * k), fill=(70, 70, 78))
    # where the page would be: a picture, a line or two, and nothing in them
    g = (229, 228, 224)
    d.rounded_rectangle((28 * k, 196 * k, 592 * k, 452 * k), 18 * k, fill=g)
    for i, w in enumerate((410, 286)):
        d.rounded_rectangle((28 * k, (484 + i * 42) * k, (28 + w) * k, (508 + i * 42) * k), 12 * k, fill=g)
    # (the spinner turns below that, on clear glass: phone.py)
    text(d, (310 * k, 940 * k), "Still loading", font("Medium", 42 * k), (52, 52, 58), -0.015, "ms")
    im.save(os.path.join(OUT, "phone-old.png"))


def spinner():
    n = 768
    im = Image.new("L", (n, n), 0)
    for i in range(12):
        b = Image.new("L", (n, n), 0)
        d = ImageDraw.Draw(b)
        v = int(255 * (0.13 + 0.87 * (1 - i / 12) ** 1.6))
        d.rounded_rectangle((n / 2 - 27, 40, n / 2 + 27, 230), 27, fill=v)
        b = b.rotate(30 * i, resample=Image.BICUBIC)
        im = Image.composite(b, im, b.point(lambda q: 255 if q > 0 else 0)) if False else Image.fromarray(__import__("numpy").maximum(__import__("numpy").asarray(im), __import__("numpy").asarray(b)))
    im.save(os.path.join(OUT, "spinner.png"))


def seconds():
    """0 to 9, one digit a cell, for the seconds counted on the glass."""
    im = Image.new("L", (10 * 256, 384), 0)
    d = ImageDraw.Draw(im)
    for i in range(10):
        text(d, (i * 256 + 128, 300), str(i), font("SemiBold", 300), 255, 0, "ms")
    im.save(os.path.join(OUT, "seconds.png"))


def plates():
    def plate(name, s, w, h, size, track):
        im = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(im)
        f = font("SemiBold", size)
        text(d, (w / 2, h / 2 + size * 0.364), s, f, 255, track, "ms")
        m = int(h * 0.09)
        d.rounded_rectangle((m, m, w - m, h - m), int(h * 0.08), outline=255, width=max(3, int(h * 0.018)))
        im.save(os.path.join(OUT, name))

    plate("plate-inbox.png", "INBOX", 1400, 340, 215, 0.12)


def badge():
    """0 to 128, on red enamel: every number it shows on the way."""
    n = 256
    cols = 16
    im = Image.new("L", (cols * n, 9 * n), 0)
    d = ImageDraw.Draw(im)
    for i in range(129):
        x, y = (i % cols) * n, (i // cols) * n
        s = str(i)
        size = {1: 170, 2: 150, 3: 122}[len(s)]
        text(d, (x + n / 2, y + n / 2 + size * 0.364), s, font("SemiBold", size), 255, -0.03, "ms")
    im.save(os.path.join(OUT, "badge.png"))


def clock():
    n = 1600
    im = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(im)
    c = n / 2
    for i in range(60):
        a = math.radians(i * 6)
        big = i % 5 == 0
        r0, r1, w = (0.800 if big else 0.855), 0.905, (0.030 if big else 0.011)
        ux, uy = math.sin(a), -math.cos(a)
        px, py = -uy, ux
        pts = [(c + (ux * r + px * s * w / 2) * c, c + (uy * r + py * s * w / 2) * c) for r, s in ((r0, -1), (r1, -1), (r1, 1), (r0, 1))]
        d.polygon(pts, fill=255)
    f = font("SemiBold", 190)
    for i in range(1, 13):
        a = math.radians(i * 30)
        x, y = c + math.sin(a) * c * 0.645, c - math.cos(a) * c * 0.645
        text(d, (x, y + 190 * 0.364), str(i), f, 255, -0.03, "ms")
    im.save(os.path.join(OUT, "clock.png"))


if __name__ == "__main__":
    clock()
    page()
    spinner()
    seconds()
    plates()
    badge()
    print("old prints done")
