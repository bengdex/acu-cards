/* 題庫抽卡・出題引擎（S2）
 * 即時生成四選一，不預存題庫：
 *   1) 名稱→定位   2) 定位→名稱   3) 名稱→所屬經
 *   4) 名稱→五輸角色   5) 口訣→名稱
 *   6) 部位→穴名（董氏十部位）  7) 穴組成員  8) 別名→穴名
 * 定位題只對「有定位欄」的穴可用（目前 60/138，五輸批）；沒有就換型，不硬編。
 */
const SRS = (typeof require !== 'undefined') ? require('./srs.js') : null;
const TYPES = ['name2loc','loc2name','meridian','wushu','quickfind','part2name','groupmember','alias2name'];
const locCache = new WeakMap();

function hash(str){ let h=0; for(let i=0;i<str.length;i++){ h=(h*31+str.charCodeAt(i))%2147483647; } return 'q'+h; }
function shuffle(arr,rnd=Math.random){ const a=arr.slice(); for(let i=a.length-1;i>0;i--){ const j=Math.floor(rnd()*(i+1)); [a[i],a[j]]=[a[j],a[i]]; } return a; }
function pick(arr,n,rnd=Math.random){ return shuffle(arr,rnd).slice(0,n); }
function firstSentence(text,max=70){ if(!text) return ''; const t=text.split(/[。；]/).filter(Boolean)[0]||text; return t.length>max?t.slice(0,max)+'…':t; }

/* 只認 angle 為「穴名→定位」的卡；沒有就是沒有 */
function locMap(cards){
  if(locCache.has(cards)) return locCache.get(cards);
  const m={};
  for(const c of cards){
    if(!c.back || m[c.code]) continue;
    if(!/定位/.test(c.angle||'')) continue;
    // 「穴名→定位與所募之臟」這種：取「；」之後才是定位
    let t = c.back;
    if(c.angle!=='穴名→定位' && t.indexOf('；')>=0) t = t.split('；').slice(1).join('；');
    // 「穴名→定位」這個標準角度直接收（如「腋窩正中」這類不含寸數的定位也算）；其餘角度要有定位語彙
    if(!/^穴名→定位/.test(c.angle) && !/寸|凹陷|際|節段|旁開/.test(t)) continue;
    m[c.code]=firstSentence(t,70);
  }
  locCache.set(cards,m); return m;
}
function parseWushu(card){ const m=/五輸[／/]五行[：:]\s*([井滎輸經合])[／/]([木火土金水])/.exec(card.extra||''); return m?{role:m[1]+'穴',element:m[2]}:null; }
function parseQuick(card){ const m=/快速找穴[：:]\s*([^。]+。?)/.exec(card.extra||''); return m?m[1].trim():null; }

function typesFor(card,cards){
  const m=locMap(cards), out=[];
  if(!card.tung && !card.nonMeridian) out.push('meridian');   // 董氏、經外奇穴、針方不屬十四經，不出歸經題
  if(m[card.code]) out.push('name2loc','loc2name');
  if(parseWushu(card)) out.push('wushu');
  if(parseQuick(card)) out.push('quickfind');
  if(card.plan && card.mainPts) out.push('plan');   // 針方卡：問主穴
  if(card.tung && /部位/.test(card.meridian||'')) out.push('part2name');  // 董氏：部位→穴名
  if(card.tung && (card.groups||[]).length) out.push('groupmember');      // 董氏：穴組成員
  if((card.alias||[]).length) out.push('alias2name');                     // 別名→穴名（十四經與董氏皆可）
  return out;
}

function otherValues(card,cards,field,need,rnd){
  const used=new Set([field==='loc'?(locMap(cards)[card.code]||''):(card[field]||'')]);
  const out=[]; const m=locMap(cards);
  const take=list=>{
    for(const c of shuffle(list,rnd)){
      if(out.length>=need) return true;
      if(c.code===card.code) continue;
      const v = field==='loc' ? m[c.code] : c[field];
      if(!v||used.has(v)) continue;
      used.add(v); out.push(v);
    }
    return out.length>=need;
  };
  if(!take(cards.filter(c=>c.meridian===card.meridian))) take(cards.filter(c=>c.deck===card.deck));
  if(out.length<need) take(cards);
  return out;
}

function makeQuestion(card,type,cards,rnd=Math.random){
  const m=locMap(cards); let stem, answerText, distractors=[], field='name';
  if(type==='name2loc'){ if(!m[card.code]) return null; stem=`${card.name}的標準定位是？`; answerText=m[card.code]; field='loc'; }
  else if(type==='loc2name'){ if(!m[card.code]) return null; stem=`「${m[card.code]}」是哪一穴的定位？`; answerText=card.name; }
  else if(type==='meridian'){ stem=`${card.name}屬於哪一條經？`; answerText=card.meridian; field='meridian'; }
  else if(type==='wushu'){ const w=parseWushu(card); if(!w) return null; stem=`${card.name}是五輸穴中的哪一種？`; answerText=w.role+(w.element?`（${w.element}）`:''); distractors=pick(['井穴（木）','滎穴（火）','輸穴（土）','經穴（金）','合穴（水）'].filter(x=>x!==answerText),3,rnd); }
  else if(type==='quickfind'){ const q=parseQuick(card); if(!q||q.length<10) return null; stem=`口訣「${firstSentence(q,40)}」指的是哪一穴？`; answerText=card.name; }
  else if(type==='part2name'){
    if(!card.tung || !/部位/.test(card.meridian||'')) return null;
    stem=`下列哪一穴屬董氏「${card.meridian}」？`; answerText=card.name;
    const pool=[...new Set(cards.filter(c=>c.tung && c.meridian!==card.meridian && c.name!==card.name).map(c=>c.name))];
    distractors=pick(pool,3,rnd);
  }
  else if(type==='groupmember'){
    const g=(card.groups||[])[0]; if(!card.tung || !g) return null;
    stem=`董氏「${g}」穴組包含下列哪一穴？`; answerText=card.name;
    const pool=[...new Set(cards.filter(c=>c.tung && !(c.groups||[]).includes(g) && c.name!==card.name).map(c=>c.name))];
    distractors=pick(pool,3,rnd);
  }
  else if(type==='alias2name'){
    const a=(card.alias||[])[0]; if(!a) return null;
    stem=`「${a}」是哪一穴的別名？`; answerText=card.name;
    const pool=[...new Set(cards.filter(c=>c.name!==card.name && !(c.alias||[]).includes(a)).map(c=>c.name))];
    distractors=pick(pool,3,rnd);
  }
  else if(type==='plan'){ if(!card.mainPts) return null; stem=`${card.name}的針方主穴是哪一組？`; answerText=card.mainPts; field='mainPts'; const pool=[...new Set(cards.filter(c=>c.plan&&c.mainPts&&c.code!==card.code).map(c=>c.mainPts))].filter(v=>v!==card.mainPts); distractors=pick(pool,3,rnd); }
  else return null;

  if(!answerText) return null;
  if(!distractors.length) distractors=otherValues(card,cards,field,3,rnd);
  const uniq=[...new Set([answerText,...distractors])];
  if(uniq.length<4) return null;
  const options=shuffle(uniq.slice(0,4),rnd);
  return finish(card,type,stem,options,answerText,cards);
}

function finish(card,type,stem,options,answerText,cards){
  const fp=hash(type+'|'+options.slice().sort().join('|'));
  return { code:card.code, name:card.name, type, stem, options, answerIndex:options.indexOf(answerText), answerText, fp, explain:explainFor(card,type,answerText,cards) };
}

function explainFor(card,type,answerText,cards){
  const m = cards?locMap(cards):{};
  const typeName={name2loc:'定位題',loc2name:'認穴題',meridian:'歸經題',wushu:'五輸題',quickfind:'口訣題',plan:'針方題',part2name:'部位題',groupmember:'穴組題',alias2name:'別名題'}[type]||'題目';
  const lines=[`【${typeName}】正解：${answerText}`];
  if(type==='name2loc'||type==='loc2name'){ lines.push(`定位：${m[card.code]||card.back||''}`); const q=parseQuick(card); if(q) lines.push(`怎麼找：${q}`); }
  if(type==='meridian') lines.push(`歸經：${card.meridian}。先想這條經的走向與鄰近穴，再用「不屬於這條經」排除。`);
  if(type==='wushu'){ const w=parseWushu(card); if(w) lines.push(`五輸：${w.role}${w.element?`，五行屬${w.element}`:''}。陰經以輸為原，陽經原穴另立，別把原穴和輸穴混著記。`); }
  if(type==='quickfind'){ const q=parseQuick(card); if(q) lines.push(`口訣記法：${q}`); }
  if(type==='part2name') lines.push(`所屬部位：${card.meridian}。董氏按部位分十區，先記「這個部位有哪些穴」，再用部位排除他區穴名。`);
  if(type==='groupmember') lines.push(`所屬穴組：${(card.groups||[]).join('、')||'—'}。同組常倒馬同用，記組比記單穴省力。`);
  if(type==='alias2name') lines.push(`別名：${(card.alias||[]).join('、')}。古書與老師口傳常只用別名，看到別名要能回推本名。`);
  if(type==='plan'){ lines.push(`主穴：${card.mainPts||''}`); if(card.assocPts) lines.push(`配穴：${card.assocPts}`); if(card.extra) lines.push(card.extra); }
  if(card.caution) lines.push(`注意：${card.caution}`);
  lines.push('易錯提醒：同經穴位距離近，先抓骨標誌再比寸數，不要憑「大概位置」。');
  return lines.join('\n');
}

function buildGroup(cards,codes,db,date,n,rnd=Math.random,allowedTypes=null){
  const byCode=new Map();
  for(const c of cards){ if(!byCode.has(c.code)) byCode.set(c.code,[]); byCode.get(c.code).push(c); }
  const targets=codes.map(c=>byCode.get(c)).filter(Boolean);
  if(!targets.length) return [];
  const out=[];
  for(let i=0;i<targets.length*8 && out.length<n;i++){
    const card=targets[i%targets.length][0];
    const hist=(db&&SRS)?SRS.questionHistory(db,card.code,date):[];
    const availAll=typesFor(card,cards);
    const avail=(allowedTypes&&allowedTypes.length)?availAll.filter(t=>allowedTypes.indexOf(t)>=0):availAll;
    if(!avail.length) continue;
    let type=SRS?SRS.pickType(avail,hist,rnd):avail[Math.floor(rnd()*avail.length)];
    let q=makeQuestion(card,type,cards,rnd), tries=0;
    while((!q||(SRS&&SRS.tooSimilar(q,hist).similar))&&tries<avail.length){
      type=avail[(avail.indexOf(type)+1)%avail.length];
      q=makeQuestion(card,type,cards,rnd); tries++;
    }
    if(!q) continue;
    if(out.some(x=>x.code===q.code)) continue;   // 一組內同一穴只出一題，避免狀態衝突
    out.push(q);
    if(db&&SRS) SRS.recordQuestion(db,q.code,{type:q.type,fp:q.fp},date);
  }
  return out;
}

if(typeof module!=='undefined') module.exports={TYPES,makeQuestion,buildGroup,typesFor,locMap,parseWushu,parseQuick,explainFor,hash};
