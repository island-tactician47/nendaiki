"""年代記：国の絵を Blender で描く。段階は3つの軸（各 0〜3）で別々に変わる：
    --t 街（交易）   街が大きく・高く・にぎやかに（家の数、2〜3階建て、市場、船着き場、城外の町）
    --f 田畑（農業） 田畑が増える（区画、納屋、干し草、果樹園、2つ目の風車）
    --w 城壁（軍事） 城壁と城門が立派になる（全周、高さ・胸壁、塔、城門の館、堀と跳ね橋）
    城の大きさは3つの平均（総合）：c = round((t+f+w)/3)。--c で上書きもできる。
    (0,0,0) が最小構成：城（ノイシュバンシュタイン風）・奥の城壁・町・大聖堂・畑。

工場地帯シミュの Blender の仕組み（scene.py・bl_common.py・parts.py）をそのまま使う：
同じ Blender 4.2.3、同じアイソメ（正投影）のカメラと光、同じ材質（汚れ・凹凸つき）、同じ縮尺（1単位≒15m）。
工場地帯シミュの場所は、既定では ../../../工場地帯シミュ/tools/blender（環境変数 FACTORY_BLENDER_DIR で変えられる）。

使い方（通常の python から。メモリ監視つきの run_blender.py 経由）:
    python <工場地帯シミュ>/tools/blender/run_blender.py tools/blender/render_nation.py 出力.png -- --t 1 --f 2 --w 3 --ppt 64 --samples 32
    --fast で Workbench の簡易表示（配置の確認用）。64枚まとめて game/img/ に置くのは `python tools/blender/render_all.py`。

座標：ゲームのタイル座標 (gx, gy)。カメラは +gx +gy 側の上空にある。
  画面の手前＝gx,gy が大きい側／奥＝小さい側／右＝gx が大きい側／左＝gy が大きい側。
配置：奥の角＝城（岩山の上）　中央＝町　右＝畑　左手前＝川（と船着き場）　町の周り＝城壁　左奥＝果樹園
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FACTORY = os.environ.get('FACTORY_BLENDER_DIR') or os.path.normpath(os.path.join(HERE, '..', '..', '..', '工場地帯シミュ', 'tools', 'blender'))
sys.path.insert(0, FACTORY)
import scene  # noqa: E402  工場地帯シミュの共通の準備（Blender のリセット・カメラ・光・材質）

_a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def _opt(name, default):
    return int(_a[_a.index(name) + 1]) if name in _a else default


T, F, W = _opt('--t', 0), _opt('--f', 0), _opt('--w', 0)
C = _opt('--c', int(round((T + F + W) / 3.0 + 1e-9)))
assert all(0 <= v <= 3 for v in (T, F, W, C))

LW, LD, MAXH = 16, 14, 4.4
S = scene.start(LW, LD, MAXH, seed=2026, pad=False)      # 台座は自前（浮島風の土の層）
B, pm, M = S.B, S.pm, S.M
R = random.Random(2026)                                 # 配置の乱数（段階にかかわらず同じ並びになる）


def mat(n, c, **k):
    return M('nat_' + n, c, **k)


# ------------------------------------------------------------------ 材質（工場地帯シミュの mat と同じ引数）
grass = mat('grass', (112, 160, 84), rough=0.95, noise=0.5, bump=0.08, scale=16, lowdirt=0.0)
dirt = mat('dirt', (124, 96, 68), rough=0.95, noise=0.5, bump=0.1, scale=18, lowdirt=0.12)
road_d = mat('road_d', (178, 150, 106), rough=0.95, noise=0.4, bump=0.04, scale=20, lowdirt=0.05)
road_s = mat('road_s', (166, 162, 150), rough=0.9, noise=0.35, bump=0.05, scale=26, lowdirt=0.06)
water = mat('water', (66, 136, 188), metal=0.3, rough=0.12, lowdirt=0.0)
stone = mat('stone', (168, 166, 156), rough=0.85, noise=0.35, bump=0.06, scale=22, streak=0.4, lowdirt=0.08)
stone_l = mat('stone_l', (198, 196, 186), rough=0.8, noise=0.3, bump=0.05, scale=22, lowdirt=0.05)
stone_d = mat('stone_d', (132, 130, 122), rough=0.85, noise=0.35, bump=0.06, scale=22, lowdirt=0.1)
rock = mat('rock', (128, 116, 100), rough=0.95, noise=0.6, bump=0.15, scale=14, streak=0.3, lowdirt=0.15)
wood = mat('wood', (150, 112, 74), rough=0.85, noise=0.3, bump=0.05, scale=28, streak=0.4, lowdirt=0.08)
wood_d = mat('wood_d', (92, 66, 46), rough=0.85, noise=0.3, bump=0.04, scale=28, lowdirt=0.1)
glass = mat('glass', (56, 66, 78), metal=0.4, rough=0.2, lowdirt=0.0)
arch = mat('arch', (46, 40, 38), rough=0.9, lowdirt=0.0)
gold = mat('gold', (214, 172, 58), metal=0.8, rough=0.3, lowdirt=0.0)
red = mat('red', (170, 54, 46), rough=0.7, lowdirt=0.05)
blue_r = mat('blue_r', (66, 102, 156), rough=0.7, noise=0.2, lowdirt=0.05)
cloth_w = mat('cloth_w', (236, 232, 220), rough=0.8, lowdirt=0.03)
hay = mat('hay', (214, 186, 98), rough=0.95, noise=0.4, bump=0.08, scale=14, lowdirt=0.0)
field_g = mat('field_g', (126, 168, 70), rough=0.95, noise=0.5, bump=0.1, scale=10, lowdirt=0.0)
field_y = mat('field_y', (206, 184, 92), rough=0.95, noise=0.5, bump=0.1, scale=10, lowdirt=0.0)
field_b = mat('field_b', (150, 110, 70), rough=0.95, noise=0.5, bump=0.1, scale=10, lowdirt=0.0)
castle_w = mat('castle_w', (238, 232, 216), rough=0.8, noise=0.2, bump=0.03, scale=26, streak=0.25, lowdirt=0.05)
castle_w2 = mat('castle_w2', (222, 214, 194), rough=0.8, noise=0.25, bump=0.04, scale=24, lowdirt=0.06)
slate = mat('slate', (82, 104, 136), metal=0.15, rough=0.6, noise=0.25, bump=0.03, scale=18, lowdirt=0.04)
slate2 = mat('slate2', (66, 84, 112), metal=0.15, rough=0.6, noise=0.25, bump=0.03, scale=18, lowdirt=0.04)

WALLS = [mat('w%d' % i, c, rough=0.85, noise=0.25, bump=0.04, scale=24, streak=0.3, lowdirt=0.06) for i, c in enumerate(
    [(232, 220, 190), (222, 204, 170), (238, 232, 216), (224, 200, 164)])]
ROOFS = [mat('r%d' % i, c, rough=0.85, noise=0.3, bump=0.05, scale=16, lowdirt=0.06) for i, c in enumerate(
    [(176, 84, 62), (156, 76, 56), (120, 98, 80), (86, 98, 112), (188, 108, 64)])]


# ------------------------------------------------------------------ 部品：家・塔・壁など
def house(x, y, axis, sx, sy, hh, wall, roof, rh, floors=1):
    B.box(x, y, 0.0, sx, sy, hh, wall)
    B.gable(x, y, hh, sx, sy, rh, roof, axis=axis, overhang=0.05)
    rows = [hh * 0.3] if floors == 1 else [hh * 0.16, hh * 0.58]
    for z in rows:                                           # 窓（カメラから見える +gx 面と +gy 面）
        for off in (-sy * 0.22, sy * 0.22):
            B.box(x + sx / 2, y + off, z, 0.012, 0.09, 0.1, glass)
        for off in (-sx * 0.28, sx * 0.28):
            B.box(x + off, y + sy / 2, z, 0.09, 0.012, 0.1, glass)
    B.box(x, y + sy / 2, 0.0, 0.1, 0.02, 0.17, wood_d)
    if floors > 1:
        B.box(x, y, hh * 0.46, sx + 0.03, sy + 0.03, 0.025, wood_d)   # 2階の梁
    if R.random() < 0.45:                                    # 煙突
        B.box(x - sx * 0.25 * (1 if axis == 'x' else 0), y - sy * 0.2 * (0 if axis == 'x' else 1), hh + rh * 0.35, 0.07, 0.07, 0.24, stone_d)


def spire_tower(x, y, r, h, z=0.0, roofh=None, mat_w=None, roof=None):
    """ノイシュバンシュタイン風の細い丸塔：白い塔身・張り出しの輪・高い円錐の青灰色の屋根・金の先端。"""
    mw = mat_w or castle_w
    B.cyl(x, y, z, z + h, r, mw, seg=16)
    B.cyl(x, y, z + h * 0.7, z + h * 0.7 + 0.035, r * 1.16, castle_w2, seg=16)       # バルコニーの輪
    B.cyl(x, y, z + h - 0.03, z + h + 0.05, r * 1.12, castle_w2, seg=16)              # 軒
    rh = roofh or r * 3.6
    B.cyl(x, y, z + h + 0.05, z + h + 0.05 + rh, r * 1.18, roof or slate, seg=16, r2=0.0)
    B.cyl(x, y, z + h + 0.05 + rh, z + h + 0.05 + rh + 0.2, 0.009, gold, seg=6)
    B.sphere(x, y, z + h + 0.05 + rh + 0.2, 0.02, gold, seg=8)
    for zz in (0.3, 0.55):                                    # 窓（カメラ側の斜め）
        B.box(x + r * 0.72, y + r * 0.72, z + h * zz, 0.03, 0.03, 0.1, glass)


def keep_tower(x, y, s, h, rh, z=0.0, roof=None):
    """四角い塔：十字の切妻（急勾配）の屋根と先端の尖塔。"""
    rf = roof or slate
    B.box(x, y, z, s, s, h, castle_w)
    B.box(x, y, z + h - 0.03, s + 0.06, s + 0.06, 0.05, castle_w2)
    B.gable(x, y, z + h + 0.02, s + 0.04, s + 0.04, rh, rf, axis='x', overhang=0.04)
    B.gable(x, y, z + h + 0.02, s + 0.04, s + 0.04, rh, rf, axis='y', overhang=0.04)
    B.cyl(x, y, z + h + 0.02 + rh, z + h + 0.02 + rh + 0.34, 0.012, gold, seg=6)
    for zz in (0.3, 0.55, 0.78):
        B.box(x + s / 2, y + s * 0.18, z + h * zz, 0.012, 0.07, 0.12, glass)
        B.box(x - s * 0.18, y + s / 2, z + h * zz, 0.07, 0.012, 0.12, glass)


def palas(x, y, sx, sy, hh, rh, z=0.0, bays=2, axis='x'):
    """館（宮殿の広間）：白い壁・急勾配の切妻屋根・正面に小さな破風つきの出窓・並んだ窓。"""
    B.box(x, y, z, sx, sy, hh, castle_w)
    B.gable(x, y, z + hh, sx, sy, rh, slate, axis=axis, overhang=0.05)
    for k in range(3):
        for zz in (hh * 0.22, hh * 0.62):
            B.box(x - sx * 0.3 + k * sx * 0.3, y + sy / 2, z + zz, 0.07, 0.012, 0.13, glass)
    for k in range(2):
        for zz in (hh * 0.22, hh * 0.62):
            B.box(x + sx / 2, y - sy * 0.22 + k * sy * 0.44, z + zz, 0.012, 0.07, 0.13, glass)
    for k in range(bays):                                    # 破風つきの出窓
        off = (k - (bays - 1) / 2.0) * sx * 0.42
        B.box(x + off, y + sy / 2 + 0.06, z, 0.32, 0.13, hh * 0.98, castle_w)
        B.gable(x + off, y + sy / 2 + 0.06, z + hh * 0.98, 0.32, 0.13, 0.26, slate2, axis='y', overhang=0.03)


def gatehouse(x, y, z=0.0, big=False):
    s = 0.62 if big else 0.5
    B.box(x, y, z, s, 0.42, 0.55, castle_w)
    B.gable(x, y, z + 0.55, s, 0.42, 0.3, slate, axis='y', overhang=0.04)
    B.box(x, y + 0.215, z, 0.2, 0.02, 0.3, arch)
    if big:
        for dx in (-0.4, 0.4):
            spire_tower(x + dx, y + 0.05, 0.11, 0.7, z)


def castle(cx, cy, level):
    """岩山の上の白い城。level 0 が最小（館＋細い塔3本＋城門の館）。大きくなるほど塔・翼棟・城壁が増える。"""
    z = 0.3
    B.cyl(cx, cy, -0.04, z, 2.1 + 0.16 * level, rock, seg=9, r2=1.55 + 0.14 * level)         # 岩山
    B.cyl(cx + 1.3, cy + 1.1, -0.04, 0.2, 0.9, rock, seg=7, r2=0.55)
    B.cyl(cx - 1.0, cy + 1.5, -0.04, 0.17, 0.8, rock, seg=7, r2=0.5)
    # 最小構成
    palas(cx - 0.15, cy + 0.1, 1.7 + 0.18 * level, 0.95, 0.62, 0.5, z, bays=2)
    spire_tower(cx + 0.95 + 0.07 * level, cy + 0.55, 0.24, 1.5, z, roofh=0.95)               # 一番高い丸塔
    spire_tower(cx - 1.0 - 0.07 * level, cy + 0.45, 0.17, 0.95, z)
    spire_tower(cx + 0.1, cy - 0.65, 0.16, 0.85, z)
    gatehouse(cx + 0.35, cy + 1.0, z, big=(level >= 2))          # 同じ場所に重ねて描かない（重なると面が黒くなる）
    if level >= 1:                                            # 四角い天守・翼棟・丸塔
        keep_tower(cx - 0.55, cy - 0.35, 0.5, 1.45, 0.62, z)
        palas(cx - 1.0, cy - 0.7, 0.8, 0.7, 0.5, 0.42, z, bays=1, axis='y')
        spire_tower(cx - 1.12, cy - 1.1, 0.15, 0.8, z)
    if level >= 2:                                            # 中庭の壁・二つ目の天守・城門の塔・坂道
        for (x0, x1, y0, y1) in [(cx - 1.35, cx + 1.4, cy + 1.05, cy + 1.05), (cx + 1.4, cx + 1.4, cy - 0.9, cy + 1.05)]:
            B.box((x0 + x1) / 2, (y0 + y1) / 2, z, max(0.08, abs(x1 - x0)), max(0.08, abs(y1 - y0)), 0.3, castle_w2)
        keep_tower(cx + 0.55, cy - 0.45, 0.42, 1.2, 0.5, z)
        spire_tower(cx + 1.4, cy - 0.9, 0.16, 0.85, z)
        spire_tower(cx - 1.35, cy + 1.05, 0.15, 0.78, z)
        B.box(cx + 0.35, cy + 1.55, 0.0, 0.5, 0.7, 0.18, stone)          # 坂道
    if level >= 3:                                            # 大きな翼棟・礼拝堂・もっとも高い塔・外郭の塔
        palas(cx + 1.0, cy - 0.15, 0.7, 1.4, 0.55, 0.45, z, bays=2, axis='y')
        B.cyl(cx - 0.2, cy - 1.05, z, z + 0.5, 0.26, castle_w, seg=12)                             # 礼拝堂の後陣
        B.cyl(cx - 0.2, cy - 1.05, z + 0.5, z + 0.5 + 0.55, 0.28, slate2, seg=12, r2=0.0)
        spire_tower(cx + 0.2, cy + 0.15, 0.3, 2.0, z, roofh=1.25)                                  # 最も高い塔
        for (tx, ty) in [(cx + 1.7, cy + 0.9), (cx - 1.55, cy - 0.2), (cx + 1.55, cy - 1.1)]:
            spire_tower(tx, ty, 0.15, 0.75, z)
        for (px, py) in [(cx - 0.9, cy + 0.1), (cx + 0.7, cy + 0.1)]:                              # 屋根の小尖塔
            B.cyl(px, py, z + 0.62, z + 0.62 + 0.32, 0.05, castle_w2, seg=8)
            B.cyl(px, py, z + 0.94, z + 0.94 + 0.22, 0.06, slate, seg=8, r2=0.0)


def wall_x(y, x0, x1, h=0.34, th=0.14, gaps=(), crenel=False):
    """gx 方向にのびる城壁（gy=y）。gaps=[(中心, 幅)] は門のぶんの切れ目。"""
    pts = [x0]
    for c_, w_ in sorted(gaps):
        pts += [c_ - w_ / 2, c_ + w_ / 2]
    pts.append(x1)
    for a, b in zip(pts[0::2], pts[1::2]):
        if b - a < 0.05:
            continue
        B.box((a + b) / 2, y, 0.0, b - a, th, h, stone)
        B.box((a + b) / 2, y, h, b - a, th * 1.25, 0.05, stone_l)
        if crenel:
            n = int((b - a) / 0.3)
            for i in range(n):
                B.box(a + (i + 0.5) * (b - a) / n, y, h + 0.05, 0.15, th * 1.25, 0.09, stone_l)


def wall_y(x, y0, y1, h=0.34, th=0.14, gaps=(), crenel=False):
    y0, y1 = y0 + th / 2, y1 - th / 2
    pts = [y0]
    for c_, w_ in sorted(gaps):
        pts += [c_ - w_ / 2, c_ + w_ / 2]
    pts.append(y1)
    for a, b in zip(pts[0::2], pts[1::2]):
        if b - a < 0.05:
            continue
        B.box(x, (a + b) / 2, 0.0, th, b - a, h, stone)
        B.box(x, (a + b) / 2, h, th * 1.25, b - a, 0.05, stone_l)
        if crenel:
            n = int((b - a) / 0.3)
            for i in range(n):
                B.box(x, a + (i + 0.5) * (b - a) / n, h + 0.05, th * 1.25, 0.15, 0.09, stone_l)


def round_tower(x, y, r, h, roof, flag=None):
    B.cyl(x, y, 0.0, h, r, stone, seg=14)
    B.cyl(x, y, h - 0.02, h + 0.05, r * 1.15, stone_d, seg=14)
    B.cyl(x, y, h + 0.05, h + 0.05 + r * 1.9, r * 1.22, roof, seg=14, r2=0.0)
    if flag:
        top = h + 0.05 + r * 1.9
        B.cyl(x, y, top, top + 0.34, 0.012, wood_d, seg=6)
        B.box(x + 0.11, y, top + 0.2, 0.2, 0.01, 0.12, flag)


def flagpole(x, y, h, c):
    B.cyl(x, y, 0.0, h, 0.014, wood_d, seg=6)
    B.box(x + 0.12, y, h - 0.1, 0.22, 0.01, 0.13, c)


def stall(x, y, c1):
    B.box(x, y, 0.0, 0.42, 0.26, 0.16, wood)
    for i in range(3):
        B.box(x + (i - 1) * 0.14, y, 0.28, 0.13, 0.34, 0.025, c1 if i % 2 == 0 else cloth_w)
    for sx_ in (-0.19, 0.19):
        B.cyl(x + sx_, y + 0.12, 0.0, 0.3, 0.014, wood_d, seg=6)


def haystack(x, y):
    B.cyl(x, y, 0.0, 0.24, 0.13, hay, seg=10, r2=0.02)


def windmill(x, y, big=1.0):
    B.cyl(x, y, 0.0, 0.85 * big, 0.3 * big, mat('mill', (238, 230, 208), rough=0.85, noise=0.3, lowdirt=0.06), seg=12, r2=0.2 * big)
    B.cyl(x, y, 0.85 * big, 1.08 * big, 0.27 * big, ROOFS[0], seg=12, r2=0.02)
    hub = (x + 0.2 * big, y, 0.78 * big)
    for k in range(4):
        ang = 0.55 + k * math.pi / 2
        B.beam(hub, (hub[0] + 0.03, hub[1] + math.cos(ang) * 0.55 * big, hub[2] + math.sin(ang) * 0.55 * big), 0.07, 0.02, cloth_w)
    B.sphere(hub[0], hub[1], hub[2], 0.045, wood_d, seg=10)


def barn(x, y):
    B.box(x, y, 0.0, 1.0, 0.62, 0.34, mat('barn', (150, 70, 56), rough=0.85, noise=0.3, bump=0.04, scale=22, lowdirt=0.08))
    B.gable(x, y, 0.34, 1.0, 0.62, 0.3, ROOFS[2], axis='x', overhang=0.05)
    B.box(x, y + 0.31, 0.0, 0.3, 0.02, 0.24, wood_d)


def field(x, y, m1, m2):
    for i in range(4):
        B.box(x + (i - 1.5) * 0.26, y, 0.0, 0.22, 1.1, 0.04, m1 if i % 2 == 0 else m2)


def boat(x, y):
    B.box(x, y, 0.0, 0.7, 0.22, 0.1, wood)
    B.cyl(x, y, 0.1, 0.62, 0.015, wood_d, seg=6)
    B.box(x, y, 0.2, 0.01, 0.3, 0.32, cloth_w)


def merchant_hall(x, y, floors=3):
    hh = 0.3 * floors
    B.box(x, y, 0.0, 0.95, 0.7, hh, WALLS[2])
    B.gable(x, y, hh, 0.95, 0.7, 0.34, ROOFS[0], axis='x', overhang=0.05)
    for fl in range(floors):
        for off in (-0.3, 0.0, 0.3):
            B.box(x + off, y + 0.35, 0.05 + fl * 0.3, 0.1, 0.012, 0.14, glass)
        for off in (-0.2, 0.2):
            B.box(x + 0.475, y + off, 0.05 + fl * 0.3, 0.012, 0.1, 0.14, glass)
    B.box(x, y + 0.35, 0.0, 0.16, 0.02, 0.22, wood_d)


# ------------------------------------------------------------------ 配置（全段階ぶんを先に決める。乱数列は段階に依らず同じ）
CAS = (-3.9, -3.9)                    # 城
WALL = (-5.4, 4.4)                    # 城壁の四角（gx も gy も同じ範囲）
ROAD_X, ROAD_Y = 0.5, 0.5             # 大通り
RIVER_Y = 5.9


def excluded(x, y):
    if abs(x - ROAD_X) < 0.5 or abs(y - ROAD_Y) < 0.5:
        return True                                              # 大通り
    if abs(x - CAS[0]) < 2.0 and abs(y - CAS[1]) < 2.0:
        return True                                              # 城の敷地
    if abs(x + 1.6) < 1.0 and abs(y + 1.5) < 1.5:
        return True                                              # 大聖堂
    if 1.3 < x < 3.1 and 0.8 < y < 2.5:
        return True                                              # 市場の広場
    if 1.7 < x < 3.2 and -1.8 < y < -0.4:
        return True                                              # 市場の館
    if -1.0 < x < 0.0 and 0.8 < y < 1.9:
        return True                                              # 時計塔
    return False


def town_spots(n):
    pts, tries = [], 0
    while len(pts) < n and tries < 8000:
        tries += 1
        x, y = R.uniform(-4.6, 3.9), R.uniform(-4.6, 3.9)
        if excluded(x, y):
            continue
        if any(abs(x - px) < 1.0 and abs(y - py) < 0.9 for px, py in pts):
            continue
        pts.append((x, y))
    return pts


HOUSES = town_spots(36)
HOUSE_N = [23, 27, 31, 35]
PAL = [(R.uniform(0.68, 0.9), R.uniform(0.56, 0.74), R.uniform(0.28, 0.42), R.uniform(0.22, 0.32),
        R.choice('xy'), R.randrange(4), R.randrange(5)) for _ in range(len(HOUSES))]
SUBURB = [(5.9, 3.5), (7.0, 3.5), (6.4, 4.55), (7.3, 4.6)]
MARKET = [(1.75 + 0.55 * (i % 3), 1.05 + 0.55 * (i // 3)) for i in range(12)]
STALL_C = [red, blue_r, gold, cloth_w, red, blue_r, gold, red, blue_r, gold, red, blue_r]
STALL_N = [3, 6, 9, 12]
PLOT_ROWS = [0.1, 1.35, -1.15, 2.6, -2.4, -3.65, -4.9]
PLOTS = [(cx_, ry_) for ry_ in PLOT_ROWS for cx_ in (5.6, 6.9)] + [(gx_, -6.35) for gx_ in (-2.2, -0.9, 0.4, 1.7, 3.0, 4.3)]
PLOT_N = [7, 11, 15, 20]


def trees_list():
    pts, tries = [], 0
    while len(pts) < 40 and tries < 9000:
        tries += 1
        x, y = R.uniform(-7.4, 7.4), R.uniform(-6.4, 6.4)
        if WALL[0] - 0.5 < x < WALL[1] + 0.5 and WALL[0] - 0.5 < y < WALL[1] + 0.5:
            continue
        if abs(y - RIVER_Y) < 0.8 or abs(x - ROAD_X) < 0.5:
            continue
        if x > 5.0 and -5.6 < y < 3.3:
            continue                                                 # 畑の帯
        if y < -5.7 and -3.0 < x < 5.2:
            continue                                                 # 奥の畑の列
        if x > 5.0 and 3.0 < y < 5.2:
            continue                                                 # 城外の町
        if x < -5.6 and -6.0 < y < 2.6:
            continue                                                 # 果樹園
        if abs(x - CAS[0]) < 2.6 and abs(y - CAS[1]) < 2.6:
            continue
        if any(abs(x - px) < 0.6 and abs(y - py) < 0.6 for px, py in pts):
            continue
        pts.append((x, y))
    return pts


TREES = trees_list()


def build():
    # 島：土の層と草の面
    B.box(0, 0, -0.44, LW, LD, 0.4, dirt)
    B.box(0, 0, -0.04, LW, LD, 0.04, grass)
    B.box(0, RIVER_Y, 0.0, LW, 0.95, 0.03, water)                      # 川（1枚の帯）
    # 道
    rd = road_s if T >= 1 else road_d
    w = 0.5 if T >= 1 else 0.36
    B.box(ROAD_X, 1.6, 0.0, w, 10.2, 0.018, rd)
    xa, xb, xc = -3.0, ROAD_X - w / 2, ROAD_X + w / 2          # gx 方向の道は交差点で切る（同じ材質の面を重ねない）
    B.box((xa + xb) / 2, ROAD_Y, 0.0, xb - xa, w, 0.018, rd)
    B.box((xc + 7.4) / 2, ROAD_Y, 0.0, 7.4 - xc, w, 0.018, rd)
    # 木（城壁・畑・町の外に散らす）
    for i, (x, y) in enumerate(TREES[:34]):
        pm.tree(x, y, r=R.uniform(0.15, 0.22), h=R.uniform(0.3, 0.42), seed=i)
    # ---- 畑（農業 F）
    for (fx, fy) in PLOTS[:PLOT_N[F]]:
        field(fx, fy, field_g if int(fx * 3 + fy) % 2 else field_y, field_b)
    if F >= 1:
        barn(7.2, -5.9)
        for (hx, hy) in [(6.2, 1.0), (7.5, -1.7), (6.2, -3.3)][:1 + F]:
            haystack(hx, hy)
    if F >= 2:                                                           # 果樹園と2つ目の納屋
        barn(-6.7, 1.7)
        n_or = 10 if F == 2 else 22
        for k in range(n_or):
            pm.tree(-7.1 + 0.62 * (k % 2), -5.2 + 0.58 * (k // 2) + 0.15 * (k % 2), r=0.14, h=0.28, seed=100 + k)
    if F >= 3:
        windmill(7.65, -6.5, big=0.9)                                  # 納屋(7.2,-5.9)と重ならない位置
        for (hx, hy) in [(5.2, -4.3), (7.6, 0.8), (6.2, 3.2), (5.2, 2.0)]:
            haystack(hx, hy)
    windmill(-1.6, 6.9)
    # ---- 街（交易 T）
    for i in range(min(HOUSE_N[T], len(HOUSES))):
        x, y = HOUSES[i]
        sx, sy, hh, rh, axis, wi, ri = PAL[i]
        floors = 2 if ((T >= 2 and i % 3 == 0) or (T >= 3 and i % 2 == 0)) else 1
        if floors == 2:
            hh = hh * 1.65
            rh = rh * 1.15
        house(x, y, axis, sx, sy, hh, WALLS[wi], ROOFS[ri if not (T >= 3 and i % 7 == 0) else 3], rh, floors=floors)
    B.cyl(ROAD_X, ROAD_Y, 0.0, 0.2, 0.17, stone_d, seg=10)                # 井戸
    B.cyl(ROAD_X, ROAD_Y, 0.2, 0.34, 0.2, ROOFS[0], seg=4, r2=0.02)
    for i in range(STALL_N[T]):
        stall(MARKET[i][0], MARKET[i][1], STALL_C[i])
    flagpole(ROAD_X, 1.4, 0.8, red)
    # 大聖堂（街が大きいほど立派）
    bx, by = -1.6, -1.5
    nave = 1.2 + 0.2 * T
    B.box(bx, by, 0.0, 0.62, nave, 0.58, stone_l)
    B.gable(bx, by, 0.58, 0.62, nave, 0.34, ROOFS[3], axis='y', overhang=0.04)
    B.box(bx, by + nave / 2 + 0.18, 0.0, 0.42, 0.42, 1.05 + 0.1 * T, stone_l)
    B.cyl(bx, by + nave / 2 + 0.18, 1.05 + 0.1 * T, 1.8 + 0.1 * T, 0.3, ROOFS[3], seg=4, r2=0.0)
    if T >= 2:
        B.box(bx, by, 0.0, 1.1, 0.42, 0.52, stone_l)                      # 翼廊
        B.gable(bx, by, 0.52, 1.1, 0.42, 0.28, ROOFS[3], axis='x', overhang=0.04)
    if T >= 1:                                                            # 市場の館
        B.box(2.45, -1.1, 0.0, 1.2, 0.6, 0.3, WALLS[2])
        B.gable(2.45, -1.1, 0.3, 1.2, 0.6, 0.3, ROOFS[4], axis='x', overhang=0.05)
        for off in (-0.4, 0.0, 0.4):
            B.box(2.45 + off, -0.8, 0.0, 0.16, 0.02, 0.2, arch)
    if T >= 2:                                                            # 時計塔・船着き場
        B.box(-0.5, 1.35, 0.0, 0.34, 0.34, 1.0, stone_l)
        B.gable(-0.5, 1.35, 1.0, 0.38, 0.38, 0.4, ROOFS[0], axis='x', overhang=0.02)
        B.gable(-0.5, 1.35, 1.0, 0.38, 0.38, 0.4, ROOFS[0], axis='y', overhang=0.02)
        B.box(-0.34, 1.35, 0.7, 0.012, 0.16, 0.16, cloth_w)
        B.box(-1.7, 5.3, 0.0, 2.2, 0.3, 0.1, stone)                  # 船着き場（橋の左）
        boat(-1.4, 5.85)
        boat(-2.4, 6.0)
        merchant_hall(-3.0, 3.0, floors=2)
    if T >= 3:                                                            # 城外の町・大きな商館・川の船
        for (sx_, sy_) in SUBURB:
            house(sx_, sy_, 'x', 0.75, 0.62, 0.34 * 1.65, WALLS[1], ROOFS[1], 0.28, floors=2)
        merchant_hall(-3.1, 0.2, floors=3)
        merchant_hall(3.3, -3.0, floors=3)
        boat(2.3, 6.15)
        boat(3.2, 5.9)
        B.box(2.4, 5.3, 0.0, 1.8, 0.3, 0.1, stone)                   # 船着き場（橋の右）
    # 橋
    B.box(ROAD_X, RIVER_Y, 0.0, 1.4, 1.5, 0.09, stone)
    for s_ in (-0.62, 0.62):
        B.box(ROAD_X + s_, RIVER_Y, 0.09, 0.06, 1.5, 0.11, stone_l)
    # ---- 城（総合 C）
    castle(CAS[0], CAS[1], C)
    # ---- 城壁と城門（軍事 W）
    hw = [0.34, 0.42, 0.6, 0.78][W]
    th = [0.14, 0.16, 0.2, 0.26][W]
    cren = W >= 2
    wall_x(WALL[0], WALL[0], WALL[1], h=hw, th=th, crenel=cren)           # 奥の2辺は常にある（最小構成）
    wall_y(WALL[0], WALL[0], WALL[1], h=hw, th=th, crenel=cren)
    if W >= 1:
        gx_gap, gy_gap = (ROAD_X, 1.1 if W >= 2 else 0.9), (ROAD_Y, 1.1 if W >= 2 else 0.9)
        wall_x(WALL[1], WALL[0], WALL[1], h=hw, th=th, gaps=[gx_gap], crenel=cren)
        wall_y(WALL[1], WALL[0], WALL[1], h=hw, th=th, gaps=[gy_gap], crenel=cren)
        tr = [0, 0.2, 0.25, 0.3][W]
        th_t = [0, 0.8, 1.05, 1.2][W]
        roofm = [None, red, blue_r, slate][W]
        for (tx, ty) in [(WALL[1], WALL[1]), (WALL[1], WALL[0]), (WALL[0], WALL[1])]:
            round_tower(tx, ty, tr, th_t, roofm, flag=gold if (tx, ty) == (WALL[1], WALL[1]) else None)
        for (tx, ty) in [(WALL[1], ROAD_Y - 0.75), (WALL[1], ROAD_Y + 0.75), (ROAD_X - 0.75, WALL[1]), (ROAD_X + 0.75, WALL[1])]:
            round_tower(tx, ty, tr * 0.8, th_t * 0.9, roofm)
    if W >= 2:                                                            # 城門の館・途中の塔・旗
        B.box(ROAD_X, WALL[1], hw, 1.0, th * 1.6, 0.3, stone)             # 城門の上の梁
        B.box(WALL[1], ROAD_Y, hw, th * 1.6, 1.0, 0.3, stone)
        for t_ in (-2.7, 2.7):
            round_tower(WALL[1], ROAD_Y + t_ + 1.5, 0.2, 0.9, blue_r)
            round_tower(ROAD_X + t_ - 1.2, WALL[1], 0.2, 0.9, blue_r)
        for (tx, ty) in [(WALL[0] + 4.9, WALL[0]), (WALL[0], WALL[0] + 4.9)]:
            round_tower(tx, ty, 0.2, 0.9, blue_r)
        for (fx, fy) in [(ROAD_X + 0.9, WALL[1] - 0.4), (WALL[1] - 0.4, ROAD_Y + 0.9), (ROAD_X - 0.9, WALL[1] - 0.4), (WALL[1] - 0.4, ROAD_Y - 0.9)]:
            flagpole(fx, fy, 0.95, red)
    if W >= 3:                                                            # 堀・跳ね橋・分厚い城門・たくさんの塔と旗
        mw_ = 0.55
        span = WALL[1] - WALL[0]
        mid = (WALL[0] + WALL[1]) / 2
        # 水の帯は重ねない（重なると光沢の面が黒くなる）。前後の辺は外側の角まで、左右の辺はその間だけ
        B.box(mid, WALL[1] + 0.5, 0.0, span + 1.55, mw_, 0.03, water)
        B.box(mid, WALL[0] - 0.5, 0.0, span + 1.55, mw_, 0.03, water)
        B.box(WALL[1] + 0.5, mid, 0.0, mw_, span + 0.45, 0.03, water)
        B.box(WALL[0] - 0.5, mid, 0.0, mw_, span + 0.45, 0.03, water)
        B.box(ROAD_X, WALL[1] + 0.5, 0.03, 1.0, 0.6, 0.04, wood)          # 跳ね橋
        B.box(WALL[1] + 0.5, ROAD_Y, 0.03, 0.6, 1.0, 0.04, wood)
        for t_ in (-1.8, 1.8):
            round_tower(WALL[1], ROAD_Y + t_ * 1.7, 0.2, 0.95, blue_r, flag=red)
            round_tower(ROAD_X + t_ * 1.7, WALL[1], 0.2, 0.95, blue_r, flag=red)
        for (tx, ty) in [(WALL[0] + 2.5, WALL[0]), (WALL[0] + 7.4, WALL[0]), (WALL[0], WALL[0] + 2.5), (WALL[0], WALL[0] + 7.4)]:
            round_tower(tx, ty, 0.2, 0.95, blue_r)
        B.box(ROAD_X - 0.55, WALL[1], 0.0, 0.3, th * 2.0, hw + 0.25, stone)
        B.box(ROAD_X + 0.55, WALL[1], 0.0, 0.3, th * 2.0, hw + 0.25, stone)
        B.box(WALL[1], ROAD_Y - 0.55, 0.0, th * 2.0, 0.3, hw + 0.25, stone)
        B.box(WALL[1], ROAD_Y + 0.55, 0.0, th * 2.0, 0.3, hw + 0.25, stone)


build()
scene.finish(S)
