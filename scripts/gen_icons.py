"""从根目录 logo_with_text.png 生成 fnOS 应用图标。

布局：图形（立方体）在上、文字（Qdrant）在下，铺于圆角矩形白色底板上，
符合官方图标要求（圆角矩形风格主体、不直角满铺、sRGB、正方形）。

用法: py scripts/gen_icons.py
生成: fpk/ICON.PNG (64x64), fpk/ICON_256.PNG (256x256),
      fpk/app/ui/images/icon_64.png, fpk/app/ui/images/icon_256.png
"""

import pathlib

from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "logo_with_text.png"
TARGETS = [
    (ROOT / "fpk" / "ICON.PNG", 64),
    (ROOT / "fpk" / "ICON_256.PNG", 256),
    (ROOT / "fpk" / "app" / "ui" / "images" / "icon_64.png", 64),
    (ROOT / "fpk" / "app" / "ui" / "images" / "icon_256.png", 256),
]

MASTER = 512          # 主画布尺寸
CORNER_RADIUS = 110   # 圆角半径（约 22%，接近系统图标圆角观感）
BG_COLOR = (255, 255, 255, 255)


def split_logo(logo):
    """按列透明度把横向 logo 切分为 (图形, 文字) 两个 RGBA 图块。

    在图像中段寻找最宽的整列透明间隙，间隙左侧为图形、右侧为文字。
    """
    alpha = logo.split()[3]
    width = logo.width
    columns = [alpha.crop((x, 0, x + 1, logo.height)).getbbox() is not None
               for x in range(width)]

    # 找最长的连续透明列区间（限定在中间 15%~85% 区域，避免把两端留白当间隙）
    best_start, best_len = -1, 0
    run_start, run_len = -1, 0
    for x in range(int(width * 0.15), int(width * 0.85)):
        if not columns[x]:
            if run_start < 0:
                run_start = x
            run_len += 1
            if run_len > best_len:
                best_start, best_len = run_start, run_len
        else:
            run_start, run_len = -1, 0

    if best_start < 0:
        raise SystemExit("未能识别 logo 中的图形与文字分隔位置")

    logo_bbox = logo.getbbox()
    logo = logo.crop(logo_bbox)  # 先裁掉整体留白再切分
    offset = logo_bbox[0]
    split = best_start - offset
    icon_part = logo.crop((0, 0, split, logo.height))
    text_part = logo.crop((split, 0, logo.width, logo.height))

    icon_part = icon_part.crop(icon_part.getbbox())
    text_part = text_part.crop(text_part.getbbox())
    if icon_part is None or not icon_part.getbbox():
        raise SystemExit("图形部分为空")
    if text_part is None or not text_part.getbbox():
        raise SystemExit("文字部分为空")
    return icon_part, text_part


def compose(icon_part, text_part):
    """绘制主画布：圆角底板 + 图形居中在上 + 文字居中在下。"""
    canvas = Image.new("RGBA", (MASTER, MASTER), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        (0, 0, MASTER - 1, MASTER - 1), radius=CORNER_RADIUS, fill=BG_COLOR
    )

    inner = MASTER * 0.82  # 底板内留白边距
    # 图形占上部约 52% 高度
    icon_h = int(MASTER * 0.52)
    icon_w = int(icon_part.width * icon_h / icon_part.height)
    if icon_w > inner:
        icon_w = int(inner)
        icon_h = int(icon_part.height * icon_w / icon_part.width)
    icon_img = icon_part.resize((icon_w, icon_h), Image.LANCZOS)

    # 文字宽度不超过底板内宽
    text_w = int(inner)
    text_h = int(text_part.height * text_w / text_part.width)
    if text_h > MASTER * 0.15:
        text_h = int(MASTER * 0.15)
        text_w = int(text_part.width * text_h / text_part.height)
    text_img = text_part.resize((text_w, text_h), Image.LANCZOS)

    total_h = icon_h + text_h
    top = (MASTER - total_h) // 3  # 略偏上，视觉更稳
    canvas.alpha_composite(icon_img, ((MASTER - icon_w) // 2, top))
    canvas.alpha_composite(
        text_img, ((MASTER - text_w) // 2, top + icon_h + int(text_h * 0.35))
    )
    return canvas


def main():
    logo = Image.open(LOGO_PATH).convert("RGBA")
    icon_part, text_part = split_logo(logo)
    master = compose(icon_part, text_part)

    for path, size in TARGETS:
        path.parent.mkdir(parents=True, exist_ok=True)
        master.resize((size, size), Image.LANCZOS).save(path, "PNG")
        print(f"已生成 {path} ({size}x{size})")


if __name__ == "__main__":
    main()
