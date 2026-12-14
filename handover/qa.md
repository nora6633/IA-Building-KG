# 10 likely questions, with short answers (English first, then 中文)

Keep answers short. If you do not know, say which file has the answer (it is listed below each one).

---

**1. Why did you design the ontology this way? Why these classes?**

EN: We started from 5 questions we wanted the graph to answer, and only added classes those questions need. We have 12 top classes, like Person, Organization, Place and VR tag. Where a standard exists we reused it, for example schema.org Place and Person. We added new classes only for our domain, like VR tag types and PolicyRule.

中文：我們先定好 5 個想回答的問題，再只加入回答這些問題需要的類別。共 12 個最上層類別，例如人、組織、地點、VR 標籤。有現成標準就沿用，例如 schema.org 的 Place、Person；只有領域特有的才新增，例如 VR 標籤種類、政策條文。

*File: `ontology/ontology.md` §1-3*

---

**2. What is the difference between your ontology and your knowledge graph?**

EN: The ontology is the model: kinds of things, relations and rules. The knowledge graph is the data: 170 real entities and 973 triples that follow the model. We built the ontology first.

中文：Ontology 是模型，規定有哪些種類、關係、規則；知識圖譜是實際資料，170 個實體、973 條關係，照著模型建。我們先做 Ontology 再抽資料。

*File: `ontology/ontology.md`, `kg/triples.csv`*

---

**3. Can you show one fact that was inferred, not written in the data?**

EN: Yes. The data says professor P02 is in the IM department, and the IM department is part of NTUST. Rule R3 then infers "P02 is affiliated with NTUST". No text says this directly. In the triples file it is marked "inferred" with the rule name.

中文：可以。資料寫 P02 教授屬於資管系、資管系屬於台科大，規則 R3 就推出「P02 隸屬台科大」。沒有任何文字直接這樣寫。在 triples 檔裡它標成 inferred，並寫出是哪條規則。

*File: `ontology/ontology.md` §5, `kg/triples.csv`*

---

**4. Where is your data not enough?**

EN: The web texts are AI-made summaries, not the original pages. No person has research interests. The lab rooms in the VR tour have no floor. Some links are our own rules, for example "projects are funded by TACC" is not written directly. We list 21 such gaps in a log file and did not guess.

中文：網頁文字是 AI 整理的摘要，不是原文；沒有任何人的研究領域；VR 裡的實驗室房間沒寫在幾樓；有些關係是我們的規則，例如「計畫由 TACC 資助」資料沒直接寫。我們把 21 個缺口記在紀錄檔裡，沒有自己猜。

*File: `kg/gaps.log`, README "Limitations"*

---

**5. Why did traditional RAG tie on Q4? Does that mean GraphRAG is not needed?**

EN: In Q4 the answer is in one sentence of one document, so text search finds it easily. GraphRAG is needed when the answer must combine facts from different files, count things, or find a path, like Q2, Q3 and Q5. We reported the tie honestly.

中文：Q4 的答案剛好在同一份文件的同一句話，文字搜尋很容易找到。GraphRAG 的價值在需要跨檔案組合、計數、找路徑的題目，例如 Q2、Q3、Q5。平手我們照實寫。

*File: `rag/comparison.md`*

---

**6. Did you use an LLM like ChatGPT or Claude?**

EN: Not in the results. The whole pipeline runs offline with Python libraries. There is an optional LLM step in the code, but it was never run, so all results come without an LLM. (The six web summaries in the data folder were made with an AI tool before the project; we treat them as our input.)

中文：結果裡沒有用。整個流程用 Python 函式庫離線執行。程式裡有一個選用的 LLM 步驟，但從沒執行過，所以所有結果都沒用 LLM。（資料夾裡 6 份網頁摘要是事先用 AI 工具整理的，我們把它當作輸入資料。）

*File: README "Limitations / Methods"*

---

**7. How does GraphRAG find the answer for a multi-hop question?**

EN: Five steps. One, find the entities in the question with an alias table. Two, choose the relations to follow from the ontology. Three, take a small subgraph around the entities. Four, walk a path pattern, count or find a shortest path. Five, write the answer from the triples, each with its source file. It prints the path.

中文：五步：(1) 用別名表找出問題裡的實體；(2) 依 Ontology 決定要走哪些關係；(3) 取出實體周圍的小子圖；(4) 照路徑樣式走、計數或找最短路徑；(5) 用 triples 組出答案，每條都附來源檔。走過的路徑會印出來。

*File: `rag/graphrag.py`, `rag/demo.py --q 5`*

---

**8. How did you make sure the extracted facts are correct?**

EN: Three ways. Every triple keeps its source file, so it can be checked. The ontology checks domain and range: 14 wrong triples were rejected and logged. And the expected answers of Q1 to Q5 are checked automatically every time the pipeline runs.

中文：三個方法。每條關係都留來源檔，可以回查；Ontology 檢查 domain 和 range，擋下 14 條錯誤並記錄；每次執行流程都會自動檢查 Q1 到 Q5 的預期答案。

*File: `kg/rejected_triples.log`, `kg/queries.md`*

---

**9. What did graph machine learning discover?**

EN: The VR tour connects to the organizations mainly through two photographed signs: about 42% of the shortest paths go through the floor directory and about 40% through the TWISC plaque. These are approximate shares of shortest paths. Also, TACC has the highest betweenness: it connects the national network, NTUST and the tour.

中文：VR 導覽連到組織主要靠兩塊拍到的牌子：大約 42% 的最短路徑經過樓層指示牌，約 40% 經過 TWISC 門牌（最短路徑的大約比例）。另外 TACC 的 betweenness 最高，它連接全國網絡、台科大和導覽。

*File: `graphml/analysis.md`*

---

**10. What are the limitations, and what would you do next?**

EN: The graph is small, the data has no research areas, and the comparison has only 6 questions without a formal metric. Next, we would add research-interest data to find research groups, and link the KG back into the VR tour as a question-answering front end.

中文：圖很小、資料沒有研究領域、比較只有 6 題且沒有正式指標。下一步會補研究領域資料來找研究群，並把知識圖譜接回 VR 導覽，當作問答介面。

*File: `graphml/analysis.md`, README*
