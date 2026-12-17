# acu-cards：針灸記憶卡

網站：https://bengdex.github.io/acu-cards/
倉庫：https://github.com/bengdex/acu-cards
3D 站（acu-nexus）：https://bengdex.github.io/acu-nexus/

Pages 走 `main` 分支根目錄，根目錄的 `index.html` 就是首頁。

## 現況（2026-12-16）

| 項目 | 數字 |
|---|---|
| 卡片總數 | 727 張 |
| 牌組 | 31 個 |
| 十四經特定穴 | 435 張／22 牌組 |
| 董氏奇穴 | 154 張／5 牌組（一一 28、二二 40、三三 40、四四 22、六六 24） |
| 經外奇穴 | 80 張／1 牌組 |
| 常見針方・教材方 | 42 張 |
| 常見針方・倪海廈方 | 11 張 |
| 董氏常見針方・範例 | 5 張 |
| 語系 | 繁中／簡中，可在首頁最上方切換 |
| 待校 | 292 張（董氏首批與新批針方，尚未併入正式進度） |

## 改卡流程

```
python3 tools/build_site_data.py      # 各來源檔 → site/data/cards.json、decks.json
python3 tools/check_site_data.py      # 0 項問題才往下
python3 tools/build_index.py          # 產出 index.html（繁簡雙語內嵌）
python3 tools/build_quiz_demo.py      # 題庫示例頁
node site/js/srs_test.js              # 排程測試 17 項
node tools/sim_accept.js              # 驗收模擬 27 項
```

全綠後 commit 推送，Pages 一兩分鐘重建。

## 目錄

- `site/data/`：`cards.json`（全卡）、`decks.json`（牌組索引）、`cards-data.js`（抽卡頁用）。
- `site/js/`：`srs.js`（三態排程、階梯 1/3/5/7/14/28、配額 5–50）、`quiz.js`（五型四選一＋針方題）、`srs_test.js`。
- `site/quiz.html`：抽卡與今日學習。
- `tools/index_template.html`：首頁模板，`build_index.py` 把雙語資料填進 `__DATA__`。
- `tools/build_site_data.py`：來源清單在 `TUNG_SOURCES`（董氏）與 `EXTRA_SOURCES`（經外奇穴、針方）。
- `skills/acu-quiz/`：抽卡 Skill。

## 資料硬規則

1. 卡面一律中文穴名與經名，不得出現 `LU5`、`EX-HN1` 這類代號（`check_site_data.py` 有正則檢查，代號只能放 caution）。
2. 董氏定位句內不得用分號，出題引擎按「。；」切句，會被截斷。
3. 新來源檔加入 `TUNG_SOURCES` 或 `EXTRA_SOURCES` 一行即可上線；不想上線的來源就不要加，卡片不進站台。
4. 卡片欄位：`uid`、`code`、`name_zh`、`angle`、`front`、`back_loc`、`back_extra`、`caution`、`source`、`status`、`section`、`tags`；針方卡另有 `main_pts`、`assoc_pts`。

## 繁簡雙語

`tools/build_index.py` 用 opencc（t2s）在建置時產出一份簡中資料，與繁中資料一起內嵌，只轉文字欄位，URL 與 id 不動。首頁最上方「繁／簡」切換，選擇存在 `localStorage.acuLang`，重整後保持。搜索不分語系，繁簡輸入都能命中。

## 搜索與穴組

首頁搜索框可輸入穴名、別名或穴組。卡片若帶 `groups` 欄位，點任一成員都會進同一組：

| 穴組 | 成員 |
|---|---|
| 靈大魁 | 靈骨、大白、重魁 |
| 手六白 | 上白、中白、下白、內白、外白、分白＋總卡 |
| 六完水曲 | 六完、水曲（止血） |
| 木斗木留 | 木斗、木留（肝膽抖癱） |
| 門金上下 | 門金上、門金下（腹瀉肛門婦科） |
| 火硬火主 | 火硬、火主（心肺上焦，孕婦禁針） |

## 董氏定位來源

主來源 `https://www.tungs-acupuncture.com/`（董氏心氣神針傳承網），與《董氏針灸正經奇穴學》1968 原書互校；六六部位八穴依林正泰講義改為四對同水平內外並列。

三三部位三條補充穴（膻靈、土胃、三頂）經查證為董公原著與傳承網均未收的傳承穴，定位改依林正泰《董氏奇穴彩色穴位圖集》左前臂正面圖：膻靈在腕橫紋上約四寸五分、橫排三點；土胃在前臂尺側小指一線、肘橫紋下二寸起每寸一穴共三穴；三頂在近肘處橫排三點，並註明與十十部位「正會、前會、後會」同名不同位。

逐條對照見 `記憶卡/董氏奇穴/源資料/定位來源_核對表.md`（在專案目錄，不在本站）。

## 版本沿革

| 版 | 內容 |
|---|---|
| v1–v3 | 十四經特定穴 346 張、抽卡與排程、題庫 |
| v4 | 董氏三三部位 |
| v5 | 董氏四四部位 |
| v6 | 董氏六六部位（含海豹） |
| v7 | 經外奇穴 80 卡、常見針方教材方 42 卡、董氏定位查證、手六白與六六並列修正、穴名／穴組搜索、倪海廈針方 11 卡 |
| v8 | 首頁繁／簡切換（雙語資料內嵌、介面 I18N、跨語系搜索） |
| v9 | 抽卡頁跟隨繁／簡設定（雙語資料、繁轉簡字表、頂部切換鈕） |
| v10 | 董氏三三部位三條補充穴定位定案（膻靈、土胃、三頂改依林正泰圖集，補三會易混提醒）；README 數字校正 |

## 待辦

- 董氏常見針方完整 103 條只在本地（`記憶卡/林正泰針方/`），線上僅 5 條範例。
- 七七、八八、九九、十十部位建卡；五五部位未建；v5 未收正脊穴。
- 292 張待校卡（董氏 154、經外奇穴 80、針方 58）與講義逐穴對校後轉「已審」。
- acu-cards ↔ acu-nexus 互聯，等 3D 站更新完董氏穴與董氏針方後再做。