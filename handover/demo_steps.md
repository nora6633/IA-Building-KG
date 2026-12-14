# Demo steps（錄影或現場 demo 時照著做）

每一步：**指令** → **畫面上應該看到什麼** → **要說的話**（英文，可直接照念）。
所有指令都在專案資料夾 `lab-kg-starter/` 裡執行。終端機字體請調大（至少 18 pt），視窗拉寬。

---

## Step 0：事前準備（錄影前做一次，不用錄）

```bash
cd lab-kg-starter
python3 -m venv .venv                          # 已經有 .venv 資料夾就跳過
.venv/bin/pip install -r requirements.txt      # 已經裝過就跳過
.venv/bin/python run_all.py
```

**預期畫面**：一段一段印出 `=== [phase 1] ...` 到 `=== [phase 5] ...`，中間有 `PASS` 字樣，最後一行是
`All available steps finished.`。大約 1 分鐘。

如果出現 `FAIL` 或紅色錯誤訊息：先不要錄，把整段訊息截圖傳給專案作者。

另外先開好這幾個檔案，錄影時直接切過去：`kg/triples.csv`、`figures/graph_ml.png`、
`ontology/ontology_diagram.png`、`slides/Group8_William_IA-Building-KG.pdf`。

---

## Step 1：一行指令跑完整個流程

```bash
.venv/bin/python run_all.py
```

**預期畫面**：同 Step 0。重點段落：
- `[phase 2]` 會印出各類別數量，例如 `Person 14`、`Organization 41`，以及 `Rejected 14`。
- `[phase 3]` 會印出 6 行：
  ```
  Q1     RAG 1/3  GraphRAG 3/3  -> GraphRAG
  Q2     RAG 0/2  GraphRAG 2/2  -> GraphRAG
  Q3     RAG 0/2  GraphRAG 2/2  -> GraphRAG
  Q4     RAG 2/2  GraphRAG 2/2  -> Tie (traditional RAG is as good)
  Q5     RAG 0/2  GraphRAG 2/2  -> GraphRAG
  Spare  RAG 0/2  GraphRAG 2/2  -> GraphRAG
  ```
- 最後：`All available steps finished.`

**Say:** "One command runs the whole pipeline, offline. It builds the ontology and the knowledge graph, compares RAG with GraphRAG, and runs the graph ML."

（時間不夠時，可以只捲到最後幾行給大家看。）

---

## Step 2：給大家看 Ontology 圖

開 `ontology/ontology_diagram.png`。

**預期畫面**：左邊是類別階層樹（顏色表示是否沿用 schema.org 等標準），右邊是類別之間的關係圖。

**Say:** "This is our ontology. The class hierarchy is on the left. On the right are the relations between classes, and each one has a domain and a range."

---

## Step 3：給大家看知識圖譜

開 `kg/triples.csv`（用 Excel、Numbers 或 VS Code 都可以）。

**預期畫面**：973 列，欄位是 `subject, predicate, object, source, method, rule, note`。
找一列 `method` 是 `inferred` 的（例如 `affiliatedWith`），`rule` 欄會寫 `R3`。

**Say:** "This is the knowledge graph. Each triple says which file it came from and how we got it: extracted, rule, or inferred. This row was inferred by rule R3."

---

## Step 4：GraphRAG 多跳問題（最重要的一步）

```bash
.venv/bin/python rag/demo.py --q 5 --only graph
```

**預期畫面**（重點）：
```
Step 1 - entity linking:
    'backups' -> Topic_Backup [Topic]  (alias)
...
Step 4 - path(s) walked in the graph:
    Topic_Backup <-hasTopic- ISP_Rule13 -ruleOf-> NTUST_ISP   and   CIC -responsibleFor-> ISP_Rule13
    R5 -hasTag-> T5 -talksAbout-> NTUST_ISP
    R1 -leadsTo-> R2 -leadsTo-> R3 -leadsTo-> R5
...
Step 5 - answer:
    R5 Meeting room (會議室) shows NTUST Information Security Policy ... through tag T5 (PDF).
    From the entrance panorama R1 it takes 3 clicks: R1 -> R2 -> R3 -> R5.
```

**Say:** "Here's GraphRAG on a multi-hop question. It links the word 'backups' to a topic, then follows the relations the ontology picks. Look at the path. Rule 13 is about backups, and it's part of the security policy. The PDF tag T5 talks about that policy, and T5 is in room R5. From the entrance, the shortest path is three clicks. Every fact shows its source file."

（想再多一題可以跑 `--q 3`，路徑是 `TACC <-fundedBy- Project_TACC_4 -conductedBy-> DeptIM <-memberOf- 8 Persons -memberOf-> TWISC_NTUST`。注意：要說 fundedBy 是規則產生的，資料沒直接寫出資者。）

---

## Step 5：傳統 RAG 和 GraphRAG 比較（平手的那一題）

```bash
.venv/bin/python rag/demo.py --q 4
```

**預期畫面**：先是 `[A] TRADITIONAL RAG`，它的 Answer 裡有
`Computer and Information Center (電子計算機中心) handles technical controls, ... backups;` 和
`President (校長) approves the policy after committee review.`；再來是 `[B] GRAPHRAG`。
最後：
```
Key-fact check (simple string match):
    Traditional RAG (TF-IDF): 2/2 key facts found
    GraphRAG (ontology-guided KG): 2/2 key facts found
```

**Say:** "On question four, both methods get it right. The answer is one sentence in one document, so text search finds it. We count this one as a tie. GraphRAG wins the other questions, because they need facts from several files, counting, or a path."

接著切到投影片第 15 頁（比較表）。

---

## Step 6：圖機器學習結果

開 `figures/graph_ml.png`。

**預期畫面**：左邊是彩色網路圖（7 個社群 C0 到 C6，VR 節點有方框），右邊是 degree 和 betweenness 前 10 名的長條圖，最上面分別是 `IA_FloorDirectory` 和 `TACC`。

**Say:** "Louvain finds seven communities. About 42 percent of the shortest paths from the VR tour to the organizations go through the floor directory sign, and about 40 percent go through the TWISC plaque. These are approximate shares of shortest paths. And TACC has the highest betweenness."

---

## 可能出狀況時

| 狀況 | 怎麼辦 |
|---|---|
| `No such file or directory: .venv/bin/python` | 先做 Step 0 建立 `.venv` |
| 印出 `(optional LLM step not run: ...)` | 正常，不用理會；我們沒有用 LLM |
| 中文字在終端機顯示成方塊 | 換一個支援中文的終端機字型；不影響結果 |
| 自己打了別的問題，答案是 `No question pattern matched...` | 正常：GraphRAG 只支援 6 種問題樣式，其他問題會列出相關事實。demo 請用 `--q 1` 到 `--q 6` |
