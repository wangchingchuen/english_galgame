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
| `start` | `scene`, `provider`, `voice_on`, `voice` | 開始一個場景。`voice` 是玩家選的 Maya 聲音；其他角色用場景自己的聲音 |
| `say` | `text` | 玩家說的話 |
| `end` | | 離開場景，server 判定結果、評分、更新玩家檔案 |
| `voice` | `on`, `voice` | 開關語音、換聲音 |
| `end_day` | | 結束今天：day +1、體力回滿，回傳新的 `menu` |
| `new_game` | | 重設玩家檔案，回傳新的 `menu` |

## Server → Client
### `info`（連線後立刻送）
`{"type":"info","providers":[{"id","label","available"}],"default":"ollama","tts":{"available","default","voices":[{"id","label"}],"engine"}}`

### `menu`
```json
{"type": "menu",
 "profile": {
   "day": 1, "week": 1, "money": 120.0, "energy": 100, "max_energy": 100,
   "english": {"fluency": 0, "politeness": 0, "accuracy": 0},
   "vocab": ["aisle", "receipt"],
   "relationships": {"Maya": 0, "Professor Grant": 0},
   "grades": {"ENV 101": [83]},
   "history": [{"day": 1, "scene": "supermarket", "title": "Maple Corner Market", "completed": 6, "total": 6}]
 },
 "scenes": [
   {"id": "supermarket", "title": "Maple Corner Market", "subtitle": "超市購物", "npc": "Maya",
    "icon": "🛒", "energy_cost": 10, "available": true, "reason": ""},
   {"id": "classroom", "title": "ENV 101 · Cities and Climate", "subtitle": "上課", "npc": "Professor Grant",
    "icon": "🎓", "energy_cost": 15, "available": false, "reason": "體力不夠，先結束今天休息"}
 ]}
```

### `scene`（`start` 之後第一個送）
`{"type":"scene","id":"classroom","title":"ENV 101 · Cities and Climate","subtitle":"上課","npc":"Professor Grant","goal":"回答教授的 3 個問題（可以看講義）","end_label":"下課 End class"}`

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
- `wallet`、`panel`、`handout` 都可能是 `null`（該場景沒有）；`panel.total` 是 `null` 時不顯示合計那一行
- 超市的 `state` 另外保留舊欄位 `money`、`list`、`cart`、`total`、`checked_out`（給終端機版用），畫面請用通用欄位

### 對話
- `{"type":"thinking"}`
- `{"type":"clerk","id":3,"line":"…","emotion":"happy","speaker":"Professor Grant"}`：NPC 說話（`clerk` 這個名字保留不改）
- `{"type":"voice","id":3,"seq":0,"url":"/tts/….wav","last":false}` 或 `{"type":"voice","id":3,"seq":0,"error":"…","text":"…"}`
- `{"type":"tool","name","args","result"}`、`{"type":"guardrail","name","detail"}`、`{"type":"usage","tokens","total"}`、`{"type":"error","message"}`
- `{"type":"scene_over"}`：場景的目標完成了（結帳成功、問題都答完）
- `{"type":"evaluating"}`

### `result`
```json
{"type": "result", "scene": "classroom", "title": "ENV 101 · Cities and Climate",
 "items": [{"label": "Q1 What is an urban heat island?", "ok": true, "note": "correct"}],
 "summary_line": "課堂成績 83%", "completed": 2, "total_items": 3,
 "extra": [], "money_left": null,
 "score": {"fluency": 1, "politeness": 2, "accuracy": 0, "vocab": ["…"], "tips": ["…"], "summary": "…"},
 "profile_delta": {"money": -19.02, "energy": -15, "english": {"fluency": 1},
                   "relationships": {"Professor Grant": 1}, "grade": {"ENV 101": 83}, "vocab_new": ["vegetation"]},
 "profile": {"…": "同 menu.profile"}}
```
`score` 可能是 `null`（評分失敗）。
