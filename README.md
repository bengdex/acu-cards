# acu-cards：針灸記憶卡

網站已上線：https://bengdex.github.io/acu-cards/
倉庫：https://github.com/bengdex/acu-cards

Pages 走分支 main 的根目錄，根目錄那份 `index.html` 就是首頁。改卡後流程：改各段 `build_cards.py` 或資料、跑 `tools/build_site_data.py`、跑 `tools/check_site_data.py`、跑 `tools/build_index.py`、提交推送，Pages 一兩分鐘後自動重建。

## 第一段已完成（資料層）

- `site/data/cards.json`：三十張卡，含牌組、深連結、審核狀態。
- `site/data/decks.json`：三個牌組索引，手太陰肺經、手陽明大腸經、手少陰心經各十張。
- `tools/build_site_data.py`：把各段卡片合併成網站資料，自動組深連結。
- `tools/check_site_data.py`：識別碼、深連結格式、牌組計數、審核狀態、卡面無代號，五類檢查。

## 深連結

格式固定為 3D 站網址加語言參數加井號穴碼，例如 `?lang=zh-Hant#LU11`。純穴碼開左側，要指定右側再加底線 L 或 R。網址只在 `tools/build_site_data.py` 一處設定，3D 站搬家時改一行即可。

## 第二段已完成（頁面）

- `index.html`（倉庫根目錄，Pages 首頁）：單檔翻卡介面，資料內嵌，雙擊就能開，不必起伺服器。
- `tools/index_template.html`：頁面模板；`tools/build_index.py` 把資料填進去，改卡後重跑一次即可。
- 手機優先：牌組橫向切換、點卡片翻面、上一張下一張、翻面狀態切換時自動翻回正面、位置記在瀏覽器本機。
- 反面上有「在 3D 站看位置」按鈕，直接帶穴碼跳到 3D 站。
- 已用 500 像素寬截圖驗過版面，正面與背面都正常；翻頁與換牌組也測過（第三張、換到第二牌組回到第一張）。

## 第三段已完成（上線）

- 首頁回 200 且內容是翻卡頁，不是 README。
- 十五個穴碼全部存在於 3D 站資料，十五條深連結全部回 200。
- 兩份資料檔在網站上可直接讀取。

## 第四段（心包經）已併入

網站資料已含手厥陰心包經十張，共四十張、四牌組；尚未推送到線上。

## 尚未做

- 背面內容較長的卡（補充與注意同時很長）目前靠卡片內捲動，尚未逐張確認。
