#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""董氏部位／穴名核對器（v45）

用法：
  python3 tools/check_dong_deck.py          只核對、出報告
  python3 tools/check_dong_deck.py --fix    順手把部位標籤統一成標準寫法

只做索引與標籤層：不新增穴位、不改任何醫學內容（定位／主治／針法）。
圖集的「分區」是圖面上的繪圖視角（足背、手心…），與部位序號不是同一套口徑，
僅列作人工參考，不當成錯誤判定。
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT.parent / "記憶卡" / "董氏奇穴" / "源資料"
IDX = SRC / "林正泰圖集_索引.json"

CANON = [
    "十十部位（頭面）", "一一部位（手指）", "二二部位（手掌與手背）",
    "三三部位（前臂）", "四四部位（上臂）", "五五部位（腳趾）",
    "六六部位（足掌與足底）", "七七部位（小腿）", "八八部位（大腿）",
    "九九部位（耳朵）", "胸背部（董氏三稜針放血穴）",
]
ALIAS = {
    "二二部位（手掌）": "二二部位（手掌與手背）",
    "二二部位（手背）": "二二部位（手掌與手背）",
    "三三部位（小臂）": "三三部位（前臂）",
    "四四部位（大臂）": "四四部位（上臂）",
    "六六部位（腳掌）": "六六部位（足掌與足底）",
    "六六部位（足背）": "六六部位（足掌與足底）",
    "五五部位（足趾）": "五五部位（腳趾）",
    "五五部位（足底）": "五五部位（腳趾）",
}


def norm(s: str) -> str:
    """去掉「穴」「組」「上下」等修飾，方便比對。"""
    s = s.strip()
    for t in ("穴", "組"):
        s = s.replace(t, "")
    for t in ("上", "下"):
        if s.endswith(t) and len(s) > 2:
            s = s[:-1]
    return s


def main():
    fix = "--fix" in sys.argv
    changed = Counter()
    cards = []
    for p in sorted(SRC.glob("cards_dong*.json")):
        raw = json.loads(p.read_text(encoding="utf-8"))
        cs = raw["cards"] if isinstance(raw, dict) else raw
        dirty = False
        for c in cs:
            m = c.get("meridian")
            if m in ALIAS:
                changed[(p.name, m)] += 1
                if fix:
                    c["meridian"] = ALIAS[m]
                    dirty = True
            cards.append((p.name, c))
        if dirty:
            p.write_text(json.dumps(raw, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    if fix and changed:
        print("一、已統一部位標籤")
        for (f, m), n in sorted(changed.items()):
            print(f"  {f}: {m} → {ALIAS[m]}（{n} 張）")
        print()

    labels = Counter(c.get("meridian") for _, c in cards)
    bad = [m for m in labels if m not in CANON]

    # 可搜尋字串池：穴名／別名／穴組
    pool, by_name = set(), defaultdict(set)
    for _, c in cards:
        nm = c["name_zh"]
        by_name[nm].add(c.get("meridian"))
        pool.add(nm)
        pool.update(c.get("alias") or [])
        pool.update(c.get("groups") or [])
    norm_pool = {norm(x) for x in pool}

    def hit(name: str) -> bool:
        n = norm(name)
        if not n:
            return False
        return n in norm_pool or any(n in x for x in norm_pool)

    idx = json.loads(IDX.read_text(encoding="utf-8"))["entries"]
    missing, matched = [], 0
    for e in idx:
        nm = e["穴名"]
        if nm in by_name or hit(nm):
            matched += 1
        else:
            missing.append((nm, e["分區"]))

    print("二、部位牌組")
    for m in CANON:
        print(f"  {m}: {labels.get(m, 0)} 張")
    extra = [m for m in labels if m not in CANON]
    print(f"  非標準寫法：{len(extra)} 種" + (f" → {extra}" if extra else "（無）"))

    cross = {n: sorted(v) for n, v in by_name.items() if len(v) > 1}
    print("\n三、同一穴名跨兩個部位")
    print("  無" if not cross else "\n".join(f"  {n}: {v}" for n, v in cross.items()))

    print(f"\n四、對林正泰圖集索引（{len(idx)} 條）")
    print(f"  站上找得到：{matched} 條（含以穴組／別名收錄者）")
    print(f"  站上找不到：{len(missing)} 條" + (f"：{'、'.join(n for n, _ in missing)}" if missing else ""))

    print("\n五、圖集繪圖視角 vs 卡面部位（僅供人工參考，非缺陷）")
    diff = 0
    for e in idx:
        nm = e["穴名"]
        if nm in by_name:
            print(f"  {nm}｜圖集 {e['分區']}｜卡面 {sorted(by_name[nm])}")
            diff += 1
    print(f"  共 {diff} 條可對照；圖集分區為繪圖位置（足背、手心等），與部位序號不同口徑，不判對錯。")
    print("\n結論：只核對與標籤，不新增穴。")


if __name__ == "__main__":
    main()
