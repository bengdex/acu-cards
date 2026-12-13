#!/usr/bin/env node
/* 進度報表：三態分佈、每牌組進度、今日到期、最近 7 天答題 */
import { SRS, loadDb, loadData, byDeck, selectedCodes } from './store.mjs';

const date = process.argv[2] || SRS.today();
const db = loadDb();
const { cards, decks } = loadData();
const map = byDeck(cards);
const NAME = {}; for (const c of cards) NAME[c.code] = c.name;
const sel = db.settings.decks || [];

const DECK_NAME = {}; for (const d of decks) DECK_NAME[d.id] = d.name;
const dp = SRS.deckProgress(db, cards, sel.length ? sel : decks.map(d => d.id), DECK_NAME);
console.log(`# 抽卡進度報表（${date}）\n`);
console.log(`配額 ${db.quota} 張／天　追蹤 ${Object.keys(db.cards).length} 穴　整體已掌握 ${dp.overall.mastered}/${dp.overall.total}（${dp.overall.pct}%）\n`);
console.log('| 牌組 | 穴數 | 已掌握 | 待確認 | 未掌握 | 掌握率 |');
console.log('|---|---|---|---|---|---|');
const rows = (sel.length ? dp.selected : dp.decks).filter(d => d.total > 0);
for (const d of rows) console.log(`| ${d.name} | ${d.total} | ${d.mastered} | ${d.pending} | ${d.unmastered} | ${d.pct}% |`);

const codes = selectedCodes(db, cards);
const due = SRS.dueToday(db, date).filter(r => !codes.length || codes.includes(r.code));
console.log(`\n## 今日到期 ${due.length} 穴`);
for (const r of due.slice(0, 30)) {
  console.log(`- ${NAME[r.code] || r.code}｜${r.state}${r.stage ? ` 第${r.stage}階` : ''}｜${r.due}${r.overdue ? `（逾期 ${r.overdue} 天）` : ''}`);
}

const days = Object.keys(db.daily).sort().slice(-7);
console.log('\n## 最近 7 個有紀錄的日子');
console.log('| 日期 | 新記 | 答題 | 正確 | 正確率 |');
console.log('|---|---|---|---|---|');
for (const d of days) {
  const x = db.daily[d];
  console.log(`| ${d} | ${(x.new || []).length} | ${x.answered || 0} | ${x.correct || 0} | ${x.answered ? Math.round(x.correct / x.answered * 100) + '%' : '—'} |`);
}