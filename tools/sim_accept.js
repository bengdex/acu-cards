/* 20 穴模擬驗收（S6）：4 個五輸穴牌組 × 5 穴，用假日期跑多天。
 * 檢查：配額、三態、階梯、同日不重複升階、複習、防重複、分母用穴。
 * 不寫真實進度檔。用法：node tools/sim_accept.js
 */
const path = require('path');
const ROOT = path.resolve(__dirname, '..');
const SRS = require(path.join(ROOT, 'site/js/srs.js'));
const QUIZ = require(path.join(ROOT, 'site/js/quiz.js'));
const cards = require(path.join(ROOT, 'site/data/cards.json')).cards;
const decks = require(path.join(ROOT, 'site/data/decks.json')).decks;

let pass = 0, fail = 0;
const ok = (cond, label, extra = '') => {
  if (cond) { pass++; console.log(`  PASS ${label}`); }
  else { fail++; console.log(`  FAIL ${label}${extra ? '：' + extra : ''}`); }
};

const pick = (kw) => decks.find(d => d.name.startsWith('五輸穴') && d.name.includes(kw));
const dks = ['肺經', '大腸經', '心經', '心包經'].map(pick);
const cardsOf = (dk) => cards.filter(c => c.deck === dk.id);
const codesOf = (dk) => [...new Set(cardsOf(dk).map(c => c.code))];
const pool = dks.flatMap(codesOf);
const byDeckCards = Object.fromEntries(dks.map(d => [d.id, cardsOf(d)]));

const db = SRS.blank(10);
db.settings = { decks: dks.map(d => d.id) };
const D0 = '2026-12-14';
const D = (n) => SRS.addDays(D0, n);

const group = (dk, codes, date, n = 5) => QUIZ.buildGroup(byDeckCards[dk.id], codes, db, date, n);
const answerAll = (qs, date, correct = true) =>
  SRS.submitGroup(db, qs.map(q => ({ code: q.code, correct })), date);

console.log(`# 20 穴模擬驗收（${dks.map(d => d.name).join('、')}）\n`);

/* ---------- Day 1：記 10 穴（配額 10），兩組全對 ---------- */
console.log('Day 1（記 10 穴、兩組全對）');
const d1 = D(0);
const news1 = SRS.newForToday(db, pool, d1);
ok(news1.length === 10, '配額 10 → 給 10 穴', `拿到 ${news1.length}`);
SRS.markLearned(db, news1, d1);
ok(news1.every(c => SRS.get(db, c).state === '待確認' && SRS.get(db, c).due === d1),
  '記卡後全為待確認、當天到期');
const g1a = group(dks[0], news1.slice(0, 5), d1);
const g1b = group(dks[1], news1.slice(5, 10), d1);
ok(g1a.length === 5 && g1b.length === 5, '出兩組、各 5 題');
ok([...g1a, ...g1b].every(q => news1.includes(q.code)), '只考今天記的穴');
ok(new Set(g1a.map(q => q.code)).size === g1a.length, '一組內同一穴只出一題');
answerAll(g1a, d1); answerAll(g1b, d1);
ok(news1.every(c => SRS.get(db, c).state === '待確認' && SRS.get(db, c).due === D(1)),
  '全對 → 待確認，明天再考');
ok(SRS.newForToday(db, pool, d1).length === 0, '當天配額用完 → 不再給新卡');

/* ---------- Day 2：10 穴到期全對 → 已掌握；同日不重複升階 ---------- */
console.log('\nDay 2（10 穴到期，全對 → 已掌握）');
const d2 = D(1);
const due2 = SRS.dueToday(db, d2).filter(r => pool.includes(r.code));
ok(due2.length === 10, '到期 10 穴', `到期 ${due2.length}`);
const g2a = group(dks[0], due2.slice(0, 5).map(r => r.code), d2);
const g2b = group(dks[1], due2.slice(5, 10).map(r => r.code), d2);
answerAll(g2a, d2); answerAll(g2b, d2);
ok(due2.every(r => SRS.get(db, r.code).state === '已掌握'), '連續兩天全對 → 已掌握');
ok(due2.every(r => SRS.get(db, r.code).due === D(1 + 1)), '升已掌握 → due +1 天（首次）', SRS.get(db, due2[0].code).due);
const probe = due2[0].code;
SRS.submitGroup(db, [{ code: probe, correct: true }], d2);
ok(SRS.get(db, probe).stage === 0, '同一天再答對不升階（避免刷級）');

/* ---------- Day 3：再記 10 穴 ---------- */
console.log('\nDay 3（再記 10 穴）');
const d3 = D(2);
const news3 = SRS.newForToday(db, pool, d3);
ok(news3.length === 10, '配額 10 → 再給 10 穴（池子 20）', `拿到 ${news3.length}`);
SRS.markLearned(db, news3, d3);
const g3a = group(dks[2], news3.slice(0, 5), d3);
const g3b = group(dks[3], news3.slice(5, 10), d3);
answerAll(g3a, d3); answerAll(g3b, d3);
ok(news3.every(c => SRS.get(db, c).state === '待確認'), '第二批 10 穴 → 待確認');

/* ---------- Day 5：已掌握到期，答對與答錯各一 ---------- */
console.log('\nDay 5（已掌握到期：一對一錯）');
const d5 = D(4);
const due5 = SRS.dueToday(db, d5).filter(r => pool.includes(r.code) && SRS.get(db, r.code).state === '已掌握');
ok(due5.length >= 5, '已掌握到期穴 ≥5', `${due5.length}`);
const up = due5[0].code, down = due5[1].code;
SRS.submitGroup(db, [{ code: up, correct: true }], d5);
ok(SRS.get(db, up).stage === 1 && SRS.get(db, up).due === D(4 + 3), '答對 → stage1、+3 天', SRS.get(db, up).due);
const before = SRS.get(db, down).lapses || 0;
SRS.submitGroup(db, [{ code: down, correct: false }], d5);
const dn = SRS.get(db, down);
ok(dn.state === '未掌握' && dn.stage === 0 && dn.due === null && (dn.lapses || 0) === before + 1,
  '答錯 → 未掌握、階梯歸零、lapses +1');

/* ---------- Day 6：未掌握回爐，答對 → 待確認 ---------- */
console.log('\nDay 6（回爐重學）');
const d6 = D(5);
ok(SRS.get(db, down).state === '未掌握', '前一日答錯的穴仍是未掌握');
SRS.submitGroup(db, [{ code: down, correct: true }], d6);
ok(SRS.get(db, down).state === '待確認' && SRS.get(db, down).due === D(6), '未掌握答對 → 待確認、明天再考');

/* ---------- 防重複 ---------- */
console.log('\n防重複（28 天）');
const cx = codesOf(dks[0])[0];
const seen = new Set();
let dup = 0, got = 0;
for (let k = 0; k < 60; k++) {
  const qs = group(dks[0], [cx], D(6), 1);
  if (!qs.length) continue;
  got++;
  const key = qs[0].type + '|' + qs[0].options.slice().sort().join(',');
  if (seen.has(key)) dup++;
  seen.add(key);
}
ok(dup === 0 && got > 5, `同一穴連出 ${got} 題，無「同題型＋同選項」重複`, `重複 ${dup}`);
ok(group(dks[0], [cx], SRS.addDays(D(6), 29), 1).length === 1, '29 天後可重出（只壓 28 天）');

/* ---------- 配額邊界與分母 ---------- */
console.log('\n配額與分母');
ok(SRS.newForToday(SRS.blank(5), pool, D0).length === 5, '配額 5 → 5 穴');
ok(SRS.newForToday(SRS.blank(15), pool, D0).length === 15, '配額 15 → 15 穴');
ok(SRS.newForToday(SRS.blank(50), pool, D0).length === 20, '配額 50 但池子只有 20 穴 → 20 穴');
const dp = SRS.deckProgress(db, cards, [dks[0].id], { [dks[0].id]: dks[0].name });
ok(dp.selected[0].total === 5, '進度分母是穴（5），不是卡');
ok(dp.selected[0].name === dks[0].name, '牌組名不是穴名');
const all = SRS.overall(db, Object.fromEntries(dks.map(d => [d.id, codesOf(d)])));
ok(all.total === 20, '整體分母 20 穴', `${all.total}`);

/* ---------- 定位題覆蓋 ---------- */
const loc = pool.filter(code => QUIZ.locMap(cards)[code]);
ok(loc.length === pool.length, `20 穴全部可出定位題（${loc.length}/${pool.length}）`);

console.log(`\n結果：PASS ${pass}｜FAIL ${fail}`);
process.exit(fail ? 1 : 0);