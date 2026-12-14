[English](README.md) | [繁體中文](README.zh-TW.md)

# 從 IA 大樓樓層指示牌到資安知識圖譜：用 Ontology 與 GraphRAG 整理台科大 TWISC

我們把台科大 IA 大樓（醫揚大樓）裡資安單位的相關資料整理成一張知識圖譜。資料來源有樓層指示牌、我們自己做的 VR 導覽、幾個網頁，以及學校的資訊安全政策。這些事實分散在不同檔案裡，像「哪個 VR 房間有講備份規定的文件？從入口要點幾下？」這種問題，得同時查好幾份資料才答得出來，整理成圖之後就能直接回答。

這是《資料探勘與知識發現》（EMI）的期末專題。我們先設計 Ontology，再建立知識圖譜，每一條三元組都附上來源檔案。接著用 GraphRAG 回答 5 個問題、和傳統 RAG 比較，最後做圖機器學習（中心性和 Louvain 分群）。全部用 Python 函式庫離線執行，不需要付費 API。

部分程式與文件有使用 AI 工具協助撰寫，結果經過我們檢查。

**第 8 組**：組長 朱維鴻（M11409320），組員 蔣馥安（M11409315）、盧綺音（M11509318）。
GitHub：https://github.com/nora6633/IA-Building-KG

繳交檔案：`slides/Group8_William_IA-Building-KG.pdf`（投影片）和 `Group8_William_IA-Building-KG.mp4`（影片，**還沒錄**）。

## 快速開始

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt        # 版本已固定，在 macOS、Python 3.9.6 測試過
.venv/bin/python run_all.py                      # 跑完整個流程，大約 1 分鐘
.venv/bin/python rag/demo.py --q 5               # 單一問題：RAG 和 GraphRAG 並排比較，並印出圖上的路徑
.venv/bin/python rag/demo.py "Who directs TWISC@NTUST?"   # 任意英文問題
.venv/bin/python rag/demo.py --list              # 列出評估用的問題
```

`run_all.py` 每次執行的輸出檔都完全一樣：集合都先排序，Ontology 裡的空白節點用固定編號，雜湊種子和 Louvain 的隨機種子也都固定。

輸出投影片 PDF（需要 Node.js 和 Google Chrome，不在 `run_all.py` 裡）：

```bash
cd slides && npx -y @marp-team/marp-cli@latest slides.md --pdf --allow-local-files -o Group8_William_IA-Building-KG.pdf
# Marp 卡住的話，指定 Chrome 路徑：CHROME_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" npx ...
.venv/bin/python slides/export_notes.py           # 把講稿抽到 slides/speaker_notes.md
```

## `run_all.py` 做了哪些事

| 階段 | 程式 | 輸出 |
|---|---|---|
| 1 Ontology | `ontology/build_ontology.py` | `ontology/ontology.ttl`（OWL、Turtle 格式）、`ontology.json`、`ontology.md` 裡的表格 |
| 1 | `ontology/draw_ontology.py` | `ontology/ontology_diagram.png`、`_hierarchy.png`、`_relations.png` |
| 1 | `ontology/reasoner.py` | 規則推論範例、限制條件測試、owlrl 交叉驗證 |
| 2 知識圖譜 | `kg/build_kg.py` | `kg/kg.graphml`、`triples.csv`、`nodes.csv`、`alias_table.csv`、`rejected_triples.log`、`gaps.log` |
| 2 | `kg/queries.py` | `kg/queries.md`：查詢範例，並自動檢查 Q1–Q5 的答案 |
| 2 | `kg/draw_tour.py` | `figures/tour_graph.png`、`kg/assignment1_check.md` |
| 3 RAG | `rag/compare.py` | `rag/comparison.md`（和 `.json`）：同樣 6 題，兩種方法並排 |
| 4 圖機器學習 | `graphml/analyze.py` | `graphml/analysis.md`、`centrality.csv`、`communities.csv`、`figures/graph_ml.png`（投影片另用 `graph_ml_network.png`、`graph_ml_top10.png`） |
| 5 | `figures/draw_architecture.py` | `figures/architecture.png`（流程圖） |

其他資料夾：`slides/`（slides.md、Group8_William_IA-Building-KG.pdf、speaker_notes.md）、`video/script.md`、`handover/`（給上台同學的筆記），以及 `CHECKLIST.md`（對照評分標準的完成情況）。

## 資料（`data/`）與來源

| 檔案 | 內容 | 出處 |
|---|---|---|
| `floor_plan.csv`、`floor_plan_NOTE.txt` | IA 大樓樓層指示牌：23 列，B1 到 11F | 從指示牌照片（`floor_plan.jpg`）手抄 |
| `tour.txt`、`tour_url.txt` | VR 導覽：5 個全景（R1–R5）、6 個標籤（T1–T6）、10 個移動點 | 我們自己用 iStaging VR Maker 做的導覽（見下方） |
| `sources/twisc_ntust_members.txt` | TWISC@NTUST 的 14 位成員 | twisc-official.prlab.io（成員頁） |
| `sources/tacc_index.txt`、`tacc_about.txt` | 臺灣資安科技研究中心（TACC）：團隊、計畫、消息 | www.tacc.tw/Index、/about |
| `sources/twisc_home.txt` | 全國 TWISC | www.twisc.org/tw/ |
| `sources/ntust_im_dept_home.txt` | 資訊管理系 | 檔頭網址是 www.cs.ntust.edu.tw（見下方說明） |
| `sources/ntust_information_security_policy.txt` | 台科大資訊安全政策：角色分工、14 條規定 | 台科大 PDF（網址寫在檔頭） |

`data/sources/` 裡的 6 個檔案是 **AI 整理的摘要**（2026-12-14 讀取），不是網頁或 PDF 的原文。知識圖譜只能用這些檔案裡寫到的事實，我們沒有從外面補任何資料。

幾點說明：

* `ntust_im_dept_home.txt` 的網址指向資工系網站，但內容講的是資管系。我們以內容為準，這點記為附註。
* `data/assignment1_answers_draft.md` 不當作領域資料使用。課程評分標準只留在我們自己的電腦，不放進這個 repo，程式也不會讀它。
* **VR 導覽出處**：VR 導覽由本組成員用 **iStaging VR Maker** 製作，放在 iStaging LiveTour 上：
  <https://livetour.istaging.com/9369e4ab-f11a-40d5-a7d4-9ddd2ae29cc9>（網址來自 `data/tour_url.txt`）。

`kg/triples.csv` 的每一列都有 `source`（檔名）和 `method`：

* `extraction`（612 條）：來源檔裡直接寫的。
* `rule`（217 條）：我們的對應規則產生的（例如用關鍵字判斷單位類型），附有說明。
* `inferred`（144 條）：推論器推出來的。`rule` 欄寫是哪條規則（R1–R6），`source` 列出前提來自哪些檔案。

## Ontology

共 45 個類別，最上層是 12 個互斥的類別（Person、Organization、Role、Place、VRTour、VRPanorama、VRTag、Document、Program、Project、Topic、Event）。有 35 個物件屬性（都有 domain 和 range）和 21 個資料屬性。規則 R1–R7 包含遞移、反向、屬性鏈、子屬性、對稱和子類別；限制條件 C1–C4 包含互斥、「一個標籤只能在一個房間」、封閉世界的 domain/range 檢查，以及標籤類型。26 個類別沿用 schema.org、SKOS 或 Wikidata（11 個等價、12 個 subClassOf、3 個 closeMatch）。

為什麼這樣設計、要回答的問題，以及和建議設計不同的每一處，都寫在 `ontology/ontology.md`。原始欄位對到類別與關係的對照表在 `ontology/mapping.csv`（78 列）。

## 結果

GraphRAG 6 題都答得出來（Q1–Q5 加一題備用），還會印出它走過的路徑。TF-IDF 版的傳統 RAG 在 Q4 打平，因為那題的答案剛好在同一份文件的同一句話裡；需要跨檔案組合、計數或找路徑的題目，它就答不出來（`rag/comparison.md`）。

圖機器學習方面，Louvain 找到 7 個穩定的社群（Q = 0.70）。從 VR 節點到組織節點的最短路徑裡，大約 42% 經過樓層指示牌，大約 40% 經過 TWISC@NTUST 門牌（最短路徑的大約比例，見 `graphml/analysis.md`）。

## 限制

**資料方面**

* `data/sources/` 的檔案全部是網頁和台科大資訊安全政策的 **AI 摘要**，不是原文。知識圖譜只能用這些內容。
* 資料裡沒有任何人的研究領域、專長、實驗室或論文。人員只有中文姓名（我們沒有產生拼音）和編號（P01–P14）。
* VR 房間 R3–R5（實驗室入口、實驗室、會議室）在資料裡沒有樓層，也沒有所屬單位。
* 來源沒寫到的 21 件事，全部列在 `kg/gaps.log`。

**來自我們的規則或推論、而不是來源原文的事實**

* **`Project fundedBy TACC` 是我們的規則產生的（method = `rule`），資料並沒有寫出資者是誰。**
  `tacc_index.txt` 把這些計畫列為「TACC integrated project teams」，`tacc_about.txt` 說各機構「funded for integrated projects」，但沒有任何來源說每個計畫是*誰*出錢。這 5 條 `fundedBy TACC` 在 `kg/triples.csv` 裡都附了這段說明。
* 「電子計算機中心 `responsibleFor` 政策第 2、10、11、12、13 條」是我們把角色描述**手動對應**到條號（method = `rule`，附註 `MANUAL MAPPING`）。
* 樓層指示牌上的單位是 `ResearchCenter` 還是 `AdministrativeUnit`，是用名稱裡的**關鍵字規則**判斷的，資料本身沒有寫。
* 主題是用關鍵字字典指定的（method = `rule`），而且每個主題都放在 `Cybersecurity` 底下。
* 學校縮寫（NCKU、NTU 等）用手寫的別名表對應到全名。這只是合併名稱，不會新增事實。NTHU 只以縮寫出現。

**方法方面**

* **LLM 生成答案的步驟（`rag/llm.py`）是選用的，而且沒有測試過。** 只有在設定 `ANTHROPIC_API_KEY` 並安裝 `anthropic` 套件時才會執行，而我們從來沒有跑過。所有報告的結果（`rag/comparison.md`）都來自不用 LLM 的離線流程，投影片和影片也沒有說用了 LLM。
* GraphRAG 透過 6 種問題樣式回答（who-directs、count-members、project-chain、policy-roles、tour-path、floor），再把連結到的實體填進去。其他問題會改成列出最相關的三元組。知識圖譜裡沒有的事實，它會直接說沒有，不會猜。
* 傳統 RAG 的結果受設定影響：如果只抽 2 句而不是 3 句，Q4 就會漏掉電子計算機中心那一句。關鍵事實的檢查是很鬆的字串比對：Q1 拿到 1/3，只是因為「TWISC@NTUST」裡面剛好有「NTUST」。
* 比較只用了 6 題手寫問題，圖也很小。它能看出兩種方法各自擅長*哪類*問題，但不是一般意義上的準確率。
* 圖機器學習用的圖很小（170 個節點、253 條原始邊），而且是無向、無權重的。社群大致就是各個資料來源，也沒有用節點嵌入。

## 環境需求

版本固定在 `requirements.txt`：networkx 3.2.1、scikit-learn 1.6.1、pandas 2.3.3、matplotlib 3.9.4、rdflib 7.6.0、owlrl 7.6.2、numpy 2.0.2。不需要 Graphviz，所有圖都用 matplotlib 畫。
