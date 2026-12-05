# -*- coding: utf-8 -*-
"""網站資料檢查：識別碼、深連結格式、牌組、審核狀態、卡面不得有代號。"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CODE = re.compile(r'\b[A-Z]{1,2}\d{1,2}\b')
LINK = re.compile(r'^https://bengdex\.github\.io/acu-nexus/\?lang=zh-Hant#[A-Z]{1,2}\d{1,2}$')

def main():
    cards = json.load(open(os.path.join(ROOT, 'site/data/cards.json'), encoding='utf-8'))
    decks = json.load(open(os.path.join(ROOT, 'site/data/decks.json'), encoding='utf-8'))
    probs = []
    ids = set()
    deck_ids = {d['id'] for d in decks['decks']}
    per_deck = {}
    for c in cards['cards']:
        tag = c['id']
        for k in ('id','deck','code','name','front','back','link','status'):
            if not c.get(k):
                probs.append(f'{tag} 缺 {k}')
        if tag in ids: probs.append(f'{tag} 識別碼重複')
        ids.add(tag)
        if c['deck'] not in deck_ids: probs.append(f'{tag} 牌組不存在')
        if not LINK.match(c['link']): probs.append(f'{tag} 深連結格式不符')
        if CODE.search(c['front'] + c['back']): probs.append(f'{tag} 卡面出現代號')
        if c['status'] != '已審': probs.append(f'{tag} 狀態不是已審')
        per_deck[c['deck']] = per_deck.get(c['deck'], 0) + 1
    for d in decks['decks']:
        if per_deck.get(d['id'], 0) != d['count']:
            probs.append(f"{d['id']} 索引寫 {d['count']}，實際 {per_deck.get(d['id'],0)}")
    print(f'卡片 {len(cards["cards"])} 張，牌組 {len(decks["decks"])} 個')
    if probs:
        print(f'問題 {len(probs)} 項')
        for p in probs: print(' -', p)
        sys.exit(1)
    print('0 項問題')

if __name__ == '__main__':
    main()
