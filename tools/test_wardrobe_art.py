"""Quick visual check of the wardrobe episode art assets."""
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from shorts import wardrobe_art as A  # noqa: E402

OUT = Path("tmp/wardrobe_assets")
OUT.mkdir(parents=True, exist_ok=True)


def room(view: A.View, door_angle=0.0, bundle=True, hero=None, ghost=None, mirror=None) -> Image.Image:
    bg = A.world_bg()
    x0, y0 = int(view.x * A.K), int(view.y * A.K)
    x1, y1 = int((view.x + view.w) * A.K), int((view.y + view.h) * A.K)
    img = bg.crop((x0, y0, x1, y1)).resize((A.W, A.H), Image.LANCZOS)
    A.paste_rect_sprite(img, A.ward_body_sprite(), view, 570, 410, 440, 1310)
    if bundle:
        x, y, w, h = A.BUNDLE_RECT
        A.paste_rect_sprite(img, A.bundle_sprite(), view, x, y, w, h)
    if door_angle is not None:
        import math
        w_log = max(6.0, A.DOOR_W * math.cos(math.radians(min(door_angle, 80))))
        if door_angle > 80:
            w_log = 12.0
        A.paste_rect_sprite(img, A.door_left_sprite(), view, A.DOOR_HINGE_X, A.DOOR_TOP, w_log, A.DOOR_H,
                            brightness=1.0 if door_angle < 50 else 0.82)
    if hero:
        pose, cx, fy, hh, kw = hero
        A.paste_sprite(img, A.rohan_sprite(pose, **kw), view, cx, fy, hh)
    if ghost:
        gx, gy, gh, mood = ghost
        A.paste_sprite(img, A.ghost_sprite(mood), view, gx, gy, gh)
    if mirror:
        mx, my, mh, mode, kw = mirror
        mimg = A.make_mirror(int(mh * view.s), mode, **kw)
        A.paste_rect_sprite(img, mimg, view, mx - A.MIRROR_W / 2, my - mh / 2, A.MIRROR_W, mh)
    return img


wide = A.View(0, 0, 1080)
closed = room(wide, door_angle=0.0, bundle=False)
A.paste_rect_sprite(closed, A.rohan_sprite("lying_closed"), wide, 200, 1265, 440, 265)
closed.save(OUT / "t_room_closed.jpg", quality=92)

opened = room(wide, door_angle=96.0, bundle=True, hero=("side", 470, 1745, 900, {"expr": "scared"}), ghost=(360, 1745, 920, "hollow"))
opened.save(OUT / "t_room_open.jpg", quality=92)

# close-up of the open wardrobe with bundle and hero
v_close = A.View(320, 560, 700)
cu = room(v_close, door_angle=96.0, bundle=True, hero=("side", 470, 1745, 900, {"expr": "scared"}))
cu.save(OUT / "t_close_open.jpg", quality=92)

# sprite sheet
tiles = []
def add(img, bg=(40, 46, 66)):
    im = Image.new("RGB", (300, 420), bg)
    im.paste(img, (0, 0), img)
    tiles.append(im)

specs = [
    ("front hold", A.rohan_sprite("front", arms="hold", eyes="wide", mouth="fear")),
    ("front scared", A.rohan_sprite("front", arms="scared", eyes="wide", mouth="fear")),
    ("side", A.rohan_sprite("side", expr="scared")),
    ("walkA", A.rohan_sprite("walkA", expr="scared")),
    ("back", A.rohan_sprite("back")),
    ("sit", A.rohan_sprite("sit")),
]
for name, spr in specs:
    im = Image.new("RGBA", (300, 420), (0, 0, 0, 0))
    im.alpha_composite(spr.resize((202, 420), Image.LANCZOS), (49, 0))
    add(im)

g = A.ghost_sprite("hollow").resize((202, 420), Image.LANCZOS)
im = Image.new("RGBA", (300, 420), (0, 0, 0, 0)); im.alpha_composite(g, (49, 0)); add(im)
g2 = A.ghost_sprite("smile").resize((202, 420), Image.LANCZOS)
im = Image.new("RGBA", (300, 420), (0, 0, 0, 0)); im.alpha_composite(g2, (49, 0)); add(im)

for kw in (
    dict(mode="dull"),
    dict(mode="reflection", ghost=0.0),
    dict(mode="reflection", ghost=0.95, ghost_scale=1.0, cracks=0.6),
    dict(mode="trapped"),
):
    m = A.make_mirror(390, **kw)
    im = Image.new("RGB", (300, 420), (40, 46, 66))
    im.paste(m, ((300 - m.width) // 2, (420 - m.height) // 2), m)
    tiles.append(im)

sheet = Image.new("RGB", (300 * 4, 420 * 3), (20, 22, 30))
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % 4) * 300, (i // 4) * 420))
sheet.save(OUT / "t_sprites.jpg", quality=92)

# contact sheet of the three room renders
room_sheet = Image.new("RGB", (540 * 3, 960), (0, 0, 0))
for i, im in enumerate((closed, opened, cu)):
    room_sheet.paste(im.resize((540, 960), Image.LANCZOS), (i * 540, 0))
room_sheet.save(OUT / "t_rooms.jpg", quality=92)
print("ok")
