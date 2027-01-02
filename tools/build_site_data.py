# -*- coding: utf-8 -*-
"""把各段卡片合併成網站資料：卡片表 + 牌組索引 + 3D 深連結。"""
import json, os, glob, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHAT = '/home/user/Doubao/chats/38457113584228098/記憶卡/五輸'
ACU_BASE = 'https://bengdex.github.io/acu-nexus/?lang=zh-Hant#'
POINTS = '/home/user/Doubao/chats/38457890014743298/acu361/data/points.json'

SOURCES = [
    (os.path.join(CHAT, '第一段_手太陰肺經/cards_lu.json'), 'deck-lu'),
    (os.path.join(CHAT, '第二段_手陽明大腸經/cards_li.json'), 'deck-li'),
    (os.path.join(CHAT, '第三段_手少陰心經/cards_ht.json'), 'deck-ht'),
    (os.path.join(CHAT, '第四段_手厥陰心包經/cards_pc.json'), 'deck-pc'),
    (os.path.join(CHAT, '第五段_足太陰脾經/cards_sp.json'), 'deck-sp'),
    (os.path.join(CHAT, '第六段_足少陰腎經/cards_ki.json'), 'deck-ki'),
    (os.path.join(CHAT, '第七段_足厥陰肝經/cards_lr.json'), 'deck-lr'),
    (os.path.join(CHAT, '第八段_手太陽小腸經/cards_si.json'), 'deck-si'),
    (os.path.join(CHAT, '第九段_手少陽三焦經/cards_te.json'), 'deck-te'),
    (os.path.join(CHAT, '第十段_足少陽膽經/cards_gb.json'), 'deck-gb'),
    (os.path.join(CHAT, '第十一段_足陽明胃經/cards_st.json'), 'deck-st'),
    (os.path.join(CHAT, '第十二段_足太陽膀胱經/cards_bl.json'), 'deck-bl'),
    (os.path.join('/home/user/Doubao/chats/38457113584228098/記憶卡/首穴/cards_shou.json'), 'deck-shou'),
    (os.path.join('/home/user/Doubao/chats/38457113584228098/記憶卡/尾穴/cards_wei.json'), 'deck-wei'),
    (os.path.join('/home/user/Doubao/chats/38457113584228098/記憶卡/原穴/cards_yuan.json'), 'deck-yuan'),
    (os.path.join('/home/user/Doubao/chats/38457113584228098/記憶卡/絡穴/cards_luo.json'), 'deck-luo'),
    (os.path.join('/home/user/Doubao/chats/38457113584228098/記憶卡/俞穴/cards_shu.json'), 'deck-shu'),
    (os.path.join('/home/user/Doubao/chats/38457113584228098/記憶卡/募穴/cards_mu.json'), 'deck-mu'),
    (os.path.join('/home/user/Doubao/chats/38457113584228098/記憶卡/郄穴/cards_xi.json'), 'deck-xi'),
    (os.path.join('/home/user/Doubao/chats/38457113584228098/記憶卡/八脈交會/cards_bamai.json'), 'deck-bamai'),
    (os.path.join('/home/user/Doubao/chats/38457113584228098/記憶卡/會穴/cards_hui.json'), 'deck-hui'),
    (os.path.join('/home/user/Doubao/chats/38457113584228098/記憶卡/下合穴/cards_xiahe.json'), 'deck-xiahe'),
    (os.path.join('/home/user/Doubao/chats/38457113584228098/記憶卡/針方常用穴/cards_qf.json'), 'deck-qf'),
]

# 董氏奇穴：沒有十四經穴碼、也沒有 3D 資料，單獨處理（跳過穴碼檢查、不給 3D 連結）
TUNG_SOURCES = [
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/董氏奇穴/源資料/cards_dong10.json', 'deck-dong-10'),
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/董氏奇穴/源資料/cards_dong11.json', 'deck-dong-11'),
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/董氏奇穴/源資料/cards_dong22.json', 'deck-dong-22'),
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/董氏奇穴/源資料/cards_dong33.json', 'deck-dong-33'),
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/董氏奇穴/源資料/cards_dong44.json', 'deck-dong-44'),
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/董氏奇穴/源資料/cards_dong55.json', 'deck-dong-55'),
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/董氏奇穴/源資料/cards_dong66.json', 'deck-dong-66'),
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/董氏奇穴/源資料/cards_dong77.json', 'deck-dong-77'),
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/董氏奇穴/源資料/cards_dong88.json', 'deck-dong-88'),
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/董氏奇穴/源資料/cards_dong99.json', 'deck-dong-99'),
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/董氏奇穴/源資料/cards_dongxb.json', 'deck-dong-xb'),
]


# 經外奇穴與針方：不屬十四經、無 3D 資料，同樣跳過穴碼檢查與深連結
EXTRA_SOURCES = [
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/經外奇穴/源資料/cards_ex.json', 'deck-ex', '經外奇穴・常用'),
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/針方/源資料/cards_plan.json', 'deck-plan', '常見針方・教材方'),
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/針方/源資料/cards_nhx.json', 'deck-plan-nhx', '常見針方・倪海廈方'),
    ('/home/user/Doubao/chats/38457113584228098/記憶卡/林正泰針方/源資料/cards_lin_demo.json', 'deck-plan-lin-demo', '董氏常見針方・範例'),
]


LOC_RE = re.compile(r'定位[：:]\s*([^。]+)。')

def with_locations(raw, deck_id):
    """把 back_extra 裡的「定位：…。」句拆成一張獨立定位卡，讓該穴能出定位題。
       只補「該牌組內還沒有定位卡」的穴；文字沿用原卡，不改寫。"""
    locword = re.compile(r'寸|凹陷|際|指|骨|紋|端|緣|正中|間|上方|下緣|上緣')
    have = {c['code'] for c in raw
            if '定位' in c['angle'] and locword.search(c.get('back_loc') or '')}
    locs, rest = {}, {}
    for c in raw:
        code = c['code']
        m = LOC_RE.search(c.get('back_extra') or '')
        if m and code not in locs:
            locs[code] = m.group(1).strip()
            rest[code] = LOC_RE.sub('', c['back_extra']).strip('。 ').strip()
        elif code not in rest:
            rest[code] = (c.get('back_extra') or '').strip()
    last = {}
    for i, c in enumerate(raw):
        last[c['code']] = i
    out = []
    for i, c in enumerate(raw):
        out.append(c)
        code = c['code']
        if i != last[code] or code in have or code not in locs:
            continue
        out.append({
            'code': code,
            'name_zh': c['name_zh'],
            'meridian': c.get('meridian') or c['section'].split('・')[-1],
            'section': c['section'],
            'tags': c.get('tags', []),
            'source': c['source'] + '；定位卡由本卡 back_extra 的「定位：」句拆出',
            'legacy_id': '',
            'status': c.get('status', '已審'),
            'uid': f"acu-cards:{code}-{deck_id}-LOC",
            'angle': '穴名→定位',
            'front': f"{c['name_zh']}在哪裡？請說標準定位。",
            'back_loc': locs[code],
            'back_extra': rest[code],
            'caution': c.get('caution', ''),
        })
    return out

def load_points():
    d = json.load(open(POINTS))
    pts = {}
    sides = {}
    for p in d['points']:
        pts.setdefault(p['code'], p)
        sides.setdefault(p['code'], set()).add(p.get('side') or p['id'].split('_')[-1])
    return pts, d['version'], sides

def side_of(code, sides):
    """深連結要用 nexus 點位 id：`<code>_<side>`。
       十四經左右任一側都行，取 L；任督二脈在正中線，id 是 `_M`。"""
    ss = sides.get(code) or set()
    for s_ in ('L', 'M', 'R'):
        if s_ in ss:
            return s_
    return 'M' if code[:2] in ('CV', 'GV') else 'L'

def main():
    pts, ver, sides = load_points()
    cards, decks = [], []
    seen = set()
    for path, deck_id in SOURCES:
        raw = json.load(open(path, encoding='utf-8'))
        raw = with_locations(raw, deck_id)
        section = raw[0]['section']
        name = section.split('・')[-1]
        if section.startswith('五輸'):
            name = '五輸穴・' + name      # 一條經不只五個穴，標明這是「五輸穴」這一類
        decks.append({'id': deck_id, 'name': name,
                      'section': section, 'count': len(raw)})
        for c in raw:
            if c['uid'] in seen:
                raise SystemExit('UID 重複：' + c['uid'])
            seen.add(c['uid'])
            if c['code'] not in pts:
                raise SystemExit('穴碼不存在：' + c['code'])
            cards.append({
                'id': c['uid'],
                'deck': deck_id,
                'code': c['code'],
                'name': c['name_zh'],
                'meridian': c.get('meridian') or c['section'].split('・')[-1],
                'angle': c['angle'],
                'front': c['front'],
                'back': c['back_loc'],
                'extra': c['back_extra'],
                'caution': c['caution'],
                'link': ACU_BASE + c['code'] + '_' + side_of(c['code'], sides),
                'linkLabel': '在 3D 站看位置',
                'source': c['source'],
                'status': c['status'],
                'groups': c.get('groups', []),
                'alias': c.get('alias', []),
            })
    for path, deck_id in TUNG_SOURCES:
        raw = json.load(open(path, encoding='utf-8'))
        section = raw[0]['section']
        decks.append({'id': deck_id, 'name': section,   # 保留「董氏奇穴・」前綴，別跟十四經牌組混
                      'section': section, 'count': len(raw)})
        for c in raw:
            if c['uid'] in seen:
                raise SystemExit('UID 重複：' + c['uid'])
            seen.add(c['uid'])
            cards.append({
                'id': c['uid'],
                'deck': deck_id,
                'code': c['code'],
                'name': c['name_zh'],
                'meridian': c['meridian'],
                'angle': c['angle'],
                'front': c['front'],
                'back': c['back_loc'],
                'extra': c['back_extra'],
                'caution': c['caution'],
                'link': '',
                'linkLabel': '',
                'source': c['source'],
                'status': c['status'],
                'tung': True,
                'groups': c.get('groups', []),
                'alias': c.get('alias', []),
            })
            if c.get('alt_loc'):
                cards[-1]['alt'] = {'src': c.get('alt_src', ''), 'loc': c['alt_loc']}
    for path, deck_id, deck_name in EXTRA_SOURCES:
        raw = json.load(open(path, encoding='utf-8'))
        section = raw[0]['section']
        decks.append({'id': deck_id, 'name': deck_name,
                      'section': section, 'count': len(raw)})
        for c in raw:
            if c['uid'] in seen:
                raise SystemExit('UID 重複：' + c['uid'])
            seen.add(c['uid'])
            item = {
                'id': c['uid'], 'deck': deck_id, 'code': c['code'], 'name': c['name_zh'],
                'meridian': c['meridian'], 'angle': c['angle'], 'front': c['front'],
                'back': c['back_loc'], 'extra': c['back_extra'], 'caution': c['caution'],
                'link': '', 'linkLabel': '', 'source': c['source'], 'status': c['status'],
                'nonMeridian': True,
            }
            if c.get('main_pts'):
                item['plan'] = True
                item['mainPts'] = c['main_pts']
                item['assocPts'] = c.get('assoc_pts', '')
            cards.append(item)
    out = {'version': '1.0', 'pointDataVersion': ver,
           'acuBase': 'https://bengdex.github.io/acu-nexus/',
           'count': len(cards), 'cards': cards}
    os.makedirs(os.path.join(ROOT, 'site/data'), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, 'site/data/cards.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    json.dump({'decks': decks, 'count': len(decks)},
              open(os.path.join(ROOT, 'site/data/decks.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f'卡片 {len(cards)} 張，牌組 {len(decks)} 個，資料版本 {ver}')

if __name__ == '__main__':
    main()
