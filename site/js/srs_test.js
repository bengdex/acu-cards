// S1 資料層自測：狀態機、階梯、配額、匯出匯入
const S = require('./srs.js');
const mem = { d:{}, getItem(k){return this.d[k]||null}, setItem(k,v){this.d[k]=v} };
const ok = (cond,msg)=>{ if(!cond){ console.log('FAIL:',msg); process.exitCode=1 } else console.log('PASS:',msg); };

let db = S.load(mem);
S.setQuota(db,15);
ok(db.quota===15 && S.groupsFor(15)===3, '配額 15 張＝3 組');
ok(S.groupsFor(50)===10, '配額 50 張＝10 組');

const codes=['A','B','C','D','E'];
S.markLearned(db,codes,'2026-12-09');
S.submitGroup(db,codes.map(c=>({code:c,correct:true})),'2026-12-09');
const c1=S.get(db,'A');
ok(c1.state==='待確認' && c1.due==='2026-12-10', '當天全對→仍待確認、隔天再考');

// 隔天再全對 → 已掌握，進階梯第 1 階（3 天）
S.submitGroup(db,['A','B','C','D','E'].map(c=>({code:c,correct:true})),'2026-12-10');
const c2=S.get(db,'A');
ok(c2.state==='已掌握' && c2.stage===0 && c2.due==='2026-12-11', '連兩天全對→已掌握，進階梯第0階（+1天）');

// 已掌握答錯 → 回未掌握、階梯歸零
S.submitGroup(db,[{code:'A',correct:false}],'2026-12-13');
const c3=S.get(db,'A');
ok(c3.state==='未掌握' && c3.stage===0 && c3.due===null, '已掌握答錯→未掌握');

// 已掌握答對 → 進階
S.submitGroup(db,[{code:'B',correct:true}],'2026-12-13');
ok(S.get(db,'B').stage===1 && S.get(db,'B').due===S.addDays('2026-12-13',3), '已掌握答對→進一階（0→1，+3天）');

// 階梯封頂
db.cards['F']={state:'已掌握',stage:5,due:'2026-12-09',streak:[]};
S.submitGroup(db,[{code:'F',correct:true}],'2026-12-09');
ok(S.get(db,'F').stage===5 && S.get(db,'F').due===S.addDays('2026-12-09',28), '頂階答對→留在 28 天循環');

// 待確認答錯 → 未掌握、streak 清空
db.cards['G']={state:'待確認',stage:0,due:'2026-12-09',streak:['2026-12-08']};
S.submitGroup(db,[{code:'G',correct:false}],'2026-12-09');
ok(S.get(db,'G').state==='未掌握' && S.get(db,'G').streak.length===0, '待確認答錯→未掌握、連續紀錄清空');

// 到期篩選
db.cards['H']={state:'已掌握',stage:1,due:'2026-12-05',streak:[]};
const due=S.dueToday(db,'2026-12-09');
ok(due.some(x=>x.code==='H' && x.overdue===4), '到期清單含逾期 4 天');

// 統計與匯出匯入
const st=S.stats(db); ok(st.quota===15 && st.tracked>0, '統計可用');
const txt=S.exportJSON(db); const back=S.importJSON(txt);
ok(back.cards['A'].state===S.get(db,'A').state, '匯出匯入一致');

// 每日紀錄
const d=db.daily['2026-12-09'];
ok(d && d.answered===7 && d.correct===6, '當日答題紀錄正確（同日 7 題、對 6：含 F 補考與 G 答錯）');

// 配額擋非法值
try{ S.setQuota(db,7); console.log('FAIL: 非法配額未擋') }catch(e){ console.log('PASS: 非法配額被擋（只接受 5/10/15/20/30/50）') }

// 出題歷史與相似度
const Q=S.questionHistory(db,'A','2026-12-13');
ok(S.recordQuestion(db,'A',{type:'name2loc',fp:'x1'},'2026-12-11').length>=1,'記錄出題');
ok(S.tooSimilar({type:'name2loc',fp:'x1'}, S.questionHistory(db,'A','2026-12-12')).similar===true,'同題型同干擾項→太像');
ok(S.tooSimilar({type:'loc2name',fp:'y2'}, S.questionHistory(db,'A','2026-12-12')).similar===false,'換題型換干擾項→可出');
ok(S.pickType(['name2loc','loc2name','meridian'], S.questionHistory(db,'A','2026-12-12'))!=='name2loc','挑題型會避開近 28 天用過的');

// 錯題本
const wb0=S.wrongBook(db);
ok(wb0.some(x=>x.code==='G' && x.lapses>=1), '錯題本收錄答錯的穴');
ok(Array.isArray(wb0[0].types), '錯題本記錄題型分布');
S.submitGroup(db,[{code:'G',correct:false,type:'loc2name'}],'2026-12-10');
ok(S.wrongBook(db).find(x=>x.code==='G').lapses===wb0.find(x=>x.code==='G').lapses+1,'再答錯一次→錯次累加');
S.clearWrong(db,'G');
ok(!S.wrongBook(db).some(x=>x.code==='G'), '清除後移出錯題本');
ok(S.get(db,'G').state==='未掌握', '清錯題不改複習狀態');
