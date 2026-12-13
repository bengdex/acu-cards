/* 共用：資料載入、進度檔、路徑 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
export const ROOT = path.resolve(__dirname, '../../..');      // acu-cards/
export const SRS = createRequire(import.meta.url)('../../../site/js/srs.js');
export const QUIZ = createRequire(import.meta.url)('../../../site/js/quiz.js');

export const STORE_DIR = process.env.ACU_SRS_DIR || path.join(process.env.HOME || '.', '.acu-quiz');
const PROGRESS = path.join(STORE_DIR, 'progress.json');
const SESSION = path.join(STORE_DIR, 'session.json');

function ensureDir() { fs.mkdirSync(STORE_DIR, { recursive: true }); }

/* 極簡 store 介面，直接套 srs.js 的 load/save */
const fileStore = {
  getItem() { try { return fs.readFileSync(PROGRESS, 'utf8'); } catch { return null; } },
  setItem(_, v) { ensureDir(); fs.writeFileSync(PROGRESS, v, 'utf8'); },
};

export function loadDb() {
  const db = SRS.load(fileStore);
  db.settings = db.settings || { decks: [] };   // 與網頁版同一欄位，不另立
  if (!Array.isArray(db.settings.decks)) db.settings.decks = [];
  return db;
}
export function saveDb(db) { SRS.save(db, fileStore); return db; }

export function loadSession() {
  try { return JSON.parse(fs.readFileSync(SESSION, 'utf8')); } catch { return null; }
}
export function saveSession(s) { ensureDir(); fs.writeFileSync(SESSION, JSON.stringify(s, null, 2), 'utf8'); }
export function clearSession() { try { fs.unlinkSync(SESSION); } catch {} }

export function loadData() {
  const dir = path.join(ROOT, 'site', 'data');
  const cards = JSON.parse(fs.readFileSync(path.join(dir, 'cards.json'), 'utf8')).cards;
  const decks = JSON.parse(fs.readFileSync(path.join(dir, 'decks.json'), 'utf8')).decks;
  return { cards, decks };
}

/* deckId → [穴碼] */
export function byDeck(cards) {
  const out = {};
  for (const c of cards) { (out[c.deck] = out[c.deck] || []); if (!out[c.deck].includes(c.code)) out[c.deck].push(c.code); }
  return out;
}

export function selectedCodes(db, cards) {
  const map = byDeck(cards);
  const set = new Set();
  for (const id of db.settings?.decks || []) for (const code of map[id] || []) set.add(code);
  return [...set];
}

export function codeName(cards) {
  const m = {};
  for (const c of cards) m[c.code] = c.name;
  return m;
}

export const say = (...a) => console.log(...a);