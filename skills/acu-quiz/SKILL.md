---
name: acu-quiz
description: 中醫針灸「記憶卡抽卡」出題與複習。使用者說抽卡、今日學習、今天要學幾張、考我、複習、記卡，或要看成績／匯出進度時使用。只在已勾選牌組內出題，錯題必附解析。
---

# acu-quiz（針灸抽卡 Skill）

規則全部沿用卡片站同一份程式：`site/js/srs.js`（狀態機、階梯、配額、防重複）、`site/js/quiz.js`（五種題型、干擾項、解析）。**不要在對話裡另寫一套規則。**

## 一、工作目錄與資料

- 專案根：`acu-cards/`（本 Skill 位於 `acu-cards/skills/acu-quiz/`）
- 題庫資料：`site/data/cards.json`（346 卡）、`site/data/decks.json`（22 牌組）
- 進度檔：`~/.acu-quiz/progress.json`（可用環境變數 `ACU_SRS_DIR` 改位置；與網頁版 `localStorage` 同一結構，可互換）
- 線上版（同一套狀態的圖形介面）：https://bengdex.github.io/acu-cards/site/quiz.html

## 二、指令

```bash
S=skills/acu-quiz/scripts/quiz_cli.mjs
node $S decks                    # 22 牌組＋各組進度，* 為已勾選
node $S select 肺經 郄穴          # 勾選（可用名稱片段，多個以空白分隔）
node $S quota 15                 # 每日張數：5/10/15/20/30/50
node $S status                   # 進度總覽＋今日到期＋今新卡數
node $S learn                    # 印今日新卡的正反面（記卡）
node $S learn --done             # 看完 → 標「已學習」（進入待確認）
node $S quiz                     # 出題 3–5 題（只考今天記過的穴）
node $S quiz --review            # 出到期複習題
node $S submit 1 3 2 4 1         # 依題序填選項號 → 判分＋錯題解析＋狀態更新
node $S export [--out f]         # 匯出進度 JSON
node $S export --anki [f]        # 匯出 Anki（--all 全部牌組）
node $S import <f>               # 匯入進度 JSON（合併）
node scripts/srs_report.mjs      # 報表：每組三態、今日到期、近 7 天答對率
```

## 三、硬規則（違反即為出錯）

1. **只出已勾選牌組的題**：記卡與出題都只取 `settings.decks` 內的卡，干擾項也只用這批。曾因未篩而讓「五輸穴・肺經」考出「經→尾穴」的卡。
2. **一組內同一穴只出一題**：避免同一穴在同組內狀態衝突。
3. **28 天內不重複「同題型＋同選項組合」**（`srs.js` 的 `tooSimilar`）。
4. **答錯必給解析**：正解、定位、口訣、注意（禁忌）、易錯提醒五行齊全。
5. **定位題只對有定位語料的穴出**（`angle` 含「定位」且文字有寸／凹陷／際／節段／旁開）。
6. 出題一律用中文穴名與經名，不寫 LU11 這類穴碼。
7. 抽卡 K0–K4 全部完成前，進度帳一律記「暫記」。

## 四、狀態機（詳見 references/狀態機.md）

未掌握 →（記卡後標已學習）→ 待確認 →（**連續兩天**全對）→ 已掌握
待確認或已掌握期間任一題答錯 → 未掌握（階梯歸零，記一次 lapse）
已掌握答對 → 階梯進一階，下次 1／3／5／7／14／28 天後

## 五、題型（詳見 references/題型.md）

`name2loc` 名稱→定位｜`loc2name` 定位→名稱｜`meridian` 歸經｜`wushu` 五輸角色｜`quickfind` 口訣→穴名

## 六、每日流程（照這個順序回報）

1. `decks` 或沿用上次勾選 → 需要時 `select`／`quota`
2. `status`：今日到期幾穴、今日新卡幾穴
3. `learn` 把新卡正反面貼給使用者（不要自己改寫定位文字）
4. 使用者說看完 → `learn --done`
5. `quiz` 出題 → 一次把題目與選項給使用者 → 收答案 → `submit`
6. 交卷後回報：答對幾題、錯題解析、每題狀態變化、今日累計
7. 有到期穴就提醒 `quiz --review`

## 七、驗收（K4）

乾淨環境跑一次：`decks → select → quota → learn → learn --done → quiz → submit（含至少一題錯） → status → export --anki`，全部輸出不報錯即通過。