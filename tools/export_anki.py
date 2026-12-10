import json, pathlib, datetime, re
ROOT=pathlib.Path(__file__).resolve().parent.parent
cards=json.loads((ROOT/'site/data/cards.json').read_text(encoding='utf-8'))['cards']
decks={d['id']:d['name'] for d in json.loads((ROOT/'site/data/decks.json').read_text(encoding='utf-8'))['decks']}
def clean(t): return str(t or '').replace('\t',' ').replace('\r','').replace('\n','<br>')
rows=[]
for c in cards:
    tag='acu::'+re.sub(r'[・\s]','_',decks.get(c['deck'],c['deck']))
    rows.append('\t'.join([clean(c.get('front') or c['name']), clean(c.get('back')), tag]))
out=ROOT/'exports'/( 'anki-acu-all-'+datetime.date.today().isoformat()+'.txt')
out.write_text('\n'.join(rows), encoding='utf-8')
print(out, len(rows))
