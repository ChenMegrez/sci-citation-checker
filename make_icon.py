"""生成 SCI 引用检查工具图标（科研风蓝色主题）"""
from PIL import Image, ImageDraw, ImageFont
import math, os

def make_icon(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size

    # ── 背景圆角矩形（深蓝渐变感，用两层叠加模拟）──
    r = s * 0.18          # 圆角半径
    pad = s * 0.04

    def rounded_rect(draw, x0, y0, x1, y1, radius, fill):
        rx = int(radius)
        draw.rectangle([x0 + rx, y0, x1 - rx, y1], fill=fill)
        draw.rectangle([x0, y0 + rx, x1, y1 - rx], fill=fill)
        draw.ellipse([x0, y0, x0 + 2*rx, y0 + 2*rx], fill=fill)
        draw.ellipse([x1 - 2*rx, y0, x1, y0 + 2*rx], fill=fill)
        draw.ellipse([x0, y1 - 2*rx, x0 + 2*rx, y1], fill=fill)
        draw.ellipse([x1 - 2*rx, y1 - 2*rx, x1, y1], fill=fill)

    # 外层深蓝阴影
    rounded_rect(d, int(pad*1.5), int(pad*1.5+s*0.03), int(s-pad*1.5), int(s-pad*1.5+s*0.03),
                 r, (10, 40, 100, 80))
    # 主背景
    rounded_rect(d, int(pad), int(pad), int(s-pad), int(s-pad), r, (26, 86, 219))
    # 高光层（顶部浅色）
    rounded_rect(d, int(pad), int(pad), int(s-pad), int(s//2), r, (41, 113, 255))

    # ── 文档形状（白色，带折角）──
    dw = s * 0.38          # 文档宽
    dh = s * 0.48          # 文档高
    dx = s * 0.18          # 文档 x 起点
    dy = s * 0.20          # 文档 y 起点
    fold = s * 0.10        # 折角大小

    doc_pts = [
        (dx, dy),
        (dx + dw - fold, dy),
        (dx + dw, dy + fold),
        (dx + dw, dy + dh),
        (dx, dy + dh),
    ]
    d.polygon(doc_pts, fill=(255, 255, 255, 240))
    # 折角三角形（浅蓝）
    fold_pts = [
        (dx + dw - fold, dy),
        (dx + dw, dy + fold),
        (dx + dw - fold, dy + fold),
    ]
    d.polygon(fold_pts, fill=(180, 210, 255, 220))

    # ── 文档内文字横线 ──
    line_color = (26, 86, 219, 180)
    lx0 = dx + s*0.05
    lx1 = dx + dw - s*0.05
    for i in range(4):
        ly = dy + s*0.10 + i * s*0.07
        width = int(s * 0.025) if i == 0 else int(s * 0.018)
        # 第一行短一点（标题感）
        _lx1 = lx0 + (lx1-lx0) * (0.65 if i == 0 else 0.9)
        d.rectangle([int(lx0), int(ly), int(_lx1), int(ly+width)], fill=line_color)

    # ── 右侧放大镜 ──
    cx = s * 0.67   # 放大镜圆心 x
    cy = s * 0.55   # 放大镜圆心 y
    cr = s * 0.17   # 放大镜半径（外圆）
    cw = s * 0.045  # 环宽

    # 放大镜外圆（白色环）
    d.ellipse([cx-cr, cy-cr, cx+cr, cy+cr], fill=(255,255,255,230))
    d.ellipse([cx-cr+cw, cy-cr+cw, cx+cr-cw, cy+cr-cw], fill=(26, 86, 219))

    # 内部 "✓" 或引用符号（用小白色十字/勾）
    # 画一个小对勾
    ck = s * 0.07
    pts_check = [
        (cx - ck*0.5, cy),
        (cx - ck*0.1, cy + ck*0.45),
        (cx + ck*0.55, cy - ck*0.4),
    ]
    for i in range(len(pts_check)-1):
        p1, p2 = pts_check[i], pts_check[i+1]
        d.line([p1, p2], fill=(255,255,255,255), width=int(s*0.035))

    # 放大镜手柄
    ang = math.radians(45)
    hx0 = cx + (cr - cw*0.5) * math.cos(ang)
    hy0 = cy + (cr - cw*0.5) * math.sin(ang)
    hx1 = cx + (cr + s*0.14) * math.cos(ang)
    hy1 = cy + (cr + s*0.14) * math.sin(ang)
    hw = int(s * 0.06)
    d.line([(hx0, hy0), (hx1, hy1)], fill=(255,255,255,230), width=hw)
    # 手柄圆头
    d.ellipse([hx1-hw//2, hy1-hw//2, hx1+hw//2, hy1+hw//2], fill=(255,255,255,230))

    return img


def generate_ico(path):
    sizes = [256, 128, 64, 48, 32, 16]
    frames = [make_icon(s) for s in sizes]
    frames[0].save(
        path,
        format="ICO",
        sizes=[(s, s) for s in sizes],
        append_images=frames[1:],
    )
    print(f"Icon saved: {path}")


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(__file__), "icon.ico")
    generate_ico(out)
