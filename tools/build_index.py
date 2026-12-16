# -*- coding: utf-8 -*-
"""把 cards.json 內嵌進單檔 index.html，Pages 與本機雙擊都能翻卡。
同時產出繁體（hant）與簡體（hans）兩份資料，供頁面上方切換。"""
import json, os, copy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEMPLATE = os.path.join(HERE, 'index_template.html')

TEXT_FIELDS = ('name', 'meridian', 'angle', 'front', 'back', 'extra', 'caution',
               'source', 'linkLabel', 'section', 'status')
LIST_FIELDS = ('groups', 'alias')


def to_hans(obj, conv):
    """只轉文字欄位，URL 與 id 不動。"""
    out = copy.deepcopy(obj)
    for k in TEXT_FIELDS:
        if isinstance(out.get(k), str):
            out[k] = conv(out[k])
    for k in LIST_FIELDS:
        if isinstance(out.get(k), list):
            out[k] = [conv(v) for v in out[k]]
    for k in ('mainPts', 'assocPts'):
        if isinstance(out.get(k), str):
            out[k] = conv(out[k])
    return out


def main():
    data = json.load(open(os.path.join(ROOT, 'site/data/cards.json'), encoding='utf-8'))
    decks = json.load(open(os.path.join(ROOT, 'site/data/decks.json'), encoding='utf-8'))
    hant = {'cards': data['cards'], 'decks': decks['decks']}

    try:
        import opencc
        conv = opencc.OpenCC('t2s').convert
    except Exception:
        from zhconv import convert as zc
        conv = lambda s: zc(s, 'zh-cn')

    hans = {'cards': [to_hans(c, conv) for c in data['cards']],
            'decks': [to_hans(d, conv) for d in decks['decks']]}

    payload = {'hant': hant, 'hans': hans}
    blob = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    tpl = open(TEMPLATE, encoding='utf-8').read()
    html = tpl.replace('__DATA__', blob)
    out = os.path.join(ROOT, 'index.html')
    open(out, 'w', encoding='utf-8').write(html)
    print(f'index.html {len(html)/1024:.1f} KB，{len(data["cards"])} 張卡 ×2 語系，{len(decks["decks"])} 個牌組')


if __name__ == '__main__':
    main()