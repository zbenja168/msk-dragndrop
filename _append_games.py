#!/usr/bin/env python3
"""Add games for NEW bricks without regenerating the whole site.

python _append_games.py 56 [57 ...]

A full `_gen_msk.py` run rewrites every page and drops what sync_static layered on,
so for an added brick this writes only: the brick's new game pages (numbered after the
existing ones), the previous last game (to gain a Next link), and a new week/section
block at the end of msk_index.html. Then run: python ../_shared/sync_static.py msk-dragndrop
"""
import glob
import html as _h
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _gen_msk as G  # noqa: E402

ROOT = G.ROOT


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    new_nums = {int(a) for a in sys.argv[1:]}
    existing = sorted(glob.glob(os.path.join(ROOT, "msk_[0-9]*.html")),
                      key=lambda p: int(re.match(r"msk_(\d+)_", os.path.basename(p)).group(1)))
    n_old = len(existing)
    bricks = G.load_bricks()
    flat = []
    for b in bricks:
        for game in b["games"]:
            cat_labels = {G.slugify_key(c): c for c in game["categories"]}
            l2k = {v: k for k, v in cat_labels.items()}
            flat.append({
                "slug": game["slug"], "title": game["title"], "subtitle": game["subtitle"],
                "categoryKeys": list(cat_labels), "categoryLabels": cat_labels,
                "gameData": {e: {l2k[l]: v for l, v in props.items()} for e, props in game["data"].items()},
                "images": game.get("images") or {}, "brick_num": b["brick_num"], "brick_title": b["brick_title"],
            })
    old = [g for g in flat if g["brick_num"] not in new_nums]
    new = [g for g in flat if g["brick_num"] in new_nums]
    assert len(old) == n_old, f"existing pages {n_old} != games in old bricks {len(old)}"
    for i, g in enumerate(old):
        g["file"] = os.path.basename(existing[i])
    for j, g in enumerate(new):
        g["file"] = f"msk_{n_old + j + 1:02d}_{g['slug']}.html"
    allg = old + new
    for i in range(n_old - 1, len(allg)):
        g = allg[i]
        prev_f = allg[i - 1]["file"] if i > 0 else None
        next_f = allg[i + 1]["file"] if i < len(allg) - 1 else None
        open(os.path.join(ROOT, g["file"]), "w", encoding="utf-8").write(G.make_html(g, prev_f, next_f, idx_in_palette=i))
        print("wrote", g["file"])

    idx_p = os.path.join(ROOT, "msk_index.html")
    idx = open(idx_p, encoding="utf-8").read()
    block = ""
    for b in bricks:
        if b["brick_num"] not in new_nums:
            continue
        wk = G.week_of(b["brick_num"])
        games = [g for g in new if g["brick_num"] == b["brick_num"]]
        color = G.PALETTE[(len(bricks) - 1) % len(G.PALETTE)][0]
        cards = "".join(
            f'    <a class="card" href="{g["file"]}" style="--c:{color}"><span class="num">{allg.index(g) + 1:02d}</span>'
            f'<span class="ctitle">{G.esc(g["title"])}</span></a>\n' for g in games)
        if 'data-hy-week="%d"' % b["brick_num"] in idx:
            sys.exit("index already has this brick; restore msk_index.html first")
        block += f'''
<div class="week" data-week data-hy-week="{b["brick_num"]}">
  <div class="week-head">
    <span class="week-label">{G.esc(wk[0])}</span>
    <span class="week-sub">{G.esc(wk[1])}</span>
    <span class="week-count">1 review set &middot; {len(games)} games</span>
  </div>

<section class="section" data-section>
  <div class="section-head">
    <span class="section-icon"></span>
    <span class="section-title">{G.esc(b["brick_title"])}</span>
    <span class="section-badge">{len(games)} games</span>
  </div>
  <div class="cards">
{cards}  </div>
</section>
</div>
'''
    assert idx.count("\n</main>") == 1
    idx = idx.replace("\n</main>", block + "\n</main>")
    open(idx_p, "w", encoding="utf-8").write(idx)
    print("index: added", len(new), "games")


if __name__ == "__main__":
    main()
