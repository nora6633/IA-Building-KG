# 10 questions we might get, with short answers (English first, then 中文)

Keep the answers short. If you're not sure, say which file has the answer. The file is listed under each question.

---

**1. Why did you design the ontology this way? Why these classes?**

EN: We started from the 5 questions we wanted the graph to answer, and only added the classes those questions need. There are 12 top classes, like Person, Organization, Place and VR tag. If a standard already had the class, we used it, like schema.org's Place and Person. We only made new ones for things specific to our domain, like the VR tag types and PolicyRule.

中文：我們先定好 5 個想回答的問題，只加入回答這些問題用得到的類別。最上層有 12 個類別，例如人、組織、地點、VR 標籤。現成標準裡有的就直接用，例如 schema.org 的 Place 和 Person；只有我們領域特有的才新增，例如 VR 標籤的種類和政策條文。

*File: `ontology/ontology.md` §1-3*

---

**2. What is the difference between your ontology and your knowledge graph?**

EN: The ontology is the model. It says what kinds of things exist, how they can relate, and the rules. The knowledge graph is the data: 170 real entities and 973 triples that follow that model. We made the ontology first.

中文：Ontology 是模型，規定有哪些種類的東西、彼此能有什麼關係、有哪些規則。知識圖譜是實際的資料，170 個實體、973 條關係，照著這個模型建出來。我們是先做 Ontology，再抽資料。

*File: `ontology/ontology.md`, `kg/triples.csv`*

---

**3. Can you show one fact that was inferred, not written in the data?**

EN: Sure. The data says professor P02 is in the IM department, and the IM department is part of NTUST. From those two, rule R3 adds "P02 is affiliated with NTUST". No text says that directly. In the triples file the row is marked "inferred" and names the rule.

中文：可以。資料寫 P02 教授屬於資管系，資管系屬於台科大，規則 R3 就推出「P02 隸屬台科大」。沒有任何文字直接這樣寫。在 triples 檔裡，這一列標成 inferred，也寫了是哪條規則。

*File: `ontology/ontology.md` §5, `kg/triples.csv`*

---

**4. Where is your data not enough?**

EN: A few places. The web texts are AI-made summaries, not the original pages. Nobody has research interests in the data. The lab rooms in the VR tour don't have a floor. And some links come from our own rules; for example, no file directly says "projects are funded by TACC". We logged 21 gaps like these instead of guessing.

中文：有幾個地方。網頁文字是 AI 整理的摘要，不是原文；資料裡沒有任何人的研究領域；VR 裡的實驗室房間沒寫在幾樓；有些關係是我們的規則產生的，例如「計畫由 TACC 資助」資料並沒有直接寫。這類缺口共 21 個，我們記在紀錄檔裡，沒有自己猜。

*File: `kg/gaps.log`, README "Limitations"*

---

**5. Why did traditional RAG tie on Q4? Does that mean GraphRAG is not needed?**

EN: In Q4 the whole answer is one sentence in one document, so text search finds it easily. GraphRAG helps when you have to combine facts from different files, count something, or find a path, like in Q2, Q3 and Q5. So we kept the tie in the results.

中文：Q4 的答案剛好在同一份文件的同一句話裡，文字搜尋很容易就找到。要跨檔案組合、計數或找路徑的題目，例如 Q2、Q3、Q5，才需要 GraphRAG。所以平手的結果我們照樣列出來。

*File: `rag/comparison.md`*

---

**6. Did you use an LLM like ChatGPT or Claude?**

EN: Not for the results. The whole pipeline runs offline with Python libraries. There's an optional LLM step in the code, but we never ran it, so no result comes from an LLM. Two things to be open about: the six web summaries in the data folder were made with an AI tool, and we treat them as input. And parts of our code and documents were written with help from AI tools, which we then checked ourselves.

中文：結果沒有用到。整個流程用 Python 函式庫離線執行。程式裡有一個選用的 LLM 步驟，但從沒執行過，所以沒有任何結果來自 LLM。有兩件事要老實說：資料夾裡 6 份網頁摘要是用 AI 工具整理的，我們把它當作輸入資料；另外，部分程式與文件有用 AI 工具協助撰寫，結果經過我們自己檢查。

*File: README "Limitations / Methods"*

---

**7. How does GraphRAG find the answer for a multi-hop question?**

EN: It first finds the entities in the question with an alias table. Then the ontology decides which relations to follow, and it takes a small subgraph around those entities. On that subgraph it walks a path pattern, counts, or finds a shortest path. The answer is written from the triples it used, each with its source file, and it prints the path too.

中文：先用別名表找出問題裡的實體，再由 Ontology 決定要沿著哪些關係走，取出這些實體周圍的小子圖。接著在子圖上照路徑樣式走、計數或找最短路徑。最後用用到的 triples 組出答案，每條都附來源檔，走過的路徑也會印出來。

*File: `rag/graphrag.py`, `rag/demo.py --q 5`*

---

**8. How did you make sure the extracted facts are correct?**

EN: Every triple keeps its source file, so anyone can check it. The ontology checks domain and range, which rejected and logged 14 wrong triples. And each time the pipeline runs, it checks the expected answers of Q1 to Q5 automatically.

中文：每條關係都留著來源檔，誰都可以回頭查。Ontology 會檢查 domain 和 range，擋下 14 條錯的並記錄下來。另外，每次執行流程都會自動檢查 Q1 到 Q5 的預期答案。

*File: `kg/rejected_triples.log`, `kg/queries.md`*

---

**9. What did graph machine learning discover?**

EN: The VR tour connects to the organizations mostly through two signs we photographed. About 42% of the shortest paths go through the floor directory and about 40% through the TWISC plaque. These are approximate shares of shortest paths. TACC also has the highest betweenness; it sits between the national network, NTUST and the tour.

中文：VR 導覽連到組織，主要靠我們拍到的兩塊牌子：大約 42% 的最短路徑經過樓層指示牌，大約 40% 經過 TWISC 門牌（最短路徑的大約比例）。另外 TACC 的 betweenness 最高，它夾在全國網絡、台科大和導覽之間。

*File: `graphml/analysis.md`*

---

**10. What are the limitations, and what would you do next?**

EN: The graph is small, there's no research-area data, and the comparison has only 6 questions with no formal metric. Next we'd add research interests so we can find research groups, and connect the KG back to the VR tour so people can ask questions there.

中文：圖很小，資料沒有研究領域，比較也只有 6 題，沒有正式的指標。下一步想補上研究領域，才能找出研究群；也想把知識圖譜接回 VR 導覽，讓人在導覽裡直接發問。

*File: `graphml/analysis.md`, README*
