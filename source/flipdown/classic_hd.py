#!/usr/bin/env python3
"""Procedural high-DPI (2x xxxhdpi) artwork generator for the Classic HTC (Desire) flip clock.

Replaces the upscaled 2010 hdpi Desire HD assets with crisp supersampled WebP renders:
  - digits 0-9: 588x864 (2x of 294x432), preserving exact solid-core bounds & hinge alignment
    while compensating for the classic layout's scaleX=1.26 / scaleY=1.12
  - card halves: 1280x588 (2x of 640x294)
  - top / bottom stacked card strips: 1312x188 / 1312x240 (2x of 656x94 / 656x120)
  - dark smoky glass base panel: 1356x816 (dithered float32 gradient, zero OLED banding)
  - AM / PM badges: 192x108 (2x of 96x54)

Can be imported by build_classic.py (--hd) or run standalone to patch an existing release APK:

    python3 source/flipdown/classic_hd.py <input.apk> <output_unaligned.apk> \\
        [--hide-widget-label] [--font <path.ttf>] [--preview <preview.png>]
"""
from __future__ import annotations

import argparse
import io
import os
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.normpath(os.path.join(HERE, "..", "tools"))

DIGIT_SLOT = "res/drawable-xxxhdpi-v4/weather_clock_default_{}_light.webp"
FACE_TOP_PATH = "res/drawable-xxxhdpi-v4/clock_a_half_hour_day.webp"
FACE_BOT_PATH = "res/drawable-xxxhdpi-v4/clock_a_half_hour_night.webp"
PANEL_PATH = "res/drawable-xxxhdpi-v4/clock_a_half_minute_day.webp"
STACK_TOP_PATH = "res/drawable-xxxhdpi-v4/clock_a_half_minute_night.webp"
STACK_BOT_PATH = "res/drawable-xxxhdpi-v4/clock_a_half_second_day.webp"
AM_PATH = "res/drawable-xxxhdpi-v4/clock_a_half_second_night.webp"
PM_PATH = "res/drawable-xxxhdpi-v4/clock_a_small_hour_day.webp"

# Hinge ratio matching build_layouts.py: (422 - 283) / (571 - 283)
HINGE_RATIO = (422 - 283) / (571 - 283)

FONT_CANDIDATES_REGULAR = (
    # Linux
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/Roboto-Regular.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
    # macOS
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
    # Windows
    r"C:\Windows\Fonts\arial.ttf",
)

FONT_CANDIDATES_BOLD = (
    # Linux
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/Roboto-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    # macOS
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    # Windows
    r"C:\Windows\Fonts\arialbd.ttf",
)

LABEL_RECEIVERS = (
    "com.htc.widget.weatherclock.WeatherClock4x2",
    "com.htc.widget.weatherclock.WeatherClock3x2",
)
STRIP_SIGN_FILES = ("META-INF/MANIFEST.MF",)
STRIP_SIGN_EXTS = (".SF", ".RSA", ".DSA", ".EC")


def find_font(bold: bool = False, override: str | None = None) -> str:
    """Resolve a usable grotesque/sans-serif TrueType font across Linux, macOS, and Windows."""
    if override:
        if not os.path.isfile(override):
            raise FileNotFoundError(f"Font file not found: {override}")
        return override
    candidates = FONT_CANDIDATES_BOLD if bold else FONT_CANDIDATES_REGULAR
    for path in candidates:
        if os.path.isfile(path):
            return path
    raise FileNotFoundError(
        "No supported sans-serif TTF font found automatically. Pass --font <path/to/font.ttf>."
    )


def encode_webp_lossless(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="WEBP", lossless=True, quality=100, method=4)
    return buf.getvalue()


def interp_stops(t: np.ndarray, stops: list[tuple[float, tuple[int, int, int]]]) -> np.ndarray:
    """Linearly interpolate RGB color stops across an array t in [0, 1]."""
    ts = np.array([s[0] for s in stops], dtype=np.float32)
    cs = np.array([s[1] for s in stops], dtype=np.float32)
    t_clamped = np.clip(t, 0.0, 1.0)
    out = np.empty(t_clamped.shape + (3,), dtype=np.float32)
    for ch in range(3):
        out[..., ch] = np.interp(t_clamped, ts, cs[:, ch])
    return out


def render_digit(digit: int, orig_img: Image.Image, font_path: str | None = None) -> Image.Image:
    """Render a crisp 588x864 (2x xxxhdpi) HTC Desire glossy flip-clock digit."""
    ow, oh = orig_img.size  # typically 294 x 432
    tw, th = ow * 2, oh * 2  # 588 x 864

    # Measure the true solid core (alpha > 175) instead of the upscaled hdpi halo
    orig_alpha = np.array(orig_img.convert("RGBA"))[..., 3]
    ys, xs = np.where(orig_alpha > 175)
    ox0, oy0 = float(xs.min()) * 2.0, float(ys.min()) * 2.0
    ox1, oy1 = float(xs.max() + 1) * 2.0, float(ys.max() + 1) * 2.0
    cx = (ox0 + ox1) * 0.5
    cy = (oy0 + oy1) * 0.5

    # Tuned for classic layout's scaleX=1.26 / scaleY=1.12 (tested on 560 dpi OnePlus 15R)
    target_w = max(1, round((ox1 - ox0) * 1.05))
    target_h = max(1, round((oy1 - oy0) * 1.01))
    tx0 = round(cx - target_w * 0.5)
    ty0 = round(cy - target_h * 0.5)
    ty1 = ty0 + target_h

    # 4x supersampled glyph mask from TrueType font
    resolved_font = find_font(bold=False, override=font_path)
    ss_font_size = 1600
    stroke_w = 10
    font = ImageFont.truetype(resolved_font, ss_font_size)
    text = str(digit)
    bbox = font.getbbox(text, stroke_width=stroke_w)
    pad = 40
    gw = bbox[2] - bbox[0] + pad * 2
    gh = bbox[3] - bbox[1] + pad * 2
    mask_ss = Image.new("L", (gw, gh), 0)
    draw = ImageDraw.Draw(mask_ss)
    draw.text(
        (pad - bbox[0], pad - bbox[1]),
        text,
        fill=255,
        font=font,
        stroke_width=stroke_w,
        stroke_fill=255,
    )
    tight = mask_ss.getbbox()
    glyph = mask_ss.crop(tight).resize((target_w, target_h), Image.Resampling.LANCZOS)

    canvas_a = Image.new("L", (tw, th), 0)
    canvas_a.paste(glyph, (tx0, ty0))
    alpha = np.array(canvas_a, dtype=np.float32)

    hinge_y = round(th * HINGE_RATIO)
    y_coords = np.arange(th, dtype=np.float32)[:, None]

    # Top half glossy charcoal gradient
    t_top = (y_coords - ty0) / max(1.0, float(hinge_y - ty0))
    rgb_top = interp_stops(
        t_top,
        [
            (0.00, (148, 148, 150)),
            (0.32, (74, 74, 76)),
            (0.72, (16, 16, 18)),
            (1.00, (2, 2, 2)),
        ],
    )

    # Bottom half: specular metallic shelf below hinge -> deep charcoal bottom
    t_bot = (y_coords - hinge_y) / max(1.0, float(ty1 - hinge_y))
    rgb_bot = interp_stops(
        t_bot,
        [
            (0.00, (26, 26, 26)),
            (0.028, (152, 154, 156)),
            (0.14, (108, 108, 110)),
            (0.40, (54, 54, 56)),
            (0.76, (18, 18, 20)),
            (1.00, (5, 5, 5)),
        ],
    )

    rgb = np.where(y_coords[..., None] < hinge_y, rgb_top, rgb_bot)
    rgb_full = np.broadcast_to(rgb, (th, tw, 3)).copy()

    # Subtle 3px hinge split line
    h0 = max(0, hinge_y - 2)
    h1 = min(th, hinge_y + 1)
    rgb_full[h0:h1, :, :] *= 0.25

    out = np.empty((th, tw, 4), dtype=np.uint8)
    out[..., :3] = np.clip(rgb_full, 0, 255).astype(np.uint8)
    out[..., 3] = np.clip(alpha, 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def render_card_top() -> Image.Image:
    """Render 1280x588 (2x of 640x294) upper white flip-card half at 2x supersampling."""
    w, h = 1280, 588
    ss = 2
    sw, sh = w * ss, h * ss
    mx = 10 * ss
    my = 0
    r = 46 * ss
    hinge_h = 12 * ss

    mask = Image.new("L", (sw, sh), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([mx, my, sw - mx - 1, sh + r], radius=r, fill=255)
    md.rectangle([0, sh, sw, sh + r], fill=0)

    ys = np.arange(sh, dtype=np.float32)[:, None]
    t = np.clip((ys - my) / max(1.0, float(sh - hinge_h - my)), 0.0, 1.0)
    rgb = interp_stops(
        t,
        [
            (0.00, (254, 254, 254)),
            (0.55, (248, 248, 248)),
            (0.86, (235, 235, 237)),
            (1.00, (224, 224, 227)),
        ],
    )
    arr = np.empty((sh, sw, 4), dtype=np.uint8)
    arr[..., :3] = np.clip(np.broadcast_to(rgb, (sh, sw, 3)), 0, 255).astype(np.uint8)
    arr[..., 3] = 255

    face = Image.fromarray(arr, mode="RGBA")
    shadow_mask = mask.filter(ImageFilter.GaussianBlur(radius=4 * ss))
    shadow = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    shadow.putalpha(shadow_mask.point(lambda a: int(a * 0.28)))

    out = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    out.alpha_composite(shadow)

    face_clipped = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    face_clipped.paste(face, (0, 0), mask)

    bd = ImageDraw.Draw(face_clipped)
    bd.rounded_rectangle(
        [mx, my, sw - mx - 1, sh + r],
        radius=r,
        outline=(205, 205, 208, 255),
        width=2 * ss,
    )
    bd.rounded_rectangle(
        [mx + 2 * ss, my + 2 * ss, sw - mx - 1 - 2 * ss, sh + r],
        radius=max(1, r - 2 * ss),
        outline=(255, 255, 255, 230),
        width=2 * ss,
    )

    hinge_layer = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    hy0 = sh - hinge_h
    h_ys = np.arange(hinge_h, dtype=np.float32)[:, None]
    ht = h_ys / max(1.0, float(hinge_h - 1))
    hrgb = interp_stops(
        ht,
        [
            (0.00, (152, 152, 155)),
            (0.25, (124, 124, 126)),
            (0.80, (108, 108, 110)),
            (1.00, (86, 86, 88)),
        ],
    )
    harr = np.empty((hinge_h, sw, 4), dtype=np.uint8)
    harr[..., :3] = np.clip(np.broadcast_to(hrgb, (hinge_h, sw, 3)), 0, 255).astype(np.uint8)
    harr[..., 3] = 255
    hinge_layer.paste(Image.fromarray(harr, mode="RGBA"), (0, hy0))

    hinge_clipped = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    hinge_clipped.paste(hinge_layer, (0, 0), mask)

    out.alpha_composite(face_clipped)
    out.alpha_composite(hinge_clipped)
    return out.resize((w, h), Image.Resampling.LANCZOS)


def render_card_bot() -> Image.Image:
    """Render 1280x588 (2x of 640x294) lower white flip-card half at 2x supersampling."""
    w, h = 1280, 588
    ss = 2
    sw, sh = w * ss, h * ss
    mx = 10 * ss
    my_bot = 0
    r = 46 * ss

    mask = Image.new("L", (sw, sh), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([mx, -r, sw - mx - 1, sh - my_bot - 1], radius=r, fill=255)
    md.rectangle([0, -r, sw, 0], fill=0)

    ys = np.arange(sh, dtype=np.float32)[:, None]
    t = np.clip(ys / max(1.0, float(sh - my_bot)), 0.0, 1.0)
    rgb = interp_stops(
        t,
        [
            (0.00, (242, 242, 244)),
            (0.02, (254, 254, 254)),
            (0.45, (248, 248, 249)),
            (0.78, (232, 232, 235)),
            (1.00, (216, 216, 220)),
        ],
    )
    arr = np.empty((sh, sw, 4), dtype=np.uint8)
    arr[..., :3] = np.clip(np.broadcast_to(rgb, (sh, sw, 3)), 0, 255).astype(np.uint8)
    arr[..., 3] = 255
    face = Image.fromarray(arr, mode="RGBA")

    shadow_mask = mask.filter(ImageFilter.GaussianBlur(radius=4 * ss))
    shadow = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    shadow.putalpha(shadow_mask.point(lambda a: int(a * 0.28)))

    out = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    out.alpha_composite(shadow)

    face_clipped = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    face_clipped.paste(face, (0, 0), mask)

    bd = ImageDraw.Draw(face_clipped)
    bd.rounded_rectangle(
        [mx, -r, sw - mx - 1, sh - my_bot - 1],
        radius=r,
        outline=(170, 170, 174, 255),
        width=2 * ss,
    )
    bd.rounded_rectangle(
        [mx + 2 * ss, -r, sw - mx - 1 - 2 * ss, sh - my_bot - 1 - 2 * ss],
        radius=max(1, r - 2 * ss),
        outline=(238, 238, 240, 210),
        width=2 * ss,
    )

    out.alpha_composite(face_clipped)
    return out.resize((w, h), Image.Resampling.LANCZOS)


def render_stack_top() -> Image.Image:
    """Render 1312x188 (2x of 656x94) top stacked card pages strip."""
    w, h = 1312, 188
    ss = 2
    sw, sh = w * ss, h * ss
    cx0, cx1 = 26 * ss, (w - 26) * ss
    r = 46 * ss

    out = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))

    sh_mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(sh_mask).rounded_rectangle(
        [cx0 - 2 * ss, 56 * ss, cx1 + 2 * ss, sh + r], radius=r, fill=255
    )
    sh_mask = sh_mask.filter(ImageFilter.GaussianBlur(radius=18 * ss))
    sh_layer = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    sh_layer.putalpha(sh_mask.point(lambda a: int(a * 0.45)))
    out.alpha_composite(sh_layer)

    sheets = (
        (66 * ss, 2 * ss, (218, 218, 220, 255), (146, 146, 150, 255)),
        (80 * ss, 1 * ss, (236, 236, 238, 255), (168, 168, 172, 255)),
        (94 * ss, 0, (251, 251, 252, 255), (188, 188, 192, 255)),
    )
    for y_top, x_in, fill_c, out_c in sheets:
        layer = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rounded_rectangle(
            [cx0 + x_in, y_top, cx1 - x_in - 1, sh + r],
            radius=max(1, r - x_in),
            fill=fill_c,
            outline=out_c,
            width=2 * ss,
        )
        out.alpha_composite(layer)

    top_fade = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    td = ImageDraw.Draw(top_fade)
    td.rounded_rectangle(
        [cx0, 108 * ss, cx1 - 1, sh + r],
        radius=r,
        fill=(254, 254, 254, 255),
        outline=(205, 205, 208, 255),
        width=2 * ss,
    )
    out.alpha_composite(top_fade)
    return out.resize((w, h), Image.Resampling.LANCZOS)


def render_stack_bot() -> Image.Image:
    """Render 1312x240 (2x of 656x120) bottom stacked card pages strip."""
    w, h = 1312, 240
    ss = 2
    sw, sh = w * ss, h * ss
    cx0, cx1 = 26 * ss, (w - 26) * ss
    r = 46 * ss

    out = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))

    sh_mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(sh_mask).rounded_rectangle(
        [cx0 + 6 * ss, -r, cx1 - 6 * ss, 150 * ss], radius=r, fill=255
    )
    sh_mask = sh_mask.filter(ImageFilter.GaussianBlur(radius=24 * ss))
    sh_layer = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    sh_layer.putalpha(sh_mask.point(lambda a: int(a * 0.58)))
    out.alpha_composite(sh_layer)

    sheets = (
        (132 * ss, 4 * ss, (176, 176, 180, 255), (116, 116, 120, 255)),
        (114 * ss, 2 * ss, (210, 210, 214, 255), (138, 138, 142, 255)),
        (96 * ss, 0, (238, 238, 240, 255), (158, 158, 162, 255)),
    )
    for y_bot, x_in, fill_c, out_c in sheets:
        layer = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rounded_rectangle(
            [cx0 + x_in, -r, cx1 - x_in - 1, y_bot],
            radius=max(1, r - x_in),
            fill=fill_c,
            outline=out_c,
            width=2 * ss,
        )
        out.alpha_composite(layer)

    strip = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(strip)
    d.rounded_rectangle(
        [cx0, -r, cx1 - 1, 76 * ss],
        radius=r,
        fill=(216, 216, 220, 255),
        outline=(164, 164, 168, 255),
        width=2 * ss,
    )
    out.alpha_composite(strip)
    return out.resize((w, h), Image.Resampling.LANCZOS)


def render_glass_panel() -> Image.Image:
    """Render clean band-free 1356x816 HTC Sense dark glossy glass base panel."""
    w, h = 1356, 816
    r = 44.0

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    hx = w * 0.5 - 2.0
    hy = h * 0.5 - 2.0
    qx = np.abs(xx - (w - 1) * 0.5) - (hx - r)
    qy = np.abs(yy - (h - 1) * 0.5) - (hy - r)
    dist = np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0)) + np.minimum(np.maximum(qx, qy), 0.0) - r
    shape_alpha = np.clip(0.5 - dist, 0.0, 1.0)

    t = yy / float(h - 1)
    base_rgb = interp_stops(
        t,
        [
            (0.00, (56, 56, 58)),
            (0.47, (24, 24, 26)),
            (0.50, (14, 14, 16)),
            (0.75, (28, 28, 30)),
            (1.00, (42, 42, 45)),
        ],
    )

    gx = (xx - w * 0.5) / (w * 0.42)
    gy = (yy - h * 0.96) / (h * 0.52)
    glow = np.exp(-(gx * gx + gy * gy)) * 28.0
    base_rgb += glow[..., None]

    curve_y = h * 0.472 - ((xx - w * 0.5) / (w * 0.5)) ** 2 * 10.0
    gloss_mask = np.clip((curve_y - yy) / 2.5, 0.0, 1.0)
    gloss_t = np.clip(yy / (h * 0.472), 0.0, 1.0)
    gloss_strength = (0.40 * (1.0 - gloss_t) + 0.14 * gloss_t) * gloss_mask
    base_rgb = base_rgb * (1.0 - gloss_strength[..., None]) + 255.0 * gloss_strength[..., None]

    body_a = (0.72 + 0.06 * gloss_mask) * shape_alpha

    border_band = np.clip(1.0 - np.abs(dist + 1.0) / 1.35, 0.0, 1.0)
    border_strength = (0.58 * (1.0 - t) + 0.22 * t) * border_band * shape_alpha
    base_rgb = base_rgb * (1.0 - border_strength[..., None]) + 255.0 * border_strength[..., None]
    final_a = np.maximum(body_a, border_strength)

    # Tiny triangular dither to eliminate 8-bit OLED gradient banding
    rng = np.random.default_rng(42)
    dither = (rng.random(base_rgb.shape, dtype=np.float32) - 0.5) * 0.8
    base_rgb = np.clip(base_rgb + dither, 0.0, 255.0)

    out = np.empty((h, w, 4), dtype=np.uint8)
    out[..., :3] = base_rgb.astype(np.uint8)
    out[..., 3] = np.clip(final_a * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def render_ampm(label: str, font_path: str | None = None) -> Image.Image:
    """Render crisp 192x108 (2x of 96x54) AM / PM badge."""
    w, h = 192, 108
    ss = 4
    sw, sh = w * ss, h * ss
    resolved_font = find_font(bold=True, override=font_path)
    font = ImageFont.truetype(resolved_font, 74 * ss)
    bbox = font.getbbox(label)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    x = (sw - tw) // 2 - bbox[0]
    y = (sh - th) // 2 - bbox[1]
    draw.text((x, y), label, fill=(44, 44, 48, 255), font=font)
    return img.resize((w, h), Image.Resampling.LANCZOS)


def patch_manifest_labels(manifest_bytes: bytes) -> bytes:
    """Replace android:label with a zero-width space on WeatherClock4x2 and WeatherClock3x2."""
    sys.path.insert(0, TOOLS_DIR)
    from axml import Axml  # noqa: E402

    a = Axml(manifest_bytes)
    vi = a.pool.index("\u200b")
    for receiver_name in LABEL_RECEIVERS:
        nodes = a.find("receiver", name=receiver_name)
        if not nodes:
            raise RuntimeError(f"Receiver not found in AndroidManifest.xml: {receiver_name}")
        found_label = False
        for at in a.nodes[nodes[0]].attrs:
            if a.s(at[1]) == "label":
                at[2], at[5], at[6] = vi, 0x03, vi
                found_label = True
                break
        if not found_label:
            raise RuntimeError(f"android:label not found on receiver: {receiver_name}")
    print("Patched android:label -> ZWSP on:", ", ".join(LABEL_RECEIVERS))
    return a.build()


def render_preview(
    preview_path: str,
    panel: Image.Image,
    stack_top: Image.Image,
    stack_bot: Image.Image,
    face_top: Image.Image,
    face_bot: Image.Image,
    digits: dict[int, Image.Image],
) -> None:
    """Render a composite mockup simulating the classic layout's scaleX=1.26 / scaleY=1.12."""
    cw, ch = 1272, 920
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    tx, ty = xx / cw, yy / ch
    bg = np.empty((ch, cw, 3), dtype=np.float32)
    bg[..., 0] = 20 + 95 * np.exp(-((tx - 0.92) ** 2 + (ty - 0.12) ** 2) * 5.0)
    bg[..., 1] = 28 + 30 * (1.0 - ty)
    bg[..., 2] = 34 + 28 * ty
    canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    panel_r = panel.resize((1124, 620), Image.Resampling.LANCZOS)
    canvas.alpha_composite(panel_r, (74, 210))

    card_w = 456
    st_h = round(card_w * stack_top.height / stack_top.width)
    sb_h = round(card_w * stack_bot.height / stack_bot.width)
    face_w = round(card_w * 640 / 656)
    face_h = round(face_w * face_top.height / face_top.width)
    fx_off = (card_w - face_w) // 2

    st_r = stack_top.resize((card_w, st_h), Image.Resampling.LANCZOS)
    sb_r = stack_bot.resize((card_w, sb_h), Image.Resampling.LANCZOS)
    ft_r = face_top.resize((face_w, face_h), Image.Resampling.LANCZOS)
    fb_r = face_bot.resize((face_w, face_h), Image.Resampling.LANCZOS)

    base_h = round(face_h * 1.48)
    base_w = round(base_h * 294 / 432)
    digit_w = round(base_w * 1.26)
    digit_h = round(base_h * 1.12)

    for cx, pair in ((146, (1, 0)), (670, (1, 2))):
        cy = 104
        canvas.alpha_composite(st_r, (cx, cy))
        y_face = cy + st_h - 14
        canvas.alpha_composite(ft_r, (cx + fx_off, y_face))
        canvas.alpha_composite(fb_r, (cx + fx_off, y_face + face_h))
        canvas.alpha_composite(sb_r, (cx, y_face + face_h * 2 - 22))

        hinge_canvas_y = y_face + face_h
        d_top_y = hinge_canvas_y - round(digit_h * HINGE_RATIO)
        slot_step = base_w - 6
        pair_span = slot_step + base_w
        start_slot_x = cx + (card_w - pair_span) // 2
        for idx, val in enumerate(pair):
            slot_cx = start_slot_x + idx * slot_step + base_w * 0.5
            d_img = digits[val].resize((digit_w, digit_h), Image.Resampling.LANCZOS)
            canvas.alpha_composite(d_img, (round(slot_cx - digit_w * 0.5), d_top_y))

    canvas.convert("RGB").save(preview_path, format="PNG")
    print("Saved HD preview:", preview_path)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Patch a release HTC Weather Flip Clock APK with HD Classic Desire artwork."
    )
    parser.add_argument("input_apk")
    parser.add_argument("output_apk")
    parser.add_argument(
        "--hide-widget-label",
        action="store_true",
        help="Replace android:label with ZWSP on WeatherClock4x2 and WeatherClock3x2 (ColorOS/OxygenOS).",
    )
    parser.add_argument(
        "--font",
        default=None,
        help="Optional path to a sans-serif TTF font used for rendering digits (and AM/PM).",
    )
    parser.add_argument(
        "--preview",
        default=None,
        help="Optional path to write a composite PNG preview of the rendered artwork.",
    )
    args = parser.parse_args()

    replacements: dict[str, bytes] = {}
    digits_imgs: dict[int, Image.Image] = {}

    with zipfile.ZipFile(args.input_apk, "r") as zin:
        if args.hide_widget_label:
            replacements["AndroidManifest.xml"] = patch_manifest_labels(zin.read("AndroidManifest.xml"))

        for d in range(10):
            path = DIGIT_SLOT.format(d)
            orig = Image.open(io.BytesIO(zin.read(path))).convert("RGBA")
            rendered = render_digit(d, orig, font_path=args.font)
            digits_imgs[d] = rendered
            replacements[path] = encode_webp_lossless(rendered)

        face_top = render_card_top()
        face_bot = render_card_bot()
        stack_top = render_stack_top()
        stack_bot = render_stack_bot()
        panel = render_glass_panel()
        am_img = render_ampm("AM", font_path=args.font)
        pm_img = render_ampm("PM", font_path=args.font)

        replacements[FACE_TOP_PATH] = encode_webp_lossless(face_top)
        replacements[FACE_BOT_PATH] = encode_webp_lossless(face_bot)
        replacements[STACK_TOP_PATH] = encode_webp_lossless(stack_top)
        replacements[STACK_BOT_PATH] = encode_webp_lossless(stack_bot)
        replacements[PANEL_PATH] = encode_webp_lossless(panel)
        replacements[AM_PATH] = encode_webp_lossless(am_img)
        replacements[PM_PATH] = encode_webp_lossless(pm_img)

        if args.preview:
            render_preview(args.preview, panel, stack_top, stack_bot, face_top, face_bot, digits_imgs)

        skipped = 0
        with zipfile.ZipFile(args.output_apk, "w") as zout:
            for item in zin.infolist():
                name = item.filename
                upper = name.upper()
                if upper in STRIP_SIGN_FILES or (
                    upper.startswith("META-INF/") and upper.endswith(STRIP_SIGN_EXTS)
                ):
                    skipped += 1
                    continue

                info = zipfile.ZipInfo(filename=name, date_time=item.date_time)
                info.compress_type = item.compress_type
                info.external_attr = item.external_attr
                info.create_system = item.create_system

                data = replacements[name] if name in replacements else zin.read(name)
                zout.writestr(info, data)

    print(f"Replaced {len(replacements)} entries, stripped {skipped} signature files.")
    print("Wrote unaligned APK:", args.output_apk)


if __name__ == "__main__":
    main()
