# -*- coding: utf-8 -*-
"""董氏「44 組」清單 ↔ 卡面 groups／穴名 對齊檢查。

來源清單：使用者上傳「全套 44 組（林正泰版本）」md（僅供中醫學習研究）。
本工具只做索引層比對（組名、成員穴是否存在、groups 是否標上），不改任何主治／定位內容。

用法：
  python3 tools/check_dong_44.py          # 印出報告
  python3 tools/check_dong_44.py --fix    # 補 groups 標記（只補索引，不動醫學內容）
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CARDS = os.path.join(ROOT, 'site/data/cards.json')

# 44 組：組名 → (成員穴名（以卡面名為準）, 備註)
GROUPS = [
    ('木穴', ['木穴'], ''),
    ('制污', ['制污穴'], '清單作「制污穴」'),
    ('五虎', ['五虎'], ''),
    ('二角明', ['二角明穴'], ''),
    ('三間', ['大間', '中間', '小間'], '大間・中間・小間三穴'),
    ('指駟馬', ['指駟馬穴'], ''),
    ('膽穴', ['膽穴'], ''),
    ('止涎', ['止涎'], ''),
    ('婦科五穴', ['婦科', '婦靈'], '清單作「婦科穴」；本站婦科＋婦靈'),
    ('靈大魁', ['靈骨', '大白', '重魁'], '靈骨・大白・重魁'),
    ('重子重仙', ['重子', '重仙'], ''),
    ('三白', ['上白', '中白', '下白'], '上白・中白・下白'),
    ('腕順', ['腕順一', '腕順二'], ''),
    ('三叉三穴', ['三叉一', '三叉二', '三叉三'], '清單作「三叉一、二、三穴」'),
    ('土水', ['土水'], ''),
    ('手解', ['手解'], ''),
    ('骨三關', ['骨三關'], '清單作「骨關、中關、木關」，本站合為骨三關'),
    ('三頂', ['三頂'], '木頂・土頂・水頂'),
    ('肝靈', ['肝靈'], ''),
    ('心靈', ['心靈'], ''),
    ('腎靈', ['腎靈'], ''),
    ('其門其角其正', ['其門', '其角', '其正'], ''),
    ('火串火陵火山', ['火串', '火陵', '火山'], ''),
    ('曲陵', ['曲陵', '建力', '中力'], '清單只列曲陵；本站曲陵組含建力・中力（倒馬同用）'),
    ('心門', ['心門'], ''),
    ('天地人三士', ['人士', '地士', '天士'], '人士・地士・天士'),
    ('肩中', ['肩中'], ''),
    ('下三皇', ['天皇', '地皇', '人皇'], ''),
    ('三重', ['三重一', '三重二', '三重三'], ''),
    ('四花', ['四花上', '四花中', '四花下', '四花外'], ''),
    ('正筋正宗正士', ['正筋', '正宗', '正士'], ''),
    ('側三里側下三里', ['側三里', '側下三里'], ''),
    ('外三關', ['外三關'], ''),
    ('三金', ['三金'], ''),
    ('駟馬三穴', ['駟馬上', '駟馬中', '駟馬下'], ''),
    ('火硬火主', ['火硬', '火主'], ''),
    ('門金', ['門金上、門金下'], '本站作單卡「門金上、門金下」，groups=門金上下'),
    ('花骨', ['花骨一', '花骨三', '花骨四'], '清單作「花骨一、花骨二」；本站收花骨一・三・四'),
    ('木斗木留', ['木斗', '木留'], ''),
    ('明黃', ['明黃'], ''),
    ('膝關', ['膝關'], ''),
    ('解穴', ['解穴'], ''),
    ('足千金足五金', ['足千金', '足五金'], ''),
    ('搏球', ['搏球'], ''),
]


def main():
    fix = '--fix' in sys.argv
    data = json.load(open(CARDS, encoding='utf-8'))
    cards = data['cards']
    tung = [c for c in cards if c.get('tung')]
    by_name = {}
    for c in tung:
        by_name.setdefault(c['name'], []).append(c)
    have_groups = {}
    for c in tung:
        for g in c.get('groups') or []:
            have_groups.setdefault(g, set()).add(c['name'])

    probs, fixed = [], []
    for gname, members, note in GROUPS:
        miss = [m for m in members if m not in by_name]
        if miss:
            probs.append('組「%s」缺穴卡：%s%s' % (gname, '、'.join(miss), '（' + note + '）' if note else ''))
        if len(members) == 1 and members[0] == gname:
            continue  # 單穴組，組名即穴名，不另標 groups
        tagged = have_groups.get(gname, set())
        untagged = [m for m in members if m in by_name and m not in tagged]
        if untagged and not miss:
            if fix:
                for m in untagged:
                    for c in by_name[m]:
                        gs = c.setdefault('groups', [])
                        if gname not in gs:
                            gs.append(gname)
                fixed.append('組「%s」補 groups：%s' % (gname, '、'.join(untagged)))
            else:
                probs.append('組「%s」成員未標 groups：%s' % (gname, '、'.join(untagged)))
        extra = tagged - set(members)
        if extra:
            probs.append('組「%s」有清單外的成員：%s' % (gname, '、'.join(sorted(extra))))
        if not tagged and not untagged and not miss:
            probs.append('組「%s」查無任何 groups 標記（可能組名不一致）' % gname)

    print('44 組清單：%d 組' % len(GROUPS))
    print('董氏卡：%d 張／%d 穴；groups 名稱 %d 個' % (len(tung), len(by_name), len(have_groups)))
    if fixed:
        print('\n已補索引 %d 項：' % len(fixed))
        for f in fixed:
            print('  ·', f)
        data['count'] = len(cards)
        json.dump(data, open(CARDS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('已寫回 site/data/cards.json（僅 groups 欄位）')
    if probs:
        print('\n待處理 %d 項：' % len(probs))
        for p in probs:
            print('  ·', p)
    else:
        print('\n對齊檢查：0 項問題')


if __name__ == '__main__':
    main()