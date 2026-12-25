"""Logical-pixel geometry for individual tabs and their note windows."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Layout:
    tabs: tuple[tuple[int, int, int, int], ...]
    plus: tuple[int, int, int, int]
    cards: tuple[tuple[int, int, int, int], ...]
    capacity: int

def arrange(x, y, width, height, side, anchor, count):
    tab_w, tab_h, gap, margin = 28, 44, 7, 9
    plus_w, plus_h = 30, 38
    step = tab_h + gap
    center = y + round(height * anchor)
    plus_y = max(y + margin, min(center - plus_h // 2, y + height - margin - plus_h))
    above = max(0, (plus_y - y - margin) // step)
    below = max(0, (y + height - margin - plus_y - plus_h) // step)
    capacity = max(1, above + below)
    shown = min(count, capacity)
    up = min(shown, above)
    positions = [plus_y - step * i for i in range(up, 0, -1)]
    positions += [plus_y + plus_h + gap + step * i for i in range(shown - up)]
    tx = x + width - tab_w if side == "right" else x
    px = x + width - plus_w if side == "right" else x
    expanded = min(148, max(tab_w, width // 4))
    cw = min(340, max(80, width - expanded - 18))
    ch = min(220, max(50, height - 2 * margin))
    cx = x + width - cw - expanded - 5 if side == "right" else x + expanded + 5
    tabs = tuple((tx, ty, tab_w, tab_h) for ty in positions)
    cards = tuple((cx, max(y+margin, min(ty + tab_h//2 - ch//2, y + height - margin - ch)), cw, ch)
                  for _, ty, _, _ in tabs)
    return Layout(tabs, (px, plus_y, plus_w, plus_h), cards, capacity)
