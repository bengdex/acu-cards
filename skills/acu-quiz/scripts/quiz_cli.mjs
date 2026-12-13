#!/usr/bin/env node
/* acu-quiz CLI：抽卡／今日學習／記卡／出題判分／到期複習／匯出匯入
 * 規則全部來自 site/js/srs.js 與 site/js/quiz.js（與網頁同一套，不重寫規則）
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  SRS, QUIZ, ROOT, loadDb, saveDb, loadData, byDeck, selectedCodes, codeName,
  loadSession, saveSession, clearSession, STORE_DIR,
} from './store.mjs';

const argv = process.argv.slice(2);
const cmd = argv[0];
const flag = (name) => { const i = argv.indexOf('--' + name); return i >= 0 ? (argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[i + 1] : true) : null; };
const date = SRS.today();
const { cards, decks } = loadData();

const deckName = {}; for (const d of decks) deckName[d.id] = d.name;
const NAME = codeName(cards);

function need(msg) { console.log(msg); process.exit(1); }

/* ---------- decks ---------- */
if (cmd === 'decks') {
  const db = loadDb(); const map = byDeck(cards);
  const sel = new Set(db.settings.decks);
  console.log('可選牌組（* = 已勾選）');
  decks.forEach((d, i) => {
    const codes = map[d.id] || [];
    const st = SRS.deckStats(db, { [d.id]: codes })[d.id];
    console.log(`${sel.has(d.id) ? '*' : ' '} ${String(i + 1).padStart(2)}. ${d.name}　${codes.length} 穴・${d.count} 卡　已掌握 ${st.mastered}/${st.total}（${st.pct}%）　${d.id}`);
  });
  console.log(`\n已勾選：${db.settings.decks.length ? db.settings.decks.map(id => deckName[id] || id).join('、') : '（無）'}`);
  process.exit(0);
}

/* ---------- select ---------- */
if (cmd === 'select') {
  const db = loadDb();
  const args = argv.slice(1).filter(a => !a.startsWith('--'));
  if (flag('clear')) { db.settings.decks = []; saveDb(db); console.log('已清空牌組勾選。'); process.exit(0); }
  const map = byDeck(cards);
  const ids = [];
  for (const a of args) {
    const d = decks.find(x => x.id === a) || decks.find(x => x.name === a) || decks.find(x => x.name.includes(a));
    if (!d) need(`找不到牌組：${a}（先跑 decks 看清單）`);
    if (!map[d.id]) need(`牌組 ${d.name} 沒有卡片資料`);
    ids.push(d.id);
  }
  if (!ids.length) need('用法：select <deckId...>（或 select --clear）');
  db.settings.decks = [...new Set(ids)];
  saveDb(db);
  console.log('已勾選：' + db.settings.decks.map(id => deckName[id]).join('、'));
  process.exit(0);
}

/* ---------- quota ---------- */
if (cmd === 'quota') {
  const db = loadDb(); const n = Number(argv[1]);
  if (!SRS.QUOTA_OPTIONS.includes(n)) need('配額只接受 ' + SRS.QUOTA_OPTIONS.join('/'));
  SRS.setQuota(db, n); saveDb(db); console.log(`今日配額設為 ${n} 張（${SRS.groupsFor(n)} 組）。`);
  process.exit(0);
}

/* ---------- status ---------- */
if (cmd === 'status') {
  const db = loadDb(); const codes = selectedCodes(db, cards);
  const map = byDeck(cards);
  const sel = db.settings.decks;
  console.log(`# 抽卡進度（${date}）\n`);
  console.log(`牌組：${sel.length ? sel.map(id => deckName[id]).join('、') : '未勾選'}　配額：${db.quota} 張／天`);
  if (sel.length) {
    const dp = SRS.deckProgress(db, cards, sel, deckName);
    for (const d of dp.selected) console.log(`- ${d.name}：已掌握 ${d.mastered}/${d.total}（${d.pct}%）｜待確認 ${d.pending}｜未掌握 ${d.unmastered}`);
    console.log(`- 總計：已掌握 ${dp.overall.mastered}/${dp.overall.total}（${dp.overall.pct}%）｜待確認 ${dp.overall.pending}｜未掌握 ${dp.overall.unmastered}`);
  }
  const due = SRS.dueToday(db, date).filter(r => !codes.length || codes.includes(r.code));
  console.log(`\n今日到期複習：${due.length} 穴${due.length ? '（' + due.slice(0, 10).map(r => `${NAME[r.code] || r.code}${r.overdue ? '・逾期' + r.overdue + '天' : ''}`).join('、') + (due.length > 10 ? ' …' : '') + '）' : ''}`);
  const learnedToday = (db.daily[date]?.new || []);
  const news = SRS.newForToday(db, codes, date);
  console.log(`今日新卡：已記 ${learnedToday.length} 穴／配額 ${db.quota}　今日可再記 ${news.length} 穴`);
  const d = db.daily[date];
  if (d && d.answered) console.log(`今日答題：${d.correct}/${d.answered} 正確（${Math.round(d.correct / d.answered * 100)}%）`);
  console.log(`\n進度檔：${STORE_DIR}/progress.json`);
  process.exit(0);
}

/* ---------- learn ---------- */
if (cmd === 'learn') {
  const db = loadDb(); const codes = selectedCodes(db, cards);
  if (!codes.length) need('還沒勾選牌組：先跑 select <deckId...>');
  const today = db.daily[date]?.new || [];

  if (flag('done')) {
    const list = flag('codes') ? String(flag('codes')).split(',') : SRS.newForToday(db, codes, date);
    if (!list.length) need('今日沒有待記的新卡（配額已滿或牌組內都學過了）。');
    SRS.markLearned(db, list, date); saveDb(db);
    console.log(`已標記「已學習」：${list.map(c => NAME[c] || c).join('、')}`);
    console.log('接著出題：node scripts/quiz_cli.mjs quiz');
    process.exit(0);
  }

  const news = SRS.newForToday(db, codes, date);
  if (!news.length) {
    console.log(`今日配額已記滿（${today.length}/${db.quota}）或牌組內沒有新卡。`);
    const due = SRS.dueToday(db, date).filter(r => codes.includes(r.code));
    if (due.length) console.log(`有 ${due.length} 穴到期，改用複習：node scripts/quiz_cli.mjs quiz --review`);
    process.exit(0);
  }
  console.log(`# 今日新卡 ${news.length} 穴／配額 ${db.quota}（點一下卡片就翻面，看幾輪都可以）\n`);
  const allowed = cards.filter(c => db.settings.decks.includes(c.deck));   // 只認所選牌組，避免跨界
  news.forEach((code, i) => {
    const list = allowed.filter(c => c.code === code);
    const head = list[0];
    console.log(`## ${i + 1}. ${head.name}（${head.meridian}）`);
    for (const c of list) {
      console.log(`- **正面** ${c.angle}：${c.front}`);
      console.log(`- **背面**：${c.back}`);
    }
    if (head.extra) console.log(`- 補充：${head.extra}`);
    if (head.caution) console.log(`- 注意：${head.caution}`);
    if (head.link) console.log(`- 位置：${head.link}`);
    console.log('');
  });
  console.log('看完標記已學習 → node scripts/quiz_cli.mjs learn --done');
  process.exit(0);
}

/* ---------- quiz ---------- */
if (cmd === 'quiz') {
  const db = loadDb(); const codes = selectedCodes(db, cards);
  if (!codes.length) need('還沒勾選牌組：先跑 select <deckId...>');
  const review = !!flag('review');
  let pool, mode;
  if (review) {
    pool = SRS.dueToday(db, date).filter(r => codes.includes(r.code)).map(r => r.code);
    mode = '複習';
    if (!pool.length) need('所選牌組今天沒有到期穴。');
  } else {
    pool = db.daily[date]?.new || [];
    mode = '新卡';
    if (!pool.length) need('今天還沒記卡：先跑 learn，看完再 learn --done。');
  }
  const n = Math.min(Number(flag('n') || Math.min(5, pool.length)), 5);
  const allowed = cards.filter(c => db.settings.decks.includes(c.deck));
  const qs = QUIZ.buildGroup(allowed, pool.slice(0, 5), db, date, n).slice(0, n);
  if (!qs.length) need('這批沒有可出的題型（缺定位或口訣），換一批或補資料。');
  saveDb(db);
  saveSession({ date, mode, qs, created: new Date().toISOString() });
  console.log(`# ${mode}測驗（${qs.length} 題）\n`);
  qs.forEach((q, i) => {
    console.log(`**第 ${i + 1} 題**（${q.name}｜${q.type}）\n${q.stem}`);
    q.options.forEach((o, j) => console.log(`  ${j + 1}. ${o}`));
    console.log('');
  });
  console.log('作答：node scripts/quiz_cli.mjs submit 1 3 2 …（依題序填選項號）');
  process.exit(0);
}

/* ---------- submit ---------- */
if (cmd === 'submit') {
  const s = loadSession();
  if (!s) need('沒有進行中的測驗：先跑 quiz 或 quiz --review');
  const picks = argv.slice(1).filter(a => /^\d+$/.test(a)).map(Number);
  if (picks.length !== s.qs.length) need(`共 ${s.qs.length} 題，請依序給 ${s.qs.length} 個選項號（例如 submit 1 3 2 4 1）`);
  const db = loadDb();
  const results = s.qs.map((q, i) => ({ code: q.code, correct: picks[i] - 1 === q.answerIndex }));
  const { touched } = SRS.submitGroup(db, results, date);
  saveDb(db);
  console.log(`# 交卷：答對 ${results.filter(r => r.correct).length}/${results.length}\n`);
  s.qs.forEach((q, i) => {
    const ok = results[i].correct;
    console.log(`**第 ${i + 1} 題 ${ok ? '✅' : '❌'}**（${q.name}）`);
    console.log(`你選：${picks[i]}. ${q.options[picks[i] - 1] || '（超出選項）'}　正解：${q.options[q.answerIndex]}`);
    if (!ok) console.log(q.explain);
    const t = touched[i];
    console.log(`→ 狀態：${t.state}${t.stage ? `（第 ${t.stage} 階）` : ''}${t.due ? `，下次 ${t.due}` : ''}\n`);
  });
  const d = db.daily[date];
  console.log(`今日累計：${d.correct}/${d.answered} 正確`);
  clearSession();
  process.exit(0);
}

/* ---------- export / import ---------- */
if (cmd === 'export') {
  const db = loadDb();
  const out = flag('out');
  if (flag('anki')) {
    const codes = selectedCodes(db, cards);
    const useAll = !!flag('all') || !codes.length;
    const use = useAll ? cards : cards.filter(c => db.settings.decks.includes(c.deck));   // 與網頁一致：按牌組
    const lines = use.map(c => `${c.front}\t${c.back}\tacu::${(deckName[c.deck] || c.deck).replace(/[・\s]/g, '_')}`);
    const f = typeof flag('anki') === 'string' ? flag('anki') : `${STORE_DIR}/anki-acu-${date}.txt`;
    fs.mkdirSync(path.dirname(f), { recursive: true });
    fs.writeFileSync(f, lines.join('\n') + '\n', 'utf8');
    console.log(`Anki 匯出 ${lines.length} 張 → ${f}`);
  } else {
    const f = typeof out === 'string' ? out : `${STORE_DIR}/acu-srs-${date}.json`;
    fs.writeFileSync(f, SRS.exportJSON(db), 'utf8');
    console.log(`進度匯出 → ${f}`);
  }
  process.exit(0);
}

if (cmd === 'import') {
  const f = argv[1];
  if (!f || !fs.existsSync(f)) need('用法：import <進度 JSON 路徑>');
  const db = loadDb();
  const inc = SRS.importJSON(fs.readFileSync(f, 'utf8'));
  db.cards = { ...db.cards, ...inc.cards };
  db.daily = { ...db.daily, ...inc.daily };
  if (inc.quota) db.quota = inc.quota;
  if (inc.settings?.decks?.length) db.settings.decks = inc.settings.decks;
  saveDb(db);
  console.log(`已匯入 ${f}：${Object.keys(inc.cards).length} 穴狀態、${Object.keys(inc.daily).length} 天紀錄。`);
  process.exit(0);
}

console.log(`acu-quiz CLI
  decks                    列出牌組與進度（* 為已勾選）
  select <id...>           勾選牌組（可用名稱片段）｜select --clear
  quota <5|10|15|20|30|50> 設定每日配額
  status                   進度總覽＋今日到期＋今日新卡
  learn                    印今日新卡正反面（記卡）
  learn --done             標記今天看過的卡為「已學習」
  quiz [--n 3..5]          出題（預設 3–5 題）
  quiz --review            出到期複習題
  submit 1 3 2 …           依題序交卷，錯題給解析
  export [--out f]         匯出進度 JSON
  export --anki [f]        匯出 Anki（--all 為全部牌組）
  import <f>               匯入進度 JSON`);