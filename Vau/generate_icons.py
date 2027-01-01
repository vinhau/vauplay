import math
import os
import struct
import zlib

# Pure-Python analytical Signed Distance Field (SDF) icon generator for VauPlay Auto.
# Renders crisp sub-pixel anti-aliased RGBA PNGs across all Android mipmap & drawable densities.


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = clamp((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def sd_segment(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    pax, pay = px - ax, py - ay
    bax, bay = bx - ax, by - ay
    denom = bax * bax + bay * bay
    h = clamp((pax * bax + pay * bay) / denom) if denom > 1e-9 else 0.0
    dx = pax - bax * h
    dy = pay - bay * h
    return math.hypot(dx, dy)


def sd_triangle(
    px: float, py: float,
    x0: float, y0: float,
    x1: float, y1: float,
    x2: float, y2: float,
) -> float:
    e0x, e0y = x1 - x0, y1 - y0
    e1x, e1y = x2 - x1, y2 - y1
    e2x, e2y = x0 - x2, y0 - y2

    v0x, v0y = px - x0, py - y0
    v1x, v1y = px - x1, py - y1
    v2x, v2y = px - x2, py - y2

    h0 = clamp((v0x * e0x + v0y * e0y) / (e0x * e0x + e0y * e0y))
    h1 = clamp((v1x * e1x + v1y * e1y) / (e1x * e1x + e1y * e1y))
    h2 = clamp((v2x * e2x + v2y * e2y) / (e2x * e2x + e2y * e2y))

    pq0x, pq0y = v0x - e0x * h0, v0y - e0y * h0
    pq1x, pq1y = v1x - e1x * h1, v1y - e1y * h1
    pq2x, pq2y = v2x - e2x * h2, v2y - e2y * h2

    s = math.copysign(1.0, e0x * e2y - e0y * e2x)
    d0 = pq0x * pq0x + pq0y * pq0y
    d1 = pq1x * pq1x + pq1y * pq1y
    d2 = pq2x * pq2x + pq2y * pq2y

    c0 = s * (v0x * e0y - v0y * e0x)
    c1 = s * (v1x * e1y - v1y * e1x)
    c2 = s * (v2x * e2y - v2y * e2x)

    min_d = min(d0, d1, d2)
    min_c = min(c0, c1, c2)
    sign = -1.0 if min_c > 0.0 else 1.0
    return math.sqrt(min_d) * sign


def write_png_rgba(path: str, width: int, height: int, rgba: bytearray) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)  # Filter type 0 (None)
        raw.extend(rgba[y * stride : (y + 1) * stride])

    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), 9)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def render_background(size: int) -> bytearray:
    """Deep automotive midnight-to-electric-cyan/cobalt radial-diagonal gradient."""
    buf = bytearray(size * size * 4)
    inv = 1.0 / max(1, size - 1)
    for y in range(size):
        ny = y * inv
        for x in range(size):
            nx = x * inv
            diag = clamp((nx * 0.55 + ny * 0.45))
            # Subtle radial glow centered upper-left
            glow = math.exp(-((nx - 0.28) ** 2 + (ny - 0.24) ** 2) * 3.2)
            # Base automotive dark navy -> rich cobalt -> cyan highlight
            r = int(clamp(lerp(8.0, 14.0, diag) + glow * 16.0, 0.0, 255.0))
            g = int(clamp(lerp(22.0, 88.0, 1.0 - diag * 0.65) + glow * 78.0, 0.0, 255.0))
            b = int(clamp(lerp(52.0, 168.0, 1.0 - diag * 0.45) + glow * 85.0, 0.0, 255.0))
            i = (y * size + x) * 4
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b
            buf[i + 3] = 255
    return buf


def vauplay_sdfs(nx: float, ny: float) -> tuple[float, float]:
    """
    Normalized [0..1]x[0..1] coordinate space (108dp adaptive icon grid; safe zone is [0.22..0.78]).
    Returns (dist_V, dist_Play):
      - Bold geometric 'V' monogram on left-center
      - Interlocked rounded 'Play' triangle emerging on right-center
    """
    # Symmetric 'V' monogram: left top (0.265, 0.335) -> bottom (0.435, 0.680) -> right top (0.605, 0.335)
    d_v1 = sd_segment(nx, ny, 0.265, 0.335, 0.435, 0.680)
    d_v2 = sd_segment(nx, ny, 0.435, 0.680, 0.605, 0.335)
    dist_v = min(d_v1, d_v2) - 0.058  # Rounded capsule stroke radius

    # Rounded Play triangle interlocked on the lower-right flank of the V:
    d_tri = sd_triangle(
        nx, ny,
        0.548, 0.465,
        0.548, 0.685,
        0.748, 0.575,
    ) - 0.032
    return dist_v, d_tri


def render_foreground(size: int) -> bytearray:
    """Adaptive foreground: crisp white V with subtle silver shading + vibrant cyan-emerald Play badge."""
    buf = bytearray(size * size * 4)
    aa = 1.15 / size
    for y in range(size):
        ny = (y + 0.5) / size
        for x in range(size):
            nx = (x + 0.5) / size
            dv, dp = vauplay_sdfs(nx, ny)

            # Cut a clean separation moat around the Play triangle so V and Play interlock sharply
            moat = 0.022
            dv_cut = max(dv, -(dp - moat))

            # Soft drop shadow under both shapes
            sdv, sdp = vauplay_sdfs(nx - 0.008, ny - 0.014)
            sd_union = min(sdv, sdp)
            shadow_a = (1.0 - smoothstep(-0.01, 0.035, sd_union)) * 0.34

            av = 1.0 - smoothstep(-aa, aa, dv_cut)
            ap = 1.0 - smoothstep(-aa, aa, dp)

            # Start with shadow
            out_r, out_g, out_b, out_a = 4.0, 10.0, 24.0, shadow_a

            # Composite white-silver V over shadow
            if av > 0.0:
                shade = clamp(1.0 - (ny - 0.32) * 0.22, 0.86, 1.0)
                vr = 248.0 * shade + 7.0
                vg = 252.0 * shade + 3.0
                vb = 255.0
                new_a = av + out_a * (1.0 - av)
                if new_a > 1e-6:
                    out_r = (vr * av + out_r * out_a * (1.0 - av)) / new_a
                    out_g = (vg * av + out_g * out_a * (1.0 - av)) / new_a
                    out_b = (vb * av + out_b * out_a * (1.0 - av)) / new_a
                out_a = new_a

            # Composite electric cyan -> spring emerald Play triangle on top
            if ap > 0.0:
                t = clamp((nx - 0.52) * 3.4 + (ny - 0.38) * 0.8)
                pr = lerp(0.0, 18.0, t)
                pg = lerp(238.0, 212.0, t)
                pb = lerp(190.0, 255.0, t)
                new_a = ap + out_a * (1.0 - ap)
                if new_a > 1e-6:
                    out_r = (pr * ap + out_r * out_a * (1.0 - ap)) / new_a
                    out_g = (pg * ap + out_g * out_a * (1.0 - ap)) / new_a
                    out_b = (pb * ap + out_b * out_a * (1.0 - ap)) / new_a
                out_a = new_a

            if out_a > 1e-4:
                i = (y * size + x) * 4
                buf[i] = int(clamp(out_r, 0.0, 255.0))
                buf[i + 1] = int(clamp(out_g, 0.0, 255.0))
                buf[i + 2] = int(clamp(out_b, 0.0, 255.0))
                buf[i + 3] = int(clamp(out_a * 255.0, 0.0, 255.0))
    return buf


def render_monochrome(size: int, tight: bool = False) -> bytearray:
    """
    Pure white alpha-only silhouette for Android 13+ monochrome adaptive icon (tight=False)
    and Android status bar notification icon ic_stat_tplay (tight=True).
    """
    buf = bytearray(size * size * 4)
    scale = 1.52 if tight else 1.0
    aa = (1.25 / size) / scale
    for y in range(size):
        ny = ((y + 0.5) / size - 0.505) / scale + 0.505
        for x in range(size):
            nx = ((x + 0.5) / size - 0.515) / scale + 0.515
            dv, dp = vauplay_sdfs(nx, ny)
            moat = 0.026
            dv_cut = max(dv, -(dp - moat))
            d = min(dv_cut, dp)
            a = 1.0 - smoothstep(-aa, aa, d)
            if a > 1e-4:
                i = (y * size + x) * 4
                buf[i] = 255
                buf[i + 1] = 255
                buf[i + 2] = 255
                buf[i + 3] = int(clamp(a * 255.0, 0.0, 255.0))
    return buf


def render_composite_preview(size: int) -> bytearray:
    """Rounded-squircle composite preview combining background + foreground for README/inspection."""
    bg = render_background(size)
    fg = render_foreground(size)
    out = bytearray(size * size * 4)
    aa = 1.5 / size
    for y in range(size):
        ny = (y + 0.5) / size - 0.5
        for x in range(size):
            nx = (x + 0.5) / size - 0.5
            # Rounded squircle mask (half-size 0.46, corner radius 0.11)
            qx = abs(nx) - (0.46 - 0.11)
            qy = abs(ny) - (0.46 - 0.11)
            d_box = math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - 0.11
            mask = 1.0 - smoothstep(-aa, aa, d_box)
            if mask <= 1e-4:
                continue
            i = (y * size + x) * 4
            fa = fg[i + 3] / 255.0
            r = fg[i] * fa + bg[i] * (1.0 - fa)
            g = fg[i + 1] * fa + bg[i + 1] * (1.0 - fa)
            b = fg[i + 2] * fa + bg[i + 2] * (1.0 - fa)
            out[i] = int(clamp(r, 0.0, 255.0))
            out[i + 1] = int(clamp(g, 0.0, 255.0))
            out[i + 2] = int(clamp(b, 0.0, 255.0))
            out[i + 3] = int(clamp(mask * 255.0, 0.0, 255.0))
    return out


def generate_all_icons(res_dir: str, preview_dir: str | None = None) -> list[str]:
    written = []
    mipmap_sizes = {
        "mdpi": 108,
        "hdpi": 162,
        "xhdpi": 216,
        "xxhdpi": 324,
        "xxxhdpi": 432,
    }
    stat_sizes = {
        "mdpi": 24,
        "hdpi": 36,
        "xhdpi": 48,
        "xxhdpi": 72,
        "xxxhdpi": 96,
    }

    for density, px in mipmap_sizes.items():
        mdir = os.path.join(res_dir, f"mipmap-{density}")
        p_bg = os.path.join(mdir, "ic_launcher_background_logo.png")
        p_fg = os.path.join(mdir, "ic_launcher_foreground_logo.png")
        p_mo = os.path.join(mdir, "ic_launcher_monochrome_logo.png")
        write_png_rgba(p_bg, px, px, render_background(px))
        write_png_rgba(p_fg, px, px, render_foreground(px))
        write_png_rgba(p_mo, px, px, render_monochrome(px, tight=False))
        written.extend([p_bg, p_fg, p_mo])

    for density, px in stat_sizes.items():
        ddir = os.path.join(res_dir, f"drawable-{density}")
        p_st = os.path.join(ddir, "ic_stat_tplay.png")
        write_png_rgba(p_st, px, px, render_monochrome(px, tight=True))
        written.append(p_st)

    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        prev = os.path.join(preview_dir, "vauplay_icon_preview.png")
        write_png_rgba(prev, 320, 320, render_composite_preview(320))
        written.append(prev)

    return written


if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    out_assets = os.path.join(base, "assets_generated")
    files = generate_all_icons(out_assets, out_assets)
    print(f"Generated {len(files)} VauPlay icon PNGs in {out_assets}")
