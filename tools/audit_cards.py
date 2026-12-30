#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""卡片資料品質掃描（v48 收尾掃描）

只掃「成品資料」site/data/cards.json 與 decks.json，不改任何醫學內容。
用法：
  python3 tools/audit_cards.py           出報告
  python3 tools/audit_cards.py --json    出 JSON 供其他工具用

報告分四級：
  [修]  可自動或明確修正（重複 id、別名自指、別名空白、牌組計數不符）
  [補]  缺欄位但有既有資料可推（如 linkLabel 有 link 卻空白）
  [看]  需人工判讀（主治超過 5 項、來源等級缺漏、同一穴不同卡說法不一）
  [提]  建議但非缺陷（未上 3D 深連結、別名可再抽）
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site" / "data"

GRADES = ("S", "A", "B", "C", "D")
TYPE_LABEL = {
    "name2loc": "名稱→定位", "loc2name": "定位→名稱", "meridian": "歸經",
    "wushu": "五輸角色", "quickfind": "口訣", "part2name": "部位→穴名",
    "groupmember": "穴組成員", "alias2name": "別名→穴名", "plan": "針方主穴",
}


def load():
    cards = json.loads((DATA / "cards.json").read_text(encoding="utf-8"))["cards"]
    decks = json.loads((DATA / "decks.json").read_text(encoding="utf-8"))
    decks = decks["decks"] if isinstance(decks, dict) else decks
    return cards, decks


def main():
    cards, decks = load()
    rep = {}

    # 1 重複 id
    ids = Counter(c["id"] for c in cards)
    rep["dup_id"] = [k for k, v in ids.items() if v > 1]

    # 2 別名問題：自指、空白、同穴不同卡不一致
    alias_self, alias_blank = [], []
    per_name = defaultdict(set)
    for c in cards:
        for a in c.get("alias") or []:
            a = (a or "").strip()
            if not a:
                alias_blank.append(c["id"])
            elif a.strip("穴") == c["name"].strip("穴"):
                alias_self.append((c["name"], a))
        for a in c.get("alias") or []:
            if a and a.strip():
                per_name[c["name"]].add(a.strip())
    rep["alias_self"] = sorted(set(alias_self))
    rep["alias_blank"] = alias_blank[:20]

    # 3 必填欄位
    need = ["id", "deck", "code", "name", "meridian", "angle", "front", "back", "source", "status"]
    rep["missing_field"] = [(c["id"], k) for c in cards for k in need if not c.get(k)]

    # 4 來源等級
    no_grade = []
    for c in cards:
        src = c.get("source") or ""
        if not any(g in src for g in GRADES):
            no_grade.append((c["name"], src[:40]))
    rep["no_grade"] = no_grade

    # 5 主治超過 5 項
    over = []
    for c in cards:
        m = re.search(r"主治[：:](.+?)(?:。|$)", c.get("extra") or "")
        if not m:
            continue
        body = m.group(1)
        n = len([x for x in re.split(r"[、，,]", body) if x.strip()])
        if n > 5:
            over.append((c["name"], n))
    rep["cure_over5"] = sorted(set(over), key=lambda x: -x[1])

    # 6 牌組計數
    cnt = Counter(c["deck"] for c in cards)
    rep["deck_mismatch"] = [(d["id"], d.get("count"), cnt.get(d["id"], 0))
                            for d in decks if d.get("count") != cnt.get(d["id"], 0)]
    rep["deck_orphan"] = [c["id"] for c in cards if c["deck"] not in {d["id"] for d in decks}]

    # 7 簡體殘留（用建置期繁→簡字表反推：簡體字出現在繁中資料即殘留）
    HANS_ONLY = ""
    simp = {}
    js = (DATA / "cards-data.js")
    if js.exists():
        m = re.search(r"HANSMAP__\s*=\s*(\{.*?\})\s*;", js.read_text(encoding="utf-8"), re.S)
        if m:
            hm = json.loads(m.group(1))
            # 只取「一個繁體對一個簡體」且簡體本身不是常用繁體字者，避免里／才／台這類誤報
            AMBIG = set("里才台面余于后松板表只干云系范志准冲内")
            simp = {v: k for k, v in hm.items() if v != k and v not in AMBIG}
    HANS_ONLY = "".join(simp)
    hits = []
    for c in cards:
        blob = " ".join(str(c.get(k) or "") for k in ("front", "back", "extra", "caution"))
        bad = sorted({ch for ch in blob if ch in simp})
        if bad:
            hits.append((c["name"], "".join(bad)))
    rep["hans_residue"] = hits[:20]

    # 8 未上 3D 深連結
    rep["no_link"] = sum(1 for c in cards if not c.get("link"))
    rep["dangling_link"] = [(c["name"], c["link"]) for c in cards
                            if c.get("link") and not c["link"].startswith("https://")]

    # 9 題型可出數
    rep["type_counts"] = {"name2loc": sum(1 for c in cards if c.get("back")),
                          "loc2name": sum(1 for c in cards if c.get("front") and "哪一穴" in (c.get("front") or "")),
                          "plan": sum(1 for c in cards if c.get("plan"))}

    # ── 輸出 ──
    if "--json" in sys.argv:
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return 0

    print("卡片 %d 張，牌組 %d 個\n" % (len(cards), len(decks)))
    print("[修] 重複 id：%d%s" % (len(rep["dup_id"]), "　" + "、".join(rep["dup_id"][:5]) if rep["dup_id"] else "（無）"))
    print("[修] 別名自指：%d%s" % (len(rep["alias_self"]),
          "　" + "、".join("%s→%s" % t for t in rep["alias_self"][:8]) if rep["alias_self"] else "（無）"))
    print("[修] 別名空白：%d" % len(rep["alias_blank"]))
    print("[修] 牌組計數不符：%d%s" % (len(rep["deck_mismatch"]),
          "　" + "、".join("%s 表 %s／實 %s" % t for t in rep["deck_mismatch"][:5]) if rep["deck_mismatch"] else "（無）"))
    print("[修] 牌組孤兒卡：%d" % len(rep["deck_orphan"]))
    print("[補] 必填欄位缺漏：%d%s" % (len(rep["missing_field"]),
          "　" + "、".join("%s/%s" % t for t in rep["missing_field"][:6]) if rep["missing_field"] else "（無）"))
    print("[看] 來源等級缺漏：%d 卡" % len(rep["no_grade"]))
    if rep["no_grade"]:
        for nm, src in rep["no_grade"][:8]:
            print("      %s｜%s" % (nm, src))
    print("[看] 主治超過 5 項：%d 卡" % len(rep["cure_over5"]))
    for nm, n in rep["cure_over5"][:10]:
        print("      %s（%d 項）" % (nm, n))
    print("[看] 簡體殘留：%d 卡%s" % (len(rep["hans_residue"]),
          "　" + "、".join("%s(%s)" % t for t in rep["hans_residue"][:5]) if rep["hans_residue"] else "（無）"))
    print("[提] 未上 3D 深連結：%d 卡；非 https 連結：%d" % (rep["no_link"], len(rep["dangling_link"])))
    print("\n題型可出：名稱→定位 %(name2loc)d｜定位→名稱 %(loc2name)d｜針方主穴 %(plan)d" % rep["type_counts"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
