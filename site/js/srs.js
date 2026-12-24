/* 題庫抽卡・資料層（S1）
 * 狀態機：未掌握 →（已學習）→ 待確認 →（連續兩天全對）→ 已掌握
 * 失效：待確認或已掌握期間任一題答錯 → 未掌握（階梯歸零）
 * 階梯：1／3／5／7／14／28 天
 */
const KEY = 'acu.srs.v1';
const LADDER = [1, 3, 5, 7, 14, 28];
const STATE = { NEW: '未掌握', PENDING: '待確認', MASTERED: '已掌握' };
const QUOTA_OPTIONS = [5, 10, 15, 20, 30, 50];
const GROUP_SIZE = 5;

function today(){ const d=new Date(); const p=n=>String(n).padStart(2,'0'); return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())}`; }
function addDays(dateStr, n){ const d=new Date(dateStr+'T00:00:00'); d.setDate(d.getDate()+n); const p=x=>String(x).padStart(2,'0'); return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())}`; }
function diffDays(a,b){ return Math.round((new Date(b+'T00:00:00')-new Date(a+'T00:00:00'))/86400000); }

function blank(quota=15){
  return { v:1, quota, cards:{}, daily:{}, updatedAt:null };
}
function load(store){
  const s = store && store.getItem ? store.getItem(KEY) : null;
  if(!s) return blank();
  try { const d=JSON.parse(s); if(!d || d.v!==1) return blank(); d.cards=d.cards||{}; d.daily=d.daily||{}; return d; } catch(e){ return blank(); }
}
function save(db, store){
  db.updatedAt = new Date().toISOString();
  if(store && store.setItem) store.setItem(KEY, JSON.stringify(db));
  return db;
}

/* 每日配額 */
function setQuota(db, n){
  if(!QUOTA_OPTIONS.includes(n)) throw new Error('配額只接受 '+QUOTA_OPTIONS.join('/'));
  db.quota = n; return db;
}
function groupsFor(quota){ return Math.ceil(quota / GROUP_SIZE); }

/* 取卡狀態（沒有紀錄視為未掌握） */
function get(db, code){
  return db.cards[code] || { state: STATE.NEW, stage:0, due:null, streak:[], lapses:0, lastWrong:null };
}
function cardOf(db, code){ const c=get(db,code); db.cards[code]=c; return c; }

/* 使用者按「已學習」：未掌握 → 待確認，當天立刻出題 */
function markLearned(db, codes, date=today()){
  for(const code of codes){
    const c = cardOf(db, code);
    if(c.state === STATE.MASTERED) continue;      // 已掌握不重複學習
    c.state = STATE.PENDING;
    c.stage = 0;
    c.due = date;                                  // 當天就要考
    c.streak = c.streak || [];
    c.learnedOn = date;
  }
  const d = db.daily[date] = db.daily[date] || { new:[], answered:0, correct:0 };
  for(const code of codes) if(!d.new.includes(code)) d.new.push(code);
  return db;
}

/* 交一組答卷：results = [{code, correct}] */
function submitGroup(db, results, date=today()){
  const touched = [];
  for(const r of results){
    const c = cardOf(db, r.code);
    const wasMastered = c.state === STATE.MASTERED;
    const wasPending = c.state === STATE.PENDING;

    if(r.correct){
      if(wasPending){
        c.streak = (c.streak||[]).filter(x=>x!==date);
        c.streak.push(date); c.streak.sort();
        // 連續兩天（含今天與前一天）
        const last = c.streak[c.streak.length-1], prev = c.streak[c.streak.length-2];
        const consecutive = prev && diffDays(prev, last) === 1;
        if(consecutive){
          c.state = STATE.MASTERED; c.stage = 0; c.due = addDays(date, LADDER[0]);
          c.streak = []; c.lastUp = date;   // 升已掌握這天也算「今天升過」，同日不再進階
        } else {
          c.state = STATE.PENDING; c.due = addDays(date, 1);
        }
      } else if(wasMastered){
        if(c.lastUp === date){
          // 同一天只升一階：反覆點複習不該把階梯一路刷上去
        } else {
          c.stage = Math.min((c.stage||0)+1, LADDER.length-1);
          c.due = addDays(date, LADDER[c.stage]);
          c.lastUp = date;
        }
      } else {
        // 未掌握卻答對（例如直接抽到新卡）：維持待確認
        c.state = STATE.PENDING; c.streak = [date]; c.due = addDays(date,1);
      }
    } else {
      c.state = STATE.NEW; c.stage = 0; c.streak = []; c.due = null;
      c.lapses = (c.lapses||0)+1; c.lastWrong = date;
      // 錯題本：記下答錯的題型，供日後專練
      c.wrong = c.wrong || {};
      if(r.type) c.wrong[r.type] = (c.wrong[r.type] || 0) + 1;
    }
    touched.push({ code:r.code, state:c.state, stage:c.stage, due:c.due });
  }
  const d = db.daily[date] = db.daily[date] || { new:[], answered:0, correct:0 };
  d.answered += results.length;
  d.correct += results.filter(r=>r.correct).length;
  return { db, touched };
}

/* 錯題本：答錯過的穴（依錯次排序） */
function wrongBook(db){
  const out = [];
  for(const [code,c] of Object.entries(db.cards)){
    if(!c.lapses) continue;
    const types = Object.entries(c.wrong||{}).sort((a,b)=>b[1]-a[1]);
    out.push({ code, lapses:c.lapses, lastWrong:c.lastWrong||'', types,
               state:c.state, stage:c.stage||0 });
  }
  out.sort((a,b)=> b.lapses-a.lapses || (a.lastWrong<b.lastWrong?1:-1));
  return out;
}

/* 清掉指定穴的錯題紀錄（不影響複習階梯） */
function clearWrong(db, code){
  const c = db.cards[code]; if(!c) return db;
  c.lapses = 0; c.wrong = {}; return db;
}

/* 今日到期複習（due 在今天或更早；已掌握優先） */
function dueToday(db, date=today()){
  const out = [];
  for(const [code,c] of Object.entries(db.cards)){
    if(!c.due) continue;
    if(c.due <= date) out.push({ code, state:c.state, stage:c.stage, due:c.due, overdue: diffDays(c.due, date) });
  }
  out.sort((a,b)=> (a.state===STATE.MASTERED?-1:1)-(b.state===STATE.MASTERED?-1:1) || a.due.localeCompare(b.due));
  return out;
}

/* 今日新卡：未掌握且今天還沒學過 */
function newForToday(db, allCodes, date=today()){
  const learned = new Set((db.daily[date]?.new)||[]);
  const left = Math.max(0, db.quota - learned.size);      // 今日配額已記的先扣掉
  return allCodes.filter(code => !learned.has(code) && get(db,code).state === STATE.NEW).slice(0, left);
}

/* 統計 */
function stats(db){
  let m=0,p=0,n=0;
  for(const c of Object.values(db.cards)){
    if(c.state===STATE.MASTERED) m++;
    else if(c.state===STATE.PENDING) p++;
    else n++;
  }
  return { mastered:m, pending:p, unmastered:n, tracked:Object.keys(db.cards).length, quota:db.quota };
}

/* 牌組／整體統計：byDeck = { deckId: [code...] } */
function deckStats(db, byDeck){
  const out = {};
  for(const [deck, codes] of Object.entries(byDeck)){
    const row = { total:codes.length, mastered:0, pending:0, unmastered:0, pct:0 };
    for(const code of codes){
      const st = get(db, code).state;
      if(st === STATE.MASTERED) row.mastered++;
      else if(st === STATE.PENDING) row.pending++;
      else row.unmastered++;
    }
    row.pct = row.total ? Math.round(row.mastered / row.total * 100) : 0;
    out[deck] = row;
  }
  return out;
}
function overall(db, byDeck){
  const codes = new Set();
  for(const list of Object.values(byDeck)) for(const c of list) codes.add(c);
  let m=0,p=0,n=0;
  for(const code of codes){
    const st = get(db, code).state;
    if(st===STATE.MASTERED) m++; else if(st===STATE.PENDING) p++; else n++;
  }
  return { total:codes.size, mastered:m, pending:p, unmastered:n, pct: codes.size ? Math.round(m/codes.size*100) : 0 };
}

/* 匯出／匯入 */
function exportJSON(db){ return JSON.stringify(db, null, 2); }
function importJSON(text){
  const d = JSON.parse(text);
  if(!d || d.v!==1) throw new Error('格式不符：需要 v1 備份');
  d.cards = d.cards||{}; d.daily = d.daily||{};
  return d;
}


/* ── 出題歷史（防重複，28 天窗口）───────────────
 * 每張卡記下出過的題：日期、題型、題目指紋（正解＋干擾項的組合雜湊）
 * 下次生成前先查窗口內歷史：同題型且指紋相近 → 換題型或換干擾項
 */
const Q_WINDOW_DAYS = 28;

function recordQuestion(db, code, q, date=today()){
  const c = cardOf(db, code);
  c.qh = c.qh || [];
  c.qh.push({ d: date, type: q.type, fp: q.fp || '' });
  // 只留窗口內的，避免無限長大
  c.qh = c.qh.filter(x => diffDays(x.d, date) < Q_WINDOW_DAYS + 1);
  return c.qh;
}

function questionHistory(db, code, date=today()){
  const c = get(db, code);
  return (c.qh || []).filter(x => diffDays(x.d, date) < Q_WINDOW_DAYS + 1);
}

/* 兩題有多像：同題型 +1 分，同一組干擾項（fp 相同）+2 分
 * ≥2 分視為太像，必須換 */
function tooSimilar(q, history){
  if(!history || !history.length) return { similar:false, score:0, hit:null };
  let best = { similar:false, score:0, hit:null };
  for(const h of history){
    let score = 0;
    if(h.type === q.type) score += 1;
    if(h.fp && q.fp && h.fp === q.fp) score += 2;
    if(score > best.score) best = { similar: score >= 2, score, hit:h };
  }
  return best;
}

/* 生成端用：先挑一個窗口內沒用過的題型 */
function pickType(types, history, rnd=Math.random){
  const hist = history || [];
  const used = new Set(hist.map(h=>h.type));
  const fresh = types.filter(t=>!used.has(t));
  if(fresh.length) return fresh[Math.floor(rnd()*fresh.length)];
  // 全用過：挑最久沒出過的
  const lastUse = {};
  for(const h of hist){ if(!lastUse[h.type] || h.d > lastUse[h.type]) lastUse[h.type] = h.d; }
  let best = types[0], bestDate = null;
  for(const t of types){ const d = lastUse[t] || '0000-00-00'; if(!bestDate || d < bestDate){ best = t; bestDate = d; } }
  return best;
}


/* 牌組進度：勾了哪些牌組，各別掌握率＋全體掌握率 */
function deckProgress(db, cards, selectedDecks, deckNames){
  const deckInfo = {};
  for(const c of cards){
    if(!deckInfo[c.deck]) deckInfo[c.deck] = { id:c.deck, name:(deckNames&&deckNames[c.deck])||c.deck, section:c.section||'', codes:new Set() };
    deckInfo[c.deck].codes.add(c.code);
  }
  const list = [];
  for(const [id, info] of Object.entries(deckInfo)){
    let m=0,p=0,n=0;
    for(const code of info.codes){
      const st = get(db, code).state;
      if(st===STATE.MASTERED) m++; else if(st===STATE.PENDING) p++; else n++;
    }
    const total = info.codes.size;
    list.push({ id, name: info.name, section: info.section, total, mastered:m, pending:p, unmastered:n, pct: total? Math.round(m/total*100):0 });
  }
  const picked = selectedDecks && selectedDecks.length ? list.filter(d=>selectedDecks.includes(d.id)) : list;
  const sum = (k) => picked.reduce((a,d)=>a+d[k],0);
  const overall = { total:sum('total'), mastered:sum('mastered'), pending:sum('pending'), unmastered:sum('unmastered'),
                    pct: sum('total') ? Math.round(sum('mastered')/sum('total')*100) : 0 };
  return { decks: list, selected: picked, overall };
}

if(typeof module !== 'undefined') module.exports = { KEY, LADDER, STATE, QUOTA_OPTIONS, GROUP_SIZE, today, addDays, diffDays, blank, load, save, setQuota, groupsFor, get, cardOf, markLearned, submitGroup, dueToday, newForToday, stats, deckStats, overall, wrongBook, clearWrong, exportJSON, importJSON, Q_WINDOW_DAYS, recordQuestion, questionHistory, tooSimilar, pickType, deckProgress };
