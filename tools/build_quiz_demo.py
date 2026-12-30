# 產出單檔 quiz_demo.html：牌組勾選＋每日張數＋進度條＋已學習→即時出題＋AI 解析
import json, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
site = ROOT/'site'
cards = json.loads((site/'data'/'cards.json').read_text(encoding='utf-8'))['cards']
decks = json.loads((site/'data'/'decks.json').read_text(encoding='utf-8'))['decks']

def mod(p):
    s = (site/'js'/p).read_text(encoding='utf-8')
    s = re.sub(r"^const SRS = .*$", "", s, flags=re.M)
    s = re.sub(r"^if\(typeof module.*$", "", s, flags=re.M)
    s = s.replace("(typeof require !== 'undefined') ? require('./srs.js') : null", "null")
    return s

UI = r"""
const db = load(localStorage);
if(!db.settings) db.settings = { decks:['deck-lu'], quota:15 };
if(!db.settings.decks || !db.settings.decks.length) db.settings.decks = ['deck-lu'];

const DECK_CODES = {}; DECKS.forEach(d=>DECK_CODES[d.id]=[]);
CARDS.forEach(c=>{ if(DECK_CODES[c.deck] && DECK_CODES[c.deck].indexOf(c.code)<0) DECK_CODES[c.deck].push(c.code); });
const NAME = {}; CARDS.forEach(c=>{ if(!NAME[c.code]) NAME[c.code]=c.name; });
const MER = {}; CARDS.forEach(c=>{ if(!MER[c.code]) MER[c.code]=c.meridian; });

function saveAll(){ save(db, localStorage); }
function selectedCodes(){ const s=new Set(); db.settings.decks.forEach(d=>(DECK_CODES[d]||[]).forEach(c=>s.add(c))); return [...s]; }
const DATE = today();

function el(tag, cls, html){ const e=document.createElement(tag); if(cls) e.className=cls; if(html!=null) e.innerHTML=html; return e; }

function renderSettings(){
  const q=document.getElementById('quota'); q.innerHTML='';
  [5,10,15,20,30,50].forEach(n=>{
    const b=el('button','pill'+(db.settings.quota===n?' on':''), n+' 張');
    b.onclick=()=>{ db.settings.quota=n; saveAll(); renderAll(); };
    q.appendChild(b);
  });
  const d=document.getElementById('decks'); d.innerHTML='';
  DECKS.forEach(dk=>{
    const on = db.settings.decks.indexOf(dk.id)>=0;
    const row=el('label','deck'+(on?' on':''));
    row.innerHTML=`<input type="checkbox" ${on?'checked':''}><span class="dn">${dk.name}</span><span class="dc">${(DECK_CODES[dk.id]||[]).length} 穴・${dk.count} 卡</span>`;
    row.querySelector('input').onchange=()=>{
      const i=db.settings.decks.indexOf(dk.id);
      if(i>=0) db.settings.decks.splice(i,1); else db.settings.decks.push(dk.id);
      // 允許全部取消；此時不出卡，只提示（不再偷偷回填上一個牌組）
      saveAll(); renderAll();
    };
    d.appendChild(row);
  });
}

function bar(row){
  const seg=(n,cls)=> n? `<i class="${cls}" style="width:${n/row.total*100}%"></i>`:'';
  return `<div class="bar">${seg(row.mastered,'m')}${seg(row.pending,'p')}${seg(row.unmastered,'n')}</div>`;
}

function renderProgress(){
  const st = deckStats(db, DECK_CODES);
  const box=document.getElementById('progress'); box.innerHTML='';
  db.settings.decks.forEach(id=>{
    const dk = DECKS.find(x=>x.id===id); const row=st[id]; if(!dk||!row) return;
    const d=el('div','prow');
    d.innerHTML=`<div class="ph"><b>${dk.name}</b><span>${row.mastered}/${row.total} 穴已掌握・${row.pct}%</span></div>${bar(row)}`;
    box.appendChild(d);
  });
  const sel = {}; db.settings.decks.forEach(id=>{ if(DECK_CODES[id]) sel[id]=DECK_CODES[id]; });
  const all = overall(db, sel);
  const t=el('div','prow total');
  t.innerHTML=`<div class="ph"><b>所選牌組總計</b><span>${all.mastered}/${all.total}・${all.pct}%｜待確認 ${all.pending}｜未掌握 ${all.unmastered}</span></div>${bar(all)}`;
  box.appendChild(t);
}

const TYPE_ORDER = ['name2loc','loc2name','meridian','wushu','quickfind','part2name','groupmember','alias2name','plan'];
const TYPE_NAME = {name2loc:'名稱→定位', loc2name:'定位→名稱', meridian:'歸經', wushu:'五輸角色', quickfind:'口訣', part2name:'部位→穴名', groupmember:'穴組成員', alias2name:'別名→穴名', plan:'針方主穴'};
let WF = 'all';   // 錯題本題型篩選
/* 錯題分析：題型排行、部位排行、錯誤新鮮度、連錯清單 */
function wrongStats(rows, deckOf){
  const box = el('div','card');
  if(!rows.length) return box;
  box.style.margin = '8px 0';
  const byType = {}, byDeck = {}, age = {'今天':0,'1–3 天':0,'4–7 天':0,'8 天以上':0};
  let lapsesAll = 0;
  rows.forEach(r=>{
    lapsesAll += r.lapses;
    r.types.forEach(([t,n])=>{ byType[t] = (byType[t]||0) + n; });
    const dk = deckOf[r.code] || '未分組';
    byDeck[dk] = (byDeck[dk]||0) + r.lapses;
    const g = r.lastWrong ? diffDays(r.lastWrong, DATE) : 99;
    if(g <= 0) age['今天']++;
    else if(g <= 3) age['1–3 天']++;
    else if(g <= 7) age['4–7 天']++;
    else age['8 天以上']++;
  });
  const top = (o,k=4,conv=(x=>x)) => Object.entries(o).sort((a,b)=>b[1]-a[1]).slice(0,k).map(([n,v])=>`${conv(n)} ${v}`).join('｜') || '—';
  const rep = rows.filter(r=>r.lapses>=2).sort((a,b)=>b.lapses-a.lapses);
  box.appendChild(el('div','', `<b>錯題分析</b>　共 ${rows.length} 穴・累計答錯 ${lapsesAll} 次`));
  box.appendChild(el('div','', `<b>最常錯的題型</b>：${top(byType,4,t=>TYPE_NAME[t]||t)}`));
  box.appendChild(el('div','', `<b>最常錯的部位</b>：${top(byDeck)}`));
  box.appendChild(el('div','', `<b>上次答錯距今</b>：${Object.entries(age).map(([k,v])=>`${k} ${v}`).join('｜')}`));
  box.appendChild(el('div','', `<b>累計錯 2 次以上</b>：${rep.length ? rep.slice(0,10).map(r=>`${NAME[r.code]||r.code}（${r.lapses}）`).join('、') + (rep.length>10?' 等':'') : '無'}`));
  return box;
}
function renderWrong(){
  const box = document.getElementById('wrongbox'); if(!box) return;
  const allRows = wrongBook(db).filter(r => CARDS.some(c => c.code === r.code));
  const deckName = {}; DECKS.forEach(d => deckName[d.id] = d.name);
  const deckOf = {}; CARDS.forEach(c => { if(!deckOf[c.code]) deckOf[c.code] = deckName[c.deck] || ''; });
  box.innerHTML = '';
  if(!allRows.length){
    box.innerHTML = '<div class="sub">目前沒有錯題。答錯的穴會自動收進這裡，之後可以只練這批。</div>';
    return;
  }
  // 題型篩選列
  const tset = {};
  allRows.forEach(r => r.types.forEach(([t,n]) => { tset[t] = (tset[t]||0) + n; }));
  const tl = Object.keys(tset).sort((a,b)=>tset[b]-tset[a]);
  if (WF !== 'all' && !tset[WF]) WF = 'all';
  const rows = WF === 'all' ? allRows : allRows.filter(r => r.types.some(([t]) => t === WF));
  const sel = el('div','chips');
  const mk = (id, label, n) => {
    const c = el('button','btn' + (WF===id?'':' ghostb'), label + (n!=null?` ${n}`:''));
    c.onclick = ()=>{ WF = id; renderWrong(); };
    return c;
  };
  sel.appendChild(mk('all','全部', allRows.length));
  tl.forEach(t => sel.appendChild(mk(t, TYPE_NAME[t]||t, tset[t])));
  box.appendChild(sel);
  box.appendChild(el('div','sub', `符合條件 ${rows.length} 穴（共 ${allRows.length} 穴有錯題）；練熟可按右側 × 移出。`));
  box.appendChild(wrongStats(rows, deckOf));
  const list = el('div','chips');
  rows.slice(0,40).forEach(r=>{
    const tp = r.types.map(([t,n])=>`${TYPE_NAME[t]||t}×${n}`).join('、');
    const chip = el('span','chip due', `${NAME[r.code]||r.code}<i>錯 ${r.lapses} 次・${r.lastWrong}${tp?'・'+tp:''}</i>`);
    const x = el('b','x','×');
    x.title = '移出錯題本';
    x.onclick = (e)=>{ e.stopPropagation(); clearWrong(db, r.code); saveAll(); renderWrong(); };
    chip.appendChild(x);
    list.appendChild(chip);
  });
  box.appendChild(list);
  const row = el('div','brow');
  const b1 = el('button','btn','只練這批錯題（前 10 穴）');
  b1.onclick = ()=> startQuiz(rows.slice(0,10).map(r=>r.code), 'wrong');
  const b3 = el('label','btn ghostb','匯入錯題 JSON');
  b3.setAttribute('for','impwrong');
  const b4 = el('button','btn ghostb','備份錯題 JSON');
  b4.onclick = () => exportWrong();
  const b2 = el('button','btn ghostb','匯出錯題清單 CSV');
  b2.onclick = ()=>{
    const head = ['穴名','穴碼','牌組','錯次','最近答錯','題型分布','目前狀態'];
    const lines = rows.map(r=>[NAME[r.code]||r.code, r.code, deckOf[r.code]||'', r.lapses, r.lastWrong,
      r.types.map(([t,n])=>`${TYPE_NAME[t]||t}×${n}`).join(' '), r.state].map(v=>`"${String(v).replace(/"/g,'""')}"`).join(','));
    download('acu-wrong-'+DATE+'.csv', '\ufeff'+[head.join(',')].concat(lines).join('\n'), 'text/csv;charset=utf-8');
  };
  row.appendChild(b1); row.appendChild(b2); row.appendChild(b4); row.appendChild(b3);
  box.appendChild(row);
}
function renderTypes(){
  const box = document.getElementById('typebar'); if(!box) return;
  if(!db.settings.quizTypes) db.settings.quizTypes = [];
  box.innerHTML = '';
  const mk = (label, val)=>{
    const on = val ? db.settings.quizTypes.length===1 && db.settings.quizTypes[0]===val : db.settings.quizTypes.length===0;
    const b = el('button','pill'+(on?' on':''), label);
    b.onclick = ()=>{ db.settings.quizTypes = val ? [val] : []; saveAll(); renderTypes(); };
    box.appendChild(b);
  };
  mk('不限（五型混出）', null);
  TYPE_ORDER.forEach(t=>mk(TYPE_NAME[t], t));
}

/* ── 模擬考 ── */
let mock = null, mockTimerId = null;
/* 最近成績 */
function renderMockHistory(){
  const box=document.getElementById('mockhist'); if(!box) return;
  const list=(db.mock||[]).slice(-6).reverse();
  if(!list.length){ box.innerHTML='<div class="sub">還沒有模擬考紀錄。考一次就會存在這裡。</div>'; return; }
  const rows=list.map(m=>`<tr><td>${m.date}</td><td>${m.right}/${m.n}</td><td>${Math.round(m.right/m.n*100)}%</td><td>${fmtDur(m.secs)}</td></tr>`).join('');
  box.innerHTML=`<table class="dt"><thead><tr><th>日期</th><th>得分</th><th>正確率</th><th>用時</th></tr></thead><tbody>${rows}</tbody></table>`;
}

/* 考前 20 穴：錯次多、逾期久者優先，只在所選牌組內挑 */
function examTop(codes, n){
  const todayStr = DATE;
  const scored = codes.map(code=>{
    const c = get(db, code);
    const overdue = c.due ? diffDays(c.due, todayStr) : 0;
    let score = (c.lapses||0)*3 + Math.max(0, overdue) + (c.state===STATE.NEW ? 1 : 0);
    if(c.state===STATE.MASTERED && !overdue) score -= 2;
    return { code, score };
  });
  scored.sort((a,b)=> b.score-a.score);
  return scored.slice(0, n).map(x=>x.code);
}

function fmtDur(sec){ const m=Math.floor(sec/60), s2=sec%60; return (m<10?'0':'')+m+':'+(s2<10?'0':'')+s2; }

function startMock(ncodes, givenCodes){
  const codes = givenCodes ? givenCodes.slice(0, ncodes) : shuffle(selectedCodes()).slice(0, ncodes);
  if(codes.length < 5){ alert('所選牌組的穴太少，先多勾幾個牌組'); return; }
  const allowedCards = CARDS.filter(c => db.settings.decks.indexOf(c.deck) >= 0);
  const groups=[]; for(let i=0;i<codes.length;i+=5) groups.push(codes.slice(i,i+5));
  const qs=[];
  groups.forEach(g=>{ buildGroup(allowedCards, g, db, DATE, g.length, Math.random, db.settings.quizTypes).forEach(q=>qs.push(q)); });
  if(!qs.length){ alert('這些穴目前出不了題（可能缺定位句）。換牌組或取消題型限制。'); return; }
  mock = { qs, started: Date.now(), submitted:false };
  document.getElementById('learnwrap').style.display='none';
  document.getElementById('mockbar').style.display='none';
  document.getElementById('mocktimer').style.display='block';
  document.getElementById('mocksubmit').style.display='inline-block';
  document.getElementById('mockresult').textContent='';
  const list=document.getElementById('mocklist'); list.innerHTML='';
  qs.forEach((q,i)=>{
    const box=el('div','q');
    box.innerHTML=`<div class="qhead">第 ${i+1} 題・${TYPE_NAME[q.type]||q.type}</div><div class="stem">${q.stem}</div><div class="opts"></div><div class="exp"><div class="body"></div></div>`;
    const opts=box.querySelector('.opts');
    q.options.forEach((o,j)=>{
      const o2=el('div','opt',`<span class="k">${'ABCD'[j]}</span><span>${o}</span>`);
      o2.onclick=()=>{ if(mock.submitted) return; [...opts.children].forEach(x=>x.classList.remove('sel')); o2.classList.add('sel'); q.selected=j; };
      opts.appendChild(o2);
    });
    box._q=q; list.appendChild(box);
  });
  clearInterval(mockTimerId);
  mockTimerId = setInterval(()=>{
    if(!mock) return;
    document.getElementById('mocktimer').textContent = '已用時間 '+fmtDur(Math.floor((Date.now()-mock.started)/1000));
  }, 1000);
  document.getElementById('mocktimer').textContent = '已用時間 00:00';
  location.hash='mocksec';
}

function submitMock(){
  if(!mock || mock.submitted) return;
  mock.submitted = true;
  const secs = Math.floor((Date.now()-mock.started)/1000);
  clearInterval(mockTimerId);
  let right=0; const results=[]; const wrongs=[];
  document.querySelectorAll('#mocklist .q').forEach(box=>{
    const q=box._q;
    [...box.querySelectorAll('.opt')].forEach((o2,j)=>{ o2.classList.remove('sel'); if(j===q.answerIndex) o2.classList.add('right'); if(q.selected===j&&j!==q.answerIndex) o2.classList.add('wrong'); });
    if(q.selected===q.answerIndex) right++;
    else {
      wrongs.push(NAME[q.code]||q.code);
      const body=box.querySelector('.exp .body');
      body.textContent='你選了 '+(q.selected==null?'（未作答）':'ABCD'[q.selected]+'。')+'\n\n'+q.explain;
      box.querySelector('.exp').style.display='block';
    }
    results.push({code:q.code, correct:q.selected===q.answerIndex, type:q.type});
  });
  submitGroup(db, results, DATE);
  db.mock = db.mock || [];
  db.mock.push({ date:DATE, n:results.length, right, secs });
  if(db.mock.length>30) db.mock = db.mock.slice(-30);
  saveAll();
  const n=results.length, pct=Math.round(right/n*100);
  document.getElementById('mockresult').innerHTML =
    `得分 <b>${right} / ${n}</b>（${pct}%）・用時 ${fmtDur(secs)}・平均 ${Math.round(secs/n)} 秒/題` +
    (wrongs.length? `<br>錯題 ${wrongs.length} 穴：${wrongs.slice(0,12).join('、')}${wrongs.length>12?' 等':''}` : '<br>全對。');
  document.getElementById('mocksubmit').style.display='none';
  document.getElementById('mockbar').style.display='';
  renderProgress(); renderReview(); renderWrong(); renderMockHistory();
}

/* ── 逐穴明細：狀態／階梯／下次到期／錯次 ── */
let detailSort = 'due';
function renderDetail(){
  const box = document.getElementById('detailbox'); if(!box) return;
  const codes = selectedCodes();
  const rows = codes.map(code=>{
    const c = get(db, code);
    return { code, name:NAME[code]||code, state:c.state, stage:c.stage||0,
             due:c.due||'', lapses:c.lapses||0 };
  });
  if(detailSort==='due'){
    rows.sort((a,b)=> (a.due||'9999').localeCompare(b.due||'9999') || b.lapses-a.lapses);
  } else if(detailSort==='wrong'){
    rows.sort((a,b)=> b.lapses-a.lapses || (a.due||'9999').localeCompare(b.due||'9999'));
  } else {
    rows.sort((a,b)=> a.name.localeCompare(b.name,'zh-Hant'));
  }
  const cnt = {未掌握:0, 待確認:0, 已掌握:0};
  rows.forEach(r=>cnt[r.state]=(cnt[r.state]||0)+1);
  box.innerHTML = `<div class="sub">所選牌組 ${rows.length} 穴：未掌握 ${cnt['未掌握']}／待確認 ${cnt['待確認']}／已掌握 ${cnt['已掌握']}</div>`;

  const bar2 = el('div','brow');
  [['due','按到期日'],['wrong','按錯次'],['name','按穴名']].forEach(([k,label])=>{
    const b = el('button','pill'+(detailSort===k?' on':''), label);
    b.onclick = ()=>{ detailSort=k; renderDetail(); };
    bar2.appendChild(b);
  });
  const ex = el('button','btn ghostb','匯出明細 CSV');
  ex.onclick = ()=>{
    const head = ['穴名','穴碼','狀態','階梯','下次到期','錯次'];
    const lines = rows.map(r=>[r.name,r.code,r.state,r.stage||'-',r.due||'-',r.lapses].map(v=>`"${String(v).replace(/"/g,'""')}"`).join(','));
    download('acu-detail-'+DATE+'.csv','\ufeff'+[head.join(',')].concat(lines).join('\n'),'text/csv;charset=utf-8');
  };
  bar2.appendChild(ex);
  box.appendChild(bar2);

  const det = document.createElement('details');
  const sum = document.createElement('summary');
  sum.textContent = '展開逐穴表（' + rows.length + ' 穴）';
  det.appendChild(sum);
  const tb = el('table','dt');
  tb.innerHTML = '<thead><tr><th>穴名</th><th>狀態</th><th>階梯</th><th>下次到期</th><th>錯次</th></tr></thead>';
  const body = document.createElement('tbody');
  rows.forEach(r=>{
    const tr = document.createElement('tr');
    const cls = r.state==='已掌握' ? 'ok' : (r.lapses>0 ? 'bad' : '');
    if(cls) tr.className = cls;
    tr.innerHTML = `<td>${r.name}</td><td>${r.state}</td><td>${r.stage?('第'+(r.stage+1)+'階'):'-'}</td><td>${r.due||'-'}</td><td>${r.lapses||'-'}</td>`;
    body.appendChild(tr);
  });
  tb.appendChild(body); det.appendChild(tb); box.appendChild(det);
}

function dueList(){
  const allowed = new Set(selectedCodes());
  return dueToday(db, DATE).filter(x => allowed.has(x.code));
}
function renderReview(){
  const box=document.getElementById('reviewbody'); box.innerHTML='';
  const list=dueList();
  const overdue = list.filter(x=>x.overdue>0).length;
  box.innerHTML = list.length
    ? `<div class="sub">今天到期 ${list.length} 穴${overdue?`（逾期 ${overdue}）`:''}，先複習再學新卡。</div>`
    : '<div class="sub">今天沒有到期複習。</div>';
  if(list.length){
    const chips=el('div','chips');
    list.slice(0,30).forEach(x=>{
      const label = x.state===STATE.MASTERED ? `第${x.stage+1}階` : '確認';
      chips.appendChild(el('span','chip due', `${NAME[x.code]||x.code}<i>${label}</i>`));
    });
    box.appendChild(chips);
    const b=el('button','btn','開始複習（'+Math.min(list.length,10)+' 穴）');
    b.onclick=()=>startQuiz(list.slice(0,10).map(x=>x.code), 'review');
    box.appendChild(b);
  }
}

function renderLearn(){
  const codes = selectedCodes().filter(c => get(db,c).state===STATE.NEW && !((db.daily[DATE]&&db.daily[DATE].new)||[]).includes(c));
  const take = codes.slice(0, db.settings.quota);
  const box=document.getElementById('learnbody'); box.innerHTML='';
  if(!db.settings.decks.length){ box.innerHTML='<div class="sub">還沒勾牌組。先在上面勾至少一個，才會出今日新卡。</div>'; return; }
  if(!take.length){ box.innerHTML='<div class="sub">所選牌組的未掌握卡都學過了，或今天已排完。換牌組或加張數再試。</div>'; return; }
  box.innerHTML=`<div class="sub">今天要學 ${take.length} 張（配額 ${db.settings.quota}）</div>`;
  const list=el('div','chips');
  take.forEach(c=>list.appendChild(el('span','chip', NAME[c]||c)));
  box.appendChild(list);
  const b=el('button','btn','開始記卡（正面／背面）');
  b.onclick=()=>{ openBrowse(take); };
  box.appendChild(b);
}

/* ── 記卡瀏覽：正面↔背面，可上一張／下一張，無限循環，直到按「已學習」── */
let browse = { codes:[], cards:[], i:0, flipped:false };
const CARDS_BY_CODE = {}; CARDS.forEach(c=>{ (CARDS_BY_CODE[c.code]=CARDS_BY_CODE[c.code]||[]).push(c); });

function openBrowse(codes){
  browse = { codes, cards: [], i:0, flipped:false };
  // ★ 只取「勾選牌組」內的卡，不要把同穴其他牌組的卡混進來
  const allowed = CARDS.filter(c => db.settings.decks.indexOf(c.deck) >= 0);
  codes.forEach(code=>{ allowed.filter(c=>c.code===code).forEach(c=>browse.cards.push(c)); });
  document.getElementById('learnwrap').style.display='none';
  document.getElementById('browsewrap').style.display='block';
  renderBrowse();
}
function renderBrowse(){
  const c = browse.cards[browse.i]; if(!c) return;
  document.getElementById('browseinfo').textContent =
    `第 ${browse.i+1} / ${browse.cards.length} 張｜${browse.codes.length} 穴｜切角 ${c.angle}`;
  const card = document.getElementById('bcard');
  card.innerHTML = browse.flipped
    ? `<div class="fl">背面</div><div class="btext">${c.back||''}</div>`
    : `<div class="fl">正面</div><div class="btext big">${c.front||c.name}</div>`;
  if(c.extra || c.caution || (browse.flipped && c.alt)){
    const rows=[];
    if(c.extra) rows.push(c.extra);
    if(c.caution) rows.push('⚠ '+c.caution);
    if(browse.flipped && c.alt && c.alt.loc) rows.push('〈另一來源〉'+c.alt.src+'作「'+c.alt.loc+'」；兩說並存，未作取捨。');
    const extra = browse.flipped ? `<div class="bextra">${rows.join('<br>')}</div>` : '';
    card.innerHTML += extra;
  }
  const link = document.getElementById('blink');
  if(c.link){ link.style.display='inline-block'; link.href=c.link; link.textContent='在 3D 站看位置'; }
  else link.style.display='none';
  card.dataset.flipped = browse.flipped ? '1':'0';
}
function goBrowse(step){ browse.i = (browse.i + step + browse.cards.length) % browse.cards.length; browse.flipped=false; renderBrowse(); }

document.addEventListener('change', e=>{
  if(e.target.id==='impprog' && e.target.files[0]) importProgress(e.target.files[0]);
  if(e.target.id==='impwrong' && e.target.files[0]) importWrong(e.target.files[0]);
});

document.addEventListener('click', e=>{
  if(e.target.id==='mocksubmit') submitMock();
  if(e.target.id==='examtop'){ const codes=examTop(selectedCodes(), 20); if(!codes.length){ alert('所選牌組沒有穴可挑'); } else startMock(codes.length, codes); }
  if(e.target.id==='mockback'){ mock=null; clearInterval(mockTimerId); document.getElementById('mocksec').scrollIntoView(); }
  if(e.target.id==='expprog') exportProgress();
  if(e.target.id==='expwrong') exportWrong();
  if(e.target.id==='exanki') exportAnki();
  if(e.target.id==='exankiAll') exportAnki(true);
  if(e.target.closest('#bcard')){ browse.flipped = !browse.flipped; renderBrowse(); }
  if(e.target.id==='bprev') goBrowse(-1);
  if(e.target.id==='bnext') goBrowse(1);
  if(e.target.id==='blearn'){ markLearned(db, browse.codes, DATE); saveAll(); startQuiz(browse.codes); }
});

let queue=[], gi=0, answered={};
let quizMode='learn';
function startQuiz(codes, mode='learn'){ quizMode=mode;
  const groups=[]; for(let i=0;i<codes.length;i+=5) groups.push(codes.slice(i,i+5));
  // 出題與干擾項也只用勾選牌組內的卡，避免選項冒出別牌組的穴
  const allowedCards = CARDS.filter(c => db.settings.decks.indexOf(c.deck) >= 0);
  queue = groups.map(g=>buildGroup(allowedCards, g, db, DATE, Math.min(5,g.length), Math.random, db.settings.quizTypes));
  gi=0; answered={};
  document.getElementById('quizwrap').style.display='block';
  document.getElementById('browsewrap').style.display='none';
  document.getElementById('learnwrap').style.display='none';
  renderGroup();
}

function renderGroup(){
  const list=document.getElementById('quizlist'); list.innerHTML='';
  const g=queue[gi]||[];
  document.getElementById('quiztitle').textContent=`第 ${gi+1} / ${queue.length} 組・${g.length} 題`;
  g.forEach((q,i)=>{
    const box=el('div','q');
    box.innerHTML=`<div class="qhead">第 ${i+1} 題・${TYPE_NAME[q.type]||'題目'}</div><div class="stem">${q.stem}</div><div class="opts"></div><div class="exp"><button>AI 解析</button><div class="body"></div></div>`;
    const opts=box.querySelector('.opts');
    q.options.forEach((o,j)=>{
      const o2=el('div','opt',`<span class="k">${'ABCD'[j]}</span><span>${o}</span>`);
      o2.onclick=()=>{ if(box.dataset.sub) return; [...opts.children].forEach(x=>x.classList.remove('sel')); o2.classList.add('sel'); q.selected=j; };
      opts.appendChild(o2);
    });
    box._q=q; list.appendChild(box);
  });
  document.getElementById('result').textContent='';
  document.getElementById('next').style.display='none';
  document.getElementById('submit').style.display='inline-block';
}

document.addEventListener('click', e=>{
  if(e.target.id==='submit'){
    let right=0; const results=[];
    [...document.querySelectorAll('#quizlist .q')].forEach(box=>{
      const q=box._q; box.dataset.sub='1';
      [...box.querySelectorAll('.opt')].forEach((o2,j)=>{ o2.classList.remove('sel'); if(j===q.answerIndex) o2.classList.add('right'); if(q.selected===j&&j!==q.answerIndex) o2.classList.add('wrong'); });
      if(q.selected===q.answerIndex) right++;
      else {
        const body=box.querySelector('.exp .body');
        body.textContent='你選了 '+(q.selected==null?'（未作答）':'ABCD'[q.selected]+'。')+String.fromCharCode(10,10)+q.explain;
        box.querySelector('.exp').style.display='block';
        const btn=box.querySelector('.exp button');
        btn.onclick=()=>{ body.style.display='block'; btn.style.display='none'; };
      }
      results.push({code:q.code, correct:q.selected===q.answerIndex, type:q.type});
    });
    submitGroup(db, results, DATE); results.forEach(r=>{ if(!r.correct){} }); saveAll();
    document.getElementById('result').textContent=`答對 ${right} / ${results.length}（答錯的題可按 AI 解析）`;
    document.getElementById('submit').style.display='none';
    document.getElementById('next').style.display='inline-block';
    document.getElementById('next').textContent = (gi+1<queue.length) ? '下一組' : '完成，回今日頁';
    renderProgress(); renderReview(); renderWrong();
  }
  if(e.target.id==='next'){
    if(gi+1<queue.length){ gi++; renderGroup(); }
    else { document.getElementById('quizwrap').style.display='none'; document.getElementById('browsewrap').style.display='none'; document.getElementById('learnwrap').style.display='block'; renderAll(); }
  }
});

/* ── 匯出／匯入 ── */
function download(name, text, mime){
  const blob = new Blob([text], {type: mime||'text/plain;charset=utf-8'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(()=>URL.revokeObjectURL(a.href), 1000);
}
function exportProgress(){
  download('acu-srs-'+DATE+'.json', exportJSON(db), 'application/json');
}
function importProgress(file){
  const fr=new FileReader();
  fr.onload=()=>{
    try{
      const next=importJSON(String(fr.result));
      Object.keys(next.cards).forEach(k=>db.cards[k]=next.cards[k]);
      db.daily=Object.assign({}, db.daily, next.daily||{});
      if(next.quota) db.quota=next.quota;
      if(next.settings&&next.settings.decks&&next.settings.decks.length) db.settings=next.settings;
      saveAll(); renderAll();
      alert('已匯入 '+Object.keys(next.cards).length+' 穴的進度');
    }catch(err){ alert('匯入失敗：'+err.message); }
  };
  fr.readAsText(file);
}
/* 錯題備份：只帶錯題欄位（lapses／lastWrong／wrong），跨裝置合併取較重者 */
function exportWrong(){
  const rows = wrongBook(db).map(r=>({code:r.code, lapses:r.lapses, lastWrong:r.lastWrong,
    wrong:Object.fromEntries(r.types)}));
  download('acu-wrong-'+DATE+'.json', JSON.stringify({v:1, kind:'acu-wrong', exportedAt:new Date().toISOString(), rows}, null, 1), 'application/json');
}
function mergeWrong(payload){
  if(!payload || payload.kind!=='acu-wrong' || !Array.isArray(payload.rows)) throw new Error('不是錯題備份檔');
  let n = 0;
  payload.rows.forEach(r=>{
    if(!r || !r.code) return;
    const c = cardOf(db, r.code);
    const before = c.lapses||0;
    c.lapses = Math.max(c.lapses||0, r.lapses||0);
    if(r.lastWrong && (!c.lastWrong || r.lastWrong > c.lastWrong)) c.lastWrong = r.lastWrong;
    const w = Object.assign({}, c.wrong||{});
    Object.entries(r.wrong||{}).forEach(([t,k])=>{ w[t] = (w[t]||0) + (k||0); });
    c.wrong = w;
    if(c.lapses > before) n++;
  });
  return n;
}
function importWrong(file){
  const fr = new FileReader();
  fr.onload = ()=>{
    try{
      const n = mergeWrong(JSON.parse(String(fr.result)));
      saveAll(); renderWrong(); renderProgress();
      alert('已合併錯題：'+n+' 穴有新增錯次');
    }catch(err){ alert('錯題匯入失敗：'+err.message); }
  };
  fr.readAsText(file);
}
/* Anki：正面<TAB>背面<TAB>標籤；只匯出所選牌組，牌組名做成標籤 */
function exportAnki(all){
  const allowed = all ? CARDS : CARDS.filter(c=>db.settings.decks.indexOf(c.deck)>=0);
  const deckName = {}; DECKS.forEach(d=>deckName[d.id]=d.name);
  const clean = t => String(t||'').replace(/\t/g,' ').replace(/\r?\n/g,'<br>');
  const rows = allowed.map(c=>{
    const tag = 'acu::'+String(deckName[c.deck]||c.deck).replace(/[・\s]/g,'_');
    return [clean(c.front||c.name), clean(c.back), tag].join('\t');
  });
  download('anki-acu-'+(all?'all':'sel')+'-'+DATE+'.txt', rows.join('\n'), 'text/tab-separated-values;charset=utf-8');
}

function renderMockBar(){
  const box=document.getElementById('mockbar'); if(!box) return;
  box.innerHTML='';
  [20,30,50].forEach(n=>{
    const b=el('button','pill',`考 ${n} 題`);
    b.onclick=()=>startMock(n);
    box.appendChild(b);
  });
}
function renderAll(){ renderSettings(); renderProgress(); renderDetail(); renderReview(); renderLearn(); renderTypes(); renderWrong(); renderMockBar(); renderMockHistory(); }
renderAll();
"""

html = """<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>抽卡・今日學習</title>
<style>
:root{--ink:#1b2430;--sub:#5b6675;--line:#dde3ea;--bg:#f4f6f9;--acc:#2a6f5b;--warn:#b4472f}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.7 "Noto Sans TC",system-ui,sans-serif}
.wrap{max-width:780px;margin:0 auto;padding:20px 14px 70px}
h1{font-size:19px;margin:0 0 2px}.sec{margin:18px 0}
.sec h2{font-size:15px;margin:0 0 8px;color:var(--acc)}
.sub{color:var(--sub);font-size:13px}
.pill{border:1px solid var(--line);background:#fff;border-radius:999px;padding:6px 12px;margin:0 6px 6px 0;cursor:pointer;font-size:14px}
.pill.on{background:var(--acc);color:#fff;border-color:var(--acc)}
.deck{display:flex;align-items:center;gap:8px;border:1px solid var(--line);background:#fff;border-radius:10px;padding:8px 10px;margin:0 0 6px;cursor:pointer}
.deck.on{border-color:var(--acc);background:#f2f8f5}
.deck input{accent-color:var(--acc)}
.dn{flex:1;font-size:14px}.dc{color:var(--sub);font-size:12px}
.prow{background:#fff;border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin-bottom:8px}
.ph{display:flex;justify-content:space-between;gap:10px;font-size:13px}.ph b{font-size:14px}
.bar{display:flex;height:8px;background:#eef1f5;border-radius:6px;overflow:hidden;margin-top:6px}
.bar i{display:block;height:100%}.bar .m{background:var(--acc)}.bar .p{background:#d9a441}.bar .n{background:#c3ccd6}
.total{background:#fbfcfd;border-color:#b9c4cf}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 10px}
.chip{background:#fff;border:1px solid var(--line);border-radius:999px;padding:3px 10px;font-size:13px}
.chip.due{border-color:#d9a441;background:#fffaf0}
.chip i{font-style:normal;color:#a2762a;font-size:11px;margin-left:4px}
.chip .x{display:inline-block;margin-left:6px;color:#b8543f;cursor:pointer;font-weight:700;font-style:normal}
details summary{cursor:pointer;color:var(--sub);font-size:13px;margin:8px 0}
table.dt{width:100%;border-collapse:collapse;font-size:13px}
table.dt th,table.dt td{border-bottom:1px solid var(--line);padding:5px 6px;text-align:left}
table.dt th{background:#fbf6e9;font-weight:600}
table.dt tr.ok td{color:#3f7a4f}table.dt tr.bad td{color:#b8543f}
.btn{background:var(--acc);color:#fff;border:0;border-radius:10px;padding:10px 16px;font-size:15px;cursor:pointer;margin-top:8px}
.hint{font-size:13px;color:#7a8696;background:#fffdf3;border:1px dashed #e3d9b8;border-radius:9px;padding:7px 10px;margin:6px 0 10px}
.bcard{background:#fff;border:1px solid var(--line);border-radius:16px;padding:22px 18px;margin:8px 0 10px;min-height:130px;cursor:pointer;user-select:none}
.bcard .fl{font-size:12px;color:var(--sub);margin-bottom:8px}
.bcard .btext{font-size:16px;line-height:1.8;white-space:pre-wrap}
.bcard .btext.big{font-size:21px;font-weight:600;text-align:center;padding:18px 0}
.bcard .bextra{margin-top:12px;padding-top:10px;border-top:1px dashed var(--line);color:var(--sub);font-size:13px;line-height:1.8}
.brow{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.ghostb{background:#fff;color:var(--acc);border:1px solid var(--acc);border-radius:10px;padding:9px 14px;font-size:14px;cursor:pointer;text-decoration:none}
.q{background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin:12px 0}
.qhead{font-size:12px;color:var(--sub);margin-bottom:4px}
.stem{font-weight:600;margin-bottom:8px}
.opt{display:flex;gap:9px;border:1px solid var(--line);border-radius:9px;padding:9px 11px;margin:7px 0;cursor:pointer}
.opt.sel{border-color:var(--acc);background:#f2f8f5}
.opt.right{border-color:var(--acc);background:#e8f4ee}
.opt.wrong{border-color:var(--warn);background:#fbeeea}
.opt .k{font-weight:700;width:16px;flex:0 0 16px}
.exp{display:none;margin-top:8px}.exp button{background:var(--warn);color:#fff;border:0;border-radius:8px;padding:7px 12px;font-size:13px;cursor:pointer}
.exp .body{display:none;margin-top:8px;background:#fff8f3;border-left:3px solid var(--warn);padding:9px 11px;white-space:pre-wrap;font-size:13px;border-radius:8px}
.langsw{display:inline-flex;border:1px solid var(--line);border-radius:9px;overflow:hidden;vertical-align:middle;margin-left:8px}
.langsw button{border:0;background:#fffdf5;padding:5px 10px;font-family:inherit;font-size:13px;color:var(--sub);cursor:pointer}
.langsw button.on{background:var(--acc);color:#fff}
</style></head><body><div class="wrap">
<h1>抽卡・今日學習<span class="langsw" id="langsw"><button type="button" data-lang="hant">繁</button><button type="button" data-lang="hans">簡</button></span></h1><div class="sub">勾牌組、選張數 → 學完按「已學習」→ 即時出題 → 答錯可按 AI 解析</div>

<div class="sec" id="learnwrap">
  <h2>① 每天學幾張</h2><div id="quota"></div>
  <h2>② 要學哪些牌組</h2><div id="decks"></div>
</div>

<div class="sec">
  <h2>③ 進度</h2><div id="progress"></div>
</div>

<div class="sec" id="detailsec">
  <h2>③-2 逐穴明細</h2>
  <div id="detailbox"></div>
</div>
<div class="sec" id="review">
  <h2>④ 今日到期複習</h2>
  <div id="reviewbody"></div>
</div>

<div class="sec" id="learn">
  <h2>⑤ 今日新卡</h2>
  <div id="learnbody"></div>
</div>




<div class="sec" id="typesec">
  <h2>⑤-1 題型專練</h2>
  <div id="typebar"></div>
  <div class="sub" style="margin-top:6px">只考某一種題型（例：只練「名稱→定位」）。設為「不限」則五型混出。</div>
</div>
<div class="sec" id="wrongsec">
  <h2>⑤-2 錯題本</h2>
  <div id="wrongbox"></div>
</div>


<div class="sec" id="browsewrap" style="display:none">
  <h2>⑥ 記卡（正面↔背面，循環）</h2>
  <div class="sub" id="browseinfo"></div>
  <div class="hint">點一下卡片，就翻到另一面（正面 ↔ 背面）；看幾輪都可以，想停就按下面的「已學習」。</div>
  <div class="bcard" id="bcard"></div>
  <div class="brow">
    <button class="btn ghostb" id="bprev">上一張</button>
    <button class="btn ghostb" id="bnext">下一張</button>
    <a class="btn ghostb" id="blink" target="_blank" rel="noopener" style="display:none"></a>
    <button class="btn" id="blearn">已學習，開始出題</button>
  </div>
</div>
<div class="sec" id="mocksec">
  <h2>⑦-1 模擬考（計時・一次交卷）</h2>
  <div id="mockbar"></div>
  <div class="sub" id="mockinfo">從所選牌組隨機抽題，中途不給答案；交卷後才計分與解析。錯題會自動進錯題本。</div>
  <div id="mocktimer" class="sub" style="display:none"></div>
  <div id="mocklist"></div>
  <button class="btn" id="mocksubmit" style="display:none">交卷計分</button>
  <div class="sub" id="mockresult"></div>
  <div class="brow" style="margin-top:10px">
    <button class="btn ghostb" id="examtop">考前衝刺（挑 20 穴）</button>
  </div>
  <div id="mockhist"></div>
</div>
<div class="sec">
  <h2>⑧ 備份與匯出</h2>
  <div class="brow">
    <button class="btn ghostb" id="expprog">匯出進度 JSON</button>
    <label class="btn ghostb" for="impprog">匯入進度 JSON</label>
    <input type="file" id="impprog" accept=".json,application/json" style="display:none">
    <input type="file" id="impwrong" accept=".json,application/json" style="display:none">
    <button class="btn ghostb" id="expsrs" style="display:none"></button>
    <button class="btn ghostb" id="exanki">匯出 Anki（所選牌組）</button>
    <button class="btn ghostb" id="exankiAll">匯出 Anki（全部）</button>
  </div>
  <div class="sub" style="margin-top:6px">Anki 檔為「正面→背面→標籤」三欄 Tab 分隔；匯入 Anki 時選 Basic、分隔符 Tab、關閉 HTML 亦可。</div>
</div>

<div class="sec" id="quizwrap" style="display:none">
  <h2 id="quiztitle">⑦ 出題</h2><div id="quizlist"></div>
  <button class="btn" id="submit">交卷</button>
  <button class="btn" id="next" style="display:none">下一組</button>
  <div class="sub" id="result"></div>
</div>
</div>
<script src="data/cards-data.js"></script>
<script>
__DATA__
__SRS__
const SRS = { questionHistory, pickType, tooSimilar, recordQuestion };
__QUIZ__
function start(){
__UI__
}
__BOOT__
</script></body></html>"""

html = html.replace('__SRS__', mod('srs.js'))
html = html.replace('__QUIZ__', mod('quiz.js'))
html = html.replace('__UI__', UI)
demo_html = html.replace('__DATA__', 'const CARDS = ' + json.dumps(cards, ensure_ascii=False) + '.cards;\nconst DECKS = ' + json.dumps(decks, ensure_ascii=False) + ';')
demo_html = demo_html.replace('__BOOT__', 'start();')
(site/'quiz_demo.html').write_text(demo_html, encoding='utf-8')

live_html = html.replace('__DATA__', '''
const __B = window.__ACU_DATA__ || {};
const __LANG = (localStorage.getItem('acuLang') === 'hans') ? 'hans' : 'hant';
const BUNDLE = __B[__LANG] || __B.hant || __B || {cards:[],decks:[]};
const CARDS = BUNDLE.cards || [];
const DECKS = BUNDLE.decks || [];

/* 繁→簡字表（建置期算好，只含會變的字） */
const HM = window.__ACU_HANSMAP__ || {};
function hansify(root){
  if (__LANG !== 'hans' || !root) return;
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
  let n;
  while ((n = walk.nextNode())){
    const t = n.nodeValue;
    if (!t || !/[\\u4e00-\\u9fff]/.test(t)) continue;
    let o = '';
    for (const ch of t) o += (HM[ch] || ch);
    if (o !== t) n.nodeValue = o;
  }
}
hansify(document.body);
if (__LANG === 'hans'){
  new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(nd => {
    if (nd.nodeType === 1) hansify(nd);
  }))).observe(document.body, {childList:true, subtree:true});
  document.body.querySelectorAll('.langsw button').forEach(b =>
    b.classList.toggle('on', b.dataset.lang === 'hans'));
}
document.querySelectorAll('.langsw button').forEach(b => {
  b.onclick = () => { localStorage.setItem('acuLang', b.dataset.lang); location.reload(); };
});
if (__LANG === 'hans') document.documentElement.lang = 'zh-Hans';
''')
live_html = live_html.replace('__BOOT__', '''
if(CARDS.length){ start(); } else {
  document.getElementById('learnbody').innerHTML = '<div class="sub">資料未載入（請確認 data/cards-data.js 存在且先於本頁載入）</div>';
}
''')
(site/'quiz.html').write_text(live_html, encoding='utf-8')
# ── 繁簡雙語資料與字表 ──
import copy as _copy
def _to_hans(o, conv):
    o = _copy.deepcopy(o)
    for k in ('name','meridian','angle','front','back','extra','caution','source','linkLabel','section','status'):
        if isinstance(o.get(k), str): o[k] = conv(o[k])
    for k in ('groups','alias'):
        if isinstance(o.get(k), list): o[k] = [conv(v) for v in o[k]]
    for k in ('mainPts','assocPts'):
        if isinstance(o.get(k), str): o[k] = conv(o[k])
    return o

try:
    import opencc
    _c = opencc.OpenCC('t2s')
    conv = _c.convert
except Exception:
    from zhconv import convert as _zc
    conv = lambda t: _zc(t, 'zh-cn')

hans_cards = [_to_hans(c, conv) for c in cards]
hans_decks = [_to_hans(d, conv) for d in decks]

# 頁面會出現的所有漢字 → 簡體對照（逐字，只留會變的）
_txt = html.replace('__SRS__','').replace('__QUIZ__','').replace('__UI__','')
_chars = sorted({ch for ch in _txt if '\u4e00' <= ch <= '\u9fff'})
_hansmap = {}
for _ch in _chars:
    _r = conv(_ch)
    if _r and _r != _ch and len(_r) == 1: _hansmap[_ch] = _r

(site/'data'/'cards-data.js').write_text(
    'window.__ACU_DATA__ = ' + json.dumps({'hant':{'cards':cards,'decks':decks},
                                           'hans':{'cards':hans_cards,'decks':hans_decks}}, ensure_ascii=False) +
    ';\nwindow.__ACU_HANSMAP__ = ' + json.dumps(_hansmap, ensure_ascii=False) + ';', encoding='utf-8')
print('字表', len(_hansmap), '字')
print('demo', len(demo_html), 'live', len(live_html))
