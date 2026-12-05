# -*- coding: utf-8 -*-
"""把 cards.json 內嵌進單檔 index.html，Pages 與本機雙擊都能翻卡。"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEMPLATE = os.path.join(HERE, 'index_template.html')

def main():
    data = json.load(open(os.path.join(ROOT, 'site/data/cards.json'), encoding='utf-8'))
    decks = json.load(open(os.path.join(ROOT, 'site/data/decks.json'), encoding='utf-8'))
    tpl = open(TEMPLATE, encoding='utf-8').read()
    payload = json.dumps({'cards': data['cards'], 'decks': decks['decks']},
                         ensure_ascii=False, separators=(',', ':'))
    html = tpl.replace('__DATA__', payload)
    out = os.path.join(ROOT, 'site/index.html')
    open(out, 'w', encoding='utf-8').write(html)
    print(f'index.html {len(html)/1024:.1f} KB，{len(data["cards"])} 張卡，{len(decks["decks"])} 個牌組')

if __name__ == '__main__':
    main()
