"""国の絵を、街(交易)×田畑(農業)×城壁(軍事) の全64通り（各 Lv0〜3）で Blender で描いて、
game/img/nation_t{街}f{田畑}w{城壁}.webp に置く（城の大きさは3つの平均で決まる＝render_nation.py）。
工場地帯シミュの run_blender.py（メモリ監視つき・Blender は1つずつ）経由で、render_nation.py を64回動かす。
全部の絵は同じ大きさの画像にそろえる（島の中心＝アンカーを合わせるので、段階が変わっても島の位置がずれない）。

途中で止めても、描き終えた分は %TEMP%/nation_render に残り、次の実行では飛ばす（--force で全部やり直し）。

使い方（通常の python から）:
    python tools/blender/render_all.py            本番（--ppt 72・28サンプル。1枚約20秒・全体で約20分）
    python tools/blender/render_all.py --preview  試し描き（--ppt 40・8サンプル。出力は %TEMP%/nation_preview）
    python tools/blender/render_all.py --only 2,1,3   1枚だけ（t=2,f=1,w=3）
環境変数 FACTORY_BLENDER_DIR で、工場地帯シミュの tools/blender の場所を変えられる。
"""
import itertools
import json
import os
import subprocess
import sys
import tempfile
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FACTORY = os.environ.get('FACTORY_BLENDER_DIR') or os.path.normpath(os.path.join(HERE, '..', '..', '..', '工場地帯シミュ', 'tools', 'blender'))
RUN = os.path.join(FACTORY, 'run_blender.py')
SCRIPT = os.path.join(HERE, 'render_nation.py')
PREVIEW = '--preview' in sys.argv
FORCE = '--force' in sys.argv
PPT, SAMPLES = (40, 8) if PREVIEW else (72, 28)
OUT = os.path.join(tempfile.gettempdir(), 'nation_preview') if PREVIEW else os.path.join(ROOT, 'game', 'img')
TMP = os.path.join(tempfile.gettempdir(), 'nation_render_preview' if PREVIEW else 'nation_render')
os.makedirs(OUT, exist_ok=True)
os.makedirs(TMP, exist_ok=True)

if not os.path.exists(RUN):
    sys.exit('工場地帯シミュの run_blender.py が見つからない: %s（FACTORY_BLENDER_DIR で指定）' % RUN)

combos = list(itertools.product(range(4), range(4), range(4)))
if '--only' in sys.argv:
    combos = [tuple(int(v) for v in sys.argv[sys.argv.index('--only') + 1].split(','))]

infos = {}
t0 = time.time()
for n, (t, f, w) in enumerate(combos):
    png = os.path.join(TMP, 'nation_t%df%dw%d.png' % (t, f, w))
    if FORCE or not (os.path.exists(png) and os.path.exists(png + '.json')):
        cmd = [sys.executable, RUN, SCRIPT, png, '--', '--t', str(t), '--f', str(f), '--w', str(w), '--ppt', str(PPT), '--samples', str(SAMPLES)]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode != 0 or not os.path.exists(png):
            sys.exit('(t=%d,f=%d,w=%d) の描画に失敗（ログ: %s.log）\n%s' % (t, f, w, png, (r.stdout or '')[-600:]))
        print('%2d/%d  t%d f%d w%d  %s  (%.0f秒経過)' % (n + 1, len(combos), t, f, w, (r.stdout or '').strip().splitlines()[-1], time.time() - t0), flush=True)
    info = json.load(open(png + '.json', encoding='utf-8'))
    if info.get('clipped'):
        sys.exit('(t=%d,f=%d,w=%d)：絵が画面の端で切れている（render_nation.py の MAXH を上げる）' % (t, f, w))
    infos[(t, f, w)] = (png, info)

# 島の中心（アンカー）を合わせて、同じ大きさの画像にそろえる（全64枚の最大に合わせる）
allinfo = []
for t, f, w in itertools.product(range(4), range(4), range(4)):
    png = os.path.join(TMP, 'nation_t%df%dw%d.png' % (t, f, w))
    if os.path.exists(png + '.json'):
        allinfo.append(json.load(open(png + '.json', encoding='utf-8')))
L = max(i['anchor'][0] for i in allinfo)
Rr = max(i['size'][0] - i['anchor'][0] for i in allinfo)
T = max(i['anchor'][1] for i in allinfo)
Bm = max(i['size'][1] - i['anchor'][1] for i in allinfo)
W_, H_ = int(round(L + Rr)), int(round(T + Bm))
total = 0
for (t, f, w), (png, info) in infos.items():
    im = Image.open(png).convert('RGBA')
    canvas = Image.new('RGBA', (W_, H_), (0, 0, 0, 0))
    canvas.alpha_composite(im, (int(round(L - info['anchor'][0])), int(round(T - info['anchor'][1]))))
    dst = os.path.join(OUT, 'nation_t%df%dw%d.webp' % (t, f, w))
    canvas.save(dst, 'WEBP', quality=86, method=6)
    total += os.path.getsize(dst)
print('完了：%d枚・画像の大きさ %s・合計 %.1f MB' % (len(infos), (W_, H_), total / 1048576.0))
if len(allinfo) < 64:
    print('注意：描き終えているのは %d/64 枚。大きさは今ある分から決めたので、全部描き終えたら、もう一度実行して大きさをそろえ直す。' % len(allinfo))
