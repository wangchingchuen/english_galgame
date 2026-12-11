# WebSocket 協定（`/ws`，JSON）

每個瀏覽器分頁一條連線。玩家檔案存在 server 的 `saves/profile.json`，所有分頁共用。

## 流程
```
連線 → info → (標題畫面) → menu → (場景選單) → start → scene/state/clerk… → end → result → menu …
```

## Client → Server
| type | 欄位 | 說明 |
| --- | --- | --- |
| `menu` | | 要求場景選單和玩家檔案 |
| `start` | `scene`, `provider`, `voice_on`, `voice` | 開始一個場景。`provider` 是模型組合（`balanced` / `quality`，見 `info`）；server 收到後會在背景預熱 prompt cache。`voice` 是玩家選的 Maya 聲音；其他角色用場景自己的聲音 |
| `say` | `text` | 玩家說的話 |
| `end` | | 離開場景，server 判定結果、評分、更新玩家檔案 |
| `voice` | `on`, `voice` | 開關語音、換聲音 |
| `end_day` | `provider`（選填） | 結束今天：今天是考試日卻沒考 → 期中考 0 分；day +1、套用昨天留下的效果（`tomorrow`）、體力回滿（扣掉懲罰），擲骰決定有沒有突發事件，回傳新的 `menu`。學期最後一天（第 14 天）不會 +1，而是產生結局：先送 `{"type":"evaluating","what":"letter"}`（角色在寫告別信），再送帶 `profile.ending` 的 `menu`；結局之後 `end_day` 不做事 |
| `debug_event` | `kind`（`clinic` / `police` / `phone` / `dorm`） | 測試用：直接觸發突發事件，回傳新的 `menu` |
| `new_game` | | 重設玩家檔案，回傳新的 `menu` |

## Server → Client
### `info`（連線後立刻送）
`providers` 是 Claude 的模型組合（`balanced`：NPC Haiku 5.5、評分 Sonnet 5.5、考試和告別信 Opus 5.5；`quality`：NPC 也用 Sonnet 5.5）；沒有設定 API key 時 `available` 是 false。
`{"type":"info","providers":[{"id","label","available"}],"default":"balanced","tts":{"available","default","voices":[{"id","label"}],"engine"},"stt":{"available","engine"}}`

`stt.available` 是 true 時，麥克風改用本機 Whisper（見下方 `POST /stt`）；false 時用瀏覽器的 Web Speech API。

### `menu`
```json
{"type": "menu",
 "profile": {
   "day": 1, "week": 1, "money": 120.0, "energy": 100, "max_energy": 100,
   "english": {"fluency": 0, "politeness": 0, "accuracy": 0},
   "vocab": ["aisle", "receipt"],
   "relationships": {"Maya": 0, "Professor Grant": 0},
   "grades": {"ENV 101": [83]}, "class_weeks": {"3": 83},
   "known": {"Kofi": ["home", "hobby"]},
   "memories": {"Sofia": ["The student is from Taichung."]}, "dates": {"Sofia": 1},
   "romance": null, "player_name": "Amy",
   "history": [{"day": 1, "scene": "supermarket", "title": "Maple Corner Market", "completed": 6, "total": 6}],
   "event": {"kind": "police", "icon": "🚨", "title": "錢包不見了！", "text": "早上發現錢包不見了……"},
   "news": ["🎉 有人把錢包送到 Campus Safety Office 了！退回 $45"],
   "date": "第 1 週 星期一", "exam_day": 5, "exams": {"ENV 101": 72},
   "exam": {"course": "ENV 101", "day": 5, "label": "第 1 週 星期五", "in_days": 4, "taken": false, "score": null},
   "report": {"ENV 101": {"class": 83, "weeks": 1, "midterm": 72, "total": 76, "letter": "C"}}
 },
 "scenes": [
   {"id": "supermarket", "title": "Maple Corner Market", "subtitle": "超市購物", "npc": "Maya",
    "icon": "🛒", "energy_cost": 10, "available": true, "reason": ""},
   {"id": "classroom", "title": "ENV 101 · Cities and Climate", "subtitle": "上課", "npc": "Professor Grant",
    "icon": "🎓", "energy_cost": 15, "available": false, "reason": "體力不夠，先結束今天休息", "emergency": false}
 ]}
```
- `event` 是 `null` 或今天的突發事件；情境卡的細節（`case`）不會送給畫面，只在場景的 `state.handout` 裡給玩家看
- `news` 是今天早上發生的事（找回錢包、生病沒看醫生的懲罰、星期一扣生活費……）
- `english` 每項範圍 -200～200；`relationships` 每個人一週最多 +3（`rel_week` 記這週加了多少，不送給畫面也沒關係）；場景結果的 `profile_delta.relationships` 是實際加上去的數字
- `loan`（2026-12-11）：學生事務處的借款 `{"owed": 25, "amount": 40, "day": 10}` 或 `null`；每週一扣完生活費後還 $15。
  學生事務處（`loan`）只在錢少於 $40 或還有借款時出現在 `scenes`；咖啡店錢少於 $50 時可以上第二班，卡片 `subtitle` 多「加班」
- `bill`（2026-12-11）：下一次扣生活費 `{"amount": 35.0, "in_days": 3, "short": true}`。第 2 週起每週一早上扣；`short` = 現在的錢不夠，
  到時候扣到 0、那天體力 -15
- 突發事件的場景（`emergency: true`）只在事件發生時出現在 `scenes`，而且排在最前面
- `date` 是第幾週星期幾（第 1 天是第 1 週星期一）；`exam` 是期中考倒數（`in_days` 0 = 今天）；`report` 是成績單：
  上課 = 每週最好的一次（上課或小組討論，存在 `class_weeks`）再平均有上課的週數（`weeks`；舊存檔沒有 `class_weeks` 時取所有紀錄最好的一次），
  總成績 = 上課 40% + 期中考 60%，還沒考期中考時 `total` 是 `null`。學期 10 週（第 70 天結束）：期中考第 33 天（第 5 週星期五）、期末考第 68 天（第 10 週星期五）
- 期中考（`midterm`）考完或錯過就不在 `scenes` 裡；考試日之前 `available: false`，`reason` 寫還有幾天
- 期末考（`final`）一樣；`exam` 會換成下一場考試（多了 `kind`: `midterm` / `final`、`name`），期末考之後 `report` 多了 `final`，總成績 = 上課 30% + 期中 30% + 期末 40%
- `known`：玩家知道每個角色的哪些事（`home`、`major`、`hobby`、`weekend`、每週的近況 `news1`～`news10`，約會多了 `dream`、`feelings`）；`memories`：角色記得玩家的事
  （記憶 Agent 抽出、程式驗證過的句子，每人最多 8 件）；`dates`：和誰約會過幾次；`romance`：告白成功後是 `{"partner":"Sofia","day":12}`
- `timetable`：這一週 7 天 `[{"day":8,"label":"一","today":false,"past":true,"scenes":["classroom","cafe"],"exam":null,"last":false,"after":false}, …]`（`scenes` 是那天才開的場景，`last` = 學期最後一天，`after` = 學期結束後）；`days_left`：學期還剩幾天
- 卡片多了 `days`（例如 `"一、三"`；每天都有 = 空字串）。不是那天就 `available: false`、`reason: "課表：今天星期二沒有"`
- `ending`：學期結束前是 `null`；之後是 `{"id":"perfect","icon":"🌟","title":"完美的交換學期","title_en":"The Perfect Semester","text":"…","total":82,"summary":"學期總分 82 / 100。最突出的是朋友（99%）。","dims":[{"key":"grade","label":"🎓 ENV 101","value":"B（86 分）","good":true,"score":86,"weight":30}, …],"writer":"Sofia","letter":{"writer":"Sofia","text":"Dear Amy, …","by":"agent"|"fallback"},"day":14}`；這時所有場景 `available: false`（`reason: "學期結束了"`），只能 `new_game`
- 約會（`date`）的卡片 `npc` 是這次的對象（關係最好的同學；在一起之後固定是那個人），還沒有人關係 ≥ 2 時是 `"？"`、`available: false`
- 打工（`cafe`）的卡片多了 `pay`（例如 `"+$12~15"`）；一天只能上一班，上過之後 `available: false`、`reason` 是「今天已經上過班了」

### `scene`（`start` 之後第一個送）
`{"type":"scene","id":"classroom","title":"ENV 101 · Cities and Climate","subtitle":"上課","npc":"Professor Grant","goal":"回答教授的 3 個問題（可以看講義）","end_label":"下課 End class","male":true,"end_icon":"🔔","done_text":"下課了！Class is over."}`
- `male`：瀏覽器語音備援要用男聲還是女聲；`end_icon`：離開按鈕的圖示；`done_text`：`scene_over` 時寫進 LOG 的文字
- 上課和小組討論多一個 `board`（2026-12-11，10 週學期）：這週的白板和投影片 `{"title":["Water in","the City"],"lines":["concrete: no soak","drains overflow","sponge city","→ rain gardens!"],"tag":"FLOOD","slide":"ENV 101 · Water in the City","sub":"1. Too much water: floods"}`；`lines` 的最後一行是綠色的解決辦法。選單卡片的 `subtitle` 也會帶週數（「上課 · 第 3 週：城市的水」）
- 約會多一個 `spot`（2026-12-11）：這週的地點 `lake` / `market` / `museum` / `aquarium`（背景跟著換）；`title` 是「Saturday · Bay Aquarium」
- 派對多一個 `banner`（2026-12-11）：這週主題的布條文字（`"MOVIE NIGHT"`），選單卡片的 `subtitle` 是「社交派對 · 電影之夜」；開場白也跟著主題換
- 多人場景（派對、小組討論）多一個 `cast: [{"id":"sofia","name":"Sofia","male":false}, …]`：畫面同時畫出這幾個人，`clerk` 的 `speaker` 決定是誰在說話

### `state`（狀態可能改變時就送，通用格式）
```json
{"type": "state",
 "objectives": {"title": "課堂問題 Questions",
                "items": [{"label": "Q1 What is an urban heat island?", "done": true, "active": false, "note": "✅ correct"},
                          {"label": "Q2 ……", "done": false, "active": true, "note": "第 1 次作答"}]},
 "wallet": 25.0,
 "panel": {"title": "購物車 Cart", "rows": [{"label": "1 x 2% milk", "value": "$4.29"}], "total": "$4.29", "empty": "購物車是空的"},
 "handout": {"title": "Handout · Urban Heat Islands", "sections": [{"heading": "1. What is it?", "text": "……"}]},
 "finished": false}
```
- 突發事件把 `handout` 當成玩家的「情境卡」，多了 `button`（按鈕文字，例如「情境卡 Case card」）和 `icon`
- `wallet`、`panel`、`handout` 都可能是 `null`（該場景沒有）；`panel.total` 是 `null` 時不顯示合計那一行
- 超市的 `state` 另外保留舊欄位 `money`、`list`、`cart`、`total`、`checked_out`（給終端機版用），畫面請用通用欄位

### 對話
- `{"type":"thinking"}`
- `{"type":"clerk","id":3,"line":"…","emotion":"happy","speaker":"Professor Grant"}`：NPC 說話（`clerk` 這個名字保留不改）。多人場景一句話可能有好幾個 `clerk`（不同的 `speaker`），還會多 `voice`（這個角色的聲音）
- 多人場景每一句玩家的話會先送一個 `{"type":"tool","name":"director","args":{"by":"rule"|"agent"|"fallback"},"result":"Kofi"}`：導演決定誰回話
- `{"type":"voice","id":3,"seq":0,"url":"/tts/….wav","last":false}` 或 `{"type":"voice","id":3,"seq":0,"error":"…","text":"…"}`
- `{"type":"tool","name","args","result"}`、`{"type":"guardrail","name","detail"}`、`{"type":"usage","tokens","total","cost","cache_hit"}`（`tokens` 是這一句、`total` 是這一場；`cost` 是這一場的估算花費（美元）、`cache_hit` 是輸入從 prompt cache 讀的比例 0～1）、`{"type":"error","message"}`
- `{"type":"scene_over"}`：場景的目標完成了（結帳成功、問題都答完）
- `{"type":"evaluating"}`（學期結束寫信時多 `"what":"letter"`）

### `result`
```json
{"type": "result", "scene": "classroom", "title": "ENV 101 · Cities and Climate",
 "items": [{"label": "Q1 What is an urban heat island?", "ok": true, "note": "correct"}],
 "summary_line": "課堂成績 83%", "completed": 2, "total_items": 3,
 "extra": [], "money_left": null,
 "score": {"fluency": 1, "politeness": 2, "accuracy": 0, "vocab": ["…"], "tips": ["…"], "summary": "…"},
 "usage": {"tokens": 41200, "cost": 0.0213, "calls": 9, "cache_hit": 0.86},
 "profile_delta": {"money": -19.02, "energy": -15, "english": {"fluency": 1},
                   "relationships": {"Professor Grant": 1}, "grade": {"ENV 101": 83}, "vocab_new": ["vegetation"]},
 "profile": {"…": "同 menu.profile"},
 "notes": ["📋 報案單寫對 4/5 欄，找回錢包的機率 80%。明天早上就會知道結果。"],
 "replayable": true}
```
- `notes`：結果的補充說明（突發事件的後續）；`replayable: false` 時不顯示「再玩一次」（突發事件只能處理一次）
- 期中考的 `profile_delta` 會多 `exam: {"ENV 101": 72}`；結果的 `grade` 是期中考分數，`items` 是 4 段的分數和評分理由，`replayable: false`
- 期末考同上，`profile_delta` 是 `final: {"ENV 101": 80}`
- 打工的結果多了 `pay`（薪水 + 小費）和 `tip`；`profile_delta.money` 是正的
- 派對的 `profile_delta` 多了 `known: {"Kofi": ["home", "hobby", "news3"]}`（玩家知道的事，存進玩家檔案的 `known`）和 `relationships`（每個人最多 +2）；小組討論的 `grade` 算進 ENV 101 的課堂成績
- 約會的 `profile_delta` 多了 `dates: {"Sofia": 1}`、`known`（這次聊到的事）、`money`（看地點：湖邊 -8、市集 -10、美術館 -6、水族館 -15）；告白成功多 `romance`
- 學生事務處（`loan`）的結果多了 `loan`（借到多少，沒借到是 0）；`profile_delta` 借到時多 `money`（正的）和 `loan: {"owed": 40, "amount": 40}`，存進玩家檔案的 `loan`（多 `day`）
- 會記住玩家的場景（派對、約會）結果多了 `memories: {"Sofia": ["The student is from Taichung."]}`，`profile_delta` 也有一樣的 `memories`，`notes` 多一行「🧠 Sofia 記住了：…」
- 手機壞了的 `profile_delta.money` 是負的維修費，沒有送修時 `event_resolved: false`（事件留著，可以再去）；宿舍漏水沒送出維修單也一樣
- 突發事件的 `profile_delta` 會多 `event_resolved: true` 和 `tomorrow: [{"money": 45, "energy_penalty": 30, "note": "…"}]`（隔天早上才套用）；`money` 可能是正的（退回的錢）
`score` 可能是 `null`（評分失敗）。

## HTTP：語音輸入 `POST /stt`（2026-12-11）
按住麥克風錄的一段話（`MediaRecorder` 的 webm/opus，或任何 PyAV 解得開的格式）直接當 request body 上傳。
- query `prompt`（選填）：上一句 NPC 說的話，給 Whisper 當上下文，最多 300 字
- 回傳 `{"text":"Where is the milk?","seconds":4.26,"took":0.71}`（`seconds` 錄音長度，`took` 辨識時間；超過 60 秒的部分不辨識）
- 錯誤：`400` 空的或解不開的音檔、`413` 超過 5MB、`503` 沒有下載 Whisper 模型
- 瀏覽器拿到文字後放進輸入框，照一般的 `say` 送出

