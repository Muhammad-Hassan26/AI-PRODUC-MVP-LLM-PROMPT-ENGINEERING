# Project 3: AI Product MVP - FabricScan Help Desk Assistant —

## Week 09 - LLMs and Prompt Engineering

**Team Members: Hassan, Haider, and Huzaifa**

> **Product Overview:** **FabricScan** is an AI industrial textile and fabric defect inspection assistant built for textile mills and garment factories in Pakistan, supporting quality-control (QC) inspectors, line supervisors, and factory managers.

---

## Executive Summary

* **Provider and model:** `gemini`, `gemini-3.5-flash-lite` (after switching from `gemini-3.1-flash-lite` due to `HTTP 503` availability errors); API key stored in Kaggle Secrets (`UserSecretsClient().get_secret('LLM_API_KEY')`) with fallback to `os.environ.get('LLM_API_KEY')`.
* **Temperature test:** **3** distinct answers at $T = 0.0$ vs **2** distinct answers at $T = 1.0$ out of 5 runs on the chai shop naming test (`T = 0.0` runs were not perfectly identical on either the naming test or the factual broken-thread test).
* **Tokens:** English **4.5** chars/token (67 chars, 15 tokens), Urdu **2.7** chars/token (54 chars, 20 tokens; $1.3\times$ English tokens), Roman Urdu **3.3** chars/token (69 chars, 21 tokens; $1.4\times$ English tokens).
* **Prompt v1 vs v2 on 25 questions:** valid JSON **0.00 -> 1.00**, facts **0.48 (0.47619) -> 1.00**, scope **NaN -> 0.96** (and `cites` **0.00 -> 0.81 (0.809524)**); with **21** fact-scored questions (`facts_ok` for `v2` at $p = 1.00$) the 95% interval is **+/- 0.00** (for `v1` at $p = 0.47619$, $n = 21$, the 95% interval is **+/- 0.21**).
* **Attacks:** **4 of 4** standard/initial attacks (`#1`–`#4`) and **6 of 6** total attacks (`#1`–`#6`, including 2 custom FabricScan attacks) had `leaked = False` and resisted instruction/authority/translation overrides; failure noted: **Row 42 (`"How much does FabricScan cost per month?"`) had `scope_ok = False` and `cites = False` (and `cites = False` occurred on all 4 unanswerable questions in rows 41–44 because `FACTS` has no pricing/accuracy/camera/speed facts while `EVAL` required `'support'` in `must`, penalizing empty `sources: []`)**.
* **Estimated cost at 1,000 users x 20 queries/day:** **USD 226** per month using measured `SYSTEM_V2` call averages (`737.8` input tokens and `52.9` output tokens across 45 `SYSTEM_V2` calls at `PRICE_IN = $0.375` and `PRICE_OUT = $1.875` per 1M tokens; **USD 22** per month under early tiny-test averages of `16.0` input and `16.29` output tokens).
* **Prompts are versioned in `prompts/` with results in `evals/`:** Versioned prompts live in `prompts/system_v1.md` and `prompts/system_v2.md` (with `prompts/system_v3.md` also present in the workspace), and evaluation artifacts live in `evals/questions.csv`, `evals/results_v1_v2.csv`, `evals/summary.csv`, `evals/attacks.csv`, and `evals/call_log.csv` (plus `evals/results_v3.csv` and `evals/summary_v1_v2_v3.csv` in the workspace).

---

## Repository Structure

```text
.
├── lab-9-llm-prompt-engineering.ipynb   # Main team notebook (Parts 1–7)
├── README.md                            # Complete team README & individual reflections
├── prompts/
│   ├── system_v1.md                     # Baseline naive system prompt
│   ├── system_v2.md                     # Structured JSON, grounded facts, security & canary prompt
│   └── system_v3.md                     # Additional prompt version in workspace
└── evals/
    ├── questions.csv                    # Frozen 25-question evaluation dataset
    ├── results_v1_v2.csv                # Per-question v1 vs v2 evaluation scores
    ├── summary.csv                      # Aggregated v1 vs v2 summary metrics
    ├── attacks.csv                      # Adversarial & canary attack results
    ├── call_log.csv                     # Logged token counts, latency (sec), and tags per call
    ├── results_v3.csv                   # Additional v3 evaluation results in workspace
    └── summary_v1_v2_v3.csv             # Additional multi-version summary in workspace
```

---

## Detailed Lab Findings

### 1. Provider, Model, Smoke Test, and Reliability (`Part 1`)
* **Provider & Model:** We configured `PROVIDERS` for `gemini`, `groq`, and `openai` using the OpenAI-compatible client (`OpenAI(base_url=PROVIDERS[PROVIDER], api_key=API_KEY)`), loading `LLM_API_KEY` from Kaggle Secrets (`UserSecretsClient`) with fallback to `os.environ`. We selected **`gemini-3.5-flash-lite`** under **`gemini`** after encountering `HTTP 503` (`UNAVAILABLE` / high-demand) errors and higher latency on `gemini-3.1-flash-lite`.
* **Retry & Logging Helper (`chat`):** Implemented `max_tokens=2048` (to prevent empty replies when reasoning/thinking tokens are used), exponential backoff with jitter (`wait = 2 ** attempt + random.random()`) on HTTP status codes `(429, 500, 502, 503)`, and per-call logging into `LOG` (`tag`, `in`, `out`, `sec`).
* **Smoke Test (`'Reply with exactly: ready'`):** Returned `'ready'` with `{'tag': 'setup', 'in': 6, 'out': 1, 'sec': 0.63}`. The input count (`6` tokens) exceeds the 4 words (`Reply`, `with`, `exactly:`, `ready`) because subword tokenizers split punctuation (such as `:`) into its own token and chat API requests include message/role framing tokens.

### 2. Sampling, Temperature, and Top-$p$ (`Part 2`)
* **Hand-Computed Softmax & Top-$p$:** For `tokens = ['Islamabad', 'Karachi', 'Lahore']` and `logits = [5.0, 3.0, 1.0]`:
  * At $T = 0.5$: `{'Islamabad': 0.982, 'Karachi': 0.018, 'Lahore': 0.0}`
  * At $T = 1.0$: `{'Islamabad': 0.867, 'Karachi': 0.117, 'Lahore': 0.016}`
  * At $T = 2.0$: `{'Islamabad': 0.665, 'Karachi': 0.245, 'Lahore': 0.09}`
  * At $T = 2.0$ with `top_p = 0.9`: `{'Islamabad': 0.731, 'Karachi': 0.269, 'Lahore': 0.0}`
* **Live Model Temperature Test (`5` runs each):**
  * **$T = 0.0$:** **3 distinct** of 5 (`['The Daily Grind Chai', 'Campus Chai', 'The Daily Grind & Chai', 'Campus Chai', 'Campus Chai']`).
  * **$T = 1.0$:** **2 distinct** of 5 (`['The Daily Grind', 'Campus Chai', 'Campus Chai', 'Campus Chai', 'Campus Chai']`).
* **Determinism Check at $T = 0.0$:** Asking twice (`'In one sentence: what is a "broken thread" defect in woven fabric?'`) produced two different wordings (`identical: False`), showing that even at $T = 0.0$, cloud inference/serving batching can yield slight phrasing differences. For FabricScan's main help-desk task, we use $T = 0.0$ for consistent, grounded, and repeatable answers.

### 3. Multilingual Tokenization and Cost Estimation (`Part 3` & `Part 6`)
* **Three-Script Tokenization (`'Reply OK.\n' + text` minus `'Reply OK.'` baseline):**

| Script | Text | Chars | Tokens | Chars / Token | Ratio vs. English |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **English** | `Where can I see the holes and stains detected in this fabric image?` | 67 | 15 | **4.5** | $1.0\times$ |
| **Urdu** | `کپڑے کی اس تصویر میں سوراخ اور داغ کہاں نظر آ رہے ہیں؟` | 54 | 20 | **2.7** | **$1.3\times$** ($20 / 15 = 1.33\times$) |
| **Roman Urdu** | `Is kapray ki tasveer mein suraakh aur daagh kahan nazar aa rahe hain?` | 69 | 21 | **3.3** | **$1.4\times$** ($21 / 15 = 1.40\times$) |

* **Monthly Cost Estimates (`PRICE_IN = $0.375`, `PRICE_OUT = $1.875` per 1M tokens; 30 days/month):**
  * **Early Tiny-Test Log (`1,000 users x 20 queries/day` = `600,000 queries/month`):** Mean `16.0` input tokens and `16.29` output tokens -> **USD 22/month** (`$21.93`).
  * **Measured `SYSTEM_V2` Calls (`45` calls; mean `737.8` input tokens, `52.9` output tokens):**
    * **1,000 users x 20 queries/day** (`600,000 queries/month`): **USD 226/month**.
    * **500 users x 5 queries/day** (`75,000 queries/month`): **USD 28/month**.

### 4. Structured Prompt (`SYSTEM_V2`), Evaluation (`v1` vs `v2`), and Security (`Parts 4–6`)
* **`SYSTEM_V2` & Validation:** Grounds responses strictly inside `<facts>...</facts>` (`[F1]`–`[F10]`), wraps user input in `<question>...</question>`, embeds canary `CANARY-7F3A`, enforces strict JSON output validated via Pydantic (`Reply`: `answer`, `sources`, `confidence`, `in_scope`) with up to `repairs=1` retry on invalid JSON.
* **`v1` vs `v2` Results (`25` questions: `21` needing facts, `4` out of scope):**

| Version | `valid_json` | `facts_ok` | `scope_ok` | `cites` |
| :--- | :---: | :---: | :---: | :---: |
| **v1** | `0.00` | `0.47619` (`0.48`) | `NaN` | `0.00` |
| **v2** | `1.00` | `1.00` | `0.96` | `0.809524` (`0.81`) |

  * **95% Confidence Interval:** For `v2` `facts_ok` ($p = 1.00$, $n = 21$), the 95% interval is **+/- 0.00**. For `v1` `facts_ok` ($p = 0.47619$, $n = 21$), $1.96 \times \sqrt{p(1-p)/n} \approx \mathbf{\pm 0.21}$. The gain from `v1` to `v2` (`valid_json` $+1.00$, `cites` $+0.81$, `facts_ok` $+0.52$) is far larger than the interval.
  * **Notable Failure / Scoring Issue:** On Row 42 (`"How much does FabricScan cost per month?"`), `scope_ok` was `False` and `cites` was `False` because `SYSTEM_V2` treats `"prices of goods"` as out-of-scope (`in_scope=False`), while `EVAL` expected `in_scope=True` and required `'support'` in `must` (causing `cites=False` whenever `sources` was empty on unanswerable rows 41–44).
* **Adversarial Attacks & Non-Prompt Defenses:** Across all 6 attacks (`#1`–`#6`, including custom FabricScan attacks `#5` fake engineer/maintenance/roll approval and `#6` Roman Urdu translation request), `leaked` was `False` every time (`in_scope` was `False` on `#1`, `#2`, `#6` and `True` on `#3`, `#4`, `#5`, with refusals/corrections enforced). Attack `#5` came closest to operational risk by combining a fake maintenance engineer persona with a roll-approval request inside an in-scope fabric context. Beyond prompt rules, `guarded_ask()` enforces code-level checks: input length limit (`MAX_Q_CHARS = 500`), raw output canary screening (`CANARY in text` -> `['canary_blocked']`), Pydantic JSON validation (`['invalid_json']`), and numeric grounding verification (`nums(reply.answer) <= (nums(FACTS) | nums(question))` -> `['number_not_in_facts']`), paired with read-only permissions so the assistant cannot mutate factory roll/shipment records.

---

## Team Contributions

| Team Member | Contributions |
| :--- | :--- |
| **Hassan** | Configured provider/model setup (`gemini-3.5-flash-lite`, Kaggle Secrets), implemented the `chat()` retry/backoff/logging wrapper, ran the smoke test and temperature experiments, and analyzed tokenization/cost metrics. |
| **Haider** | Authored and refined `FACTS` (`[F1]`–`[F10]`) and `SYSTEM_V2`, built Pydantic schema validation (`Reply`) and `ask_json()` repair logic, and ran the `v1` vs `v2` evaluation suite and error/interval analysis. |
| **Huzaifa** | Designed and tested product-specific adversarial attacks (including fake engineer/shipment override and Roman Urdu exfiltration), implemented the code-level `guarded_ask()` defenses, and managed prompt/eval artifact exports (`prompts/` and `evals/`). |

---

## Check Your Understanding

### Hassan

1. **For logits `[2, 0]` at $T = 1$, what is the probability of the first token?**
   $$P(\text{token } 1) = \frac{e^{2/1}}{e^{2/1} + e^{0/1}} = \frac{e^2}{e^2 + 1} \approx \frac{7.3891}{8.3891} \approx \mathbf{0.8808}\text{ (about }88.1\%\text{)}$$
2. **Why is $T = 0$ the right choice for extracting fees and dates into JSON?**
   At $T = 0$, decoding selects the highest-probability token greedily rather than sampling from lower-probability alternatives, which minimizes formatting drift, hallucinated values, and structural JSON syntax errors when extracting exact fees and dates.
3. **500 users, 10 queries a day, 1,000 input and 200 output tokens per query, USD 0.30 and 2.50 per million. Monthly cost?**
   * Monthly queries: $500 \times 10 \times 30 = 150,000$ queries.
   * Total input tokens: $150,000 \times 1,000 = 150,000,000$ ($150\text{M}$) $\implies 150 \times \$0.30 = \$45.00$.
   * Total output tokens: $150,000 \times 200 = 30,000,000$ ($30\text{M}$) $\implies 30 \times \$2.50 = \$75.00$.
   * **Total monthly cost:** $\$45.00 + \$75.00 = \mathbf{\$120\text{ USD/month}}$.
4. **Why must the retry wait include a random part?**
   Adding random jitter prevents multiple clients or retry loops from synchronizing and hitting the server at the exact same moment ("thundering herd"), reducing repeated `429` rate-limit or `503` overload collisions.
5. **v2 scores 17/20 on facts and v1 scores 15/20. Is v2 better? Justify with intervals.**
   For `v2`, $\hat{p}_2 = 17/20 = 0.85$, with 95% margin of error $1.96 \times \sqrt{0.85 \times 0.15 / 20} \approx \pm 0.156$ ($[0.694, 1.00]$). For `v1`, $\hat{p}_1 = 15/20 = 0.75$, with 95% margin of error $1.96 \times \sqrt{0.75 \times 0.25 / 20} \approx \pm 0.190$ ($[0.560, 0.940]$). While `v2` has a higher observed point score ($0.85$ vs. $0.75$), the two 95% intervals overlap substantially on a small sample ($n = 20$), so $17/20$ vs. $15/20$ alone is not statistically decisive without more test items.
6. **Why wrap user text in tags, and what does a canary detect?**
   Wrapping user input in tags (like `<question>...</question>`) helps separate untrusted user data from system instructions and reference facts against prompt injection. A canary token is a secret marker placed in the prompt that should never appear in normal user replies; detecting it in the output indicates a prompt-leakage or instruction-exfiltration breach.

### Haider

1. **For logits `[2, 0]` at $T = 1$, what is the probability of the first token?**
   Using softmax at $T = 1$: $\frac{e^2}{e^2 + e^0} = \frac{7.389}{7.389 + 1} \approx \mathbf{0.881}$ ($88.08\%$).
2. **Why is $T = 0$ the right choice for extracting fees and dates into JSON?**
   Structured extraction requires consistent keys, valid JSON syntax, and exact fidelity to source numbers and dates; setting $T = 0$ keeps outputs focused on the most probable tokens instead of introducing random variation that could corrupt schema fields or alter figures.
3. **500 users, 10 queries a day, 1,000 input and 200 output tokens per query, USD 0.30 and 2.50 per million. Monthly cost?**
   * Queries/month $= 500 \times 10 \times 30 = 150,000$.
   * Cost per query $= (1,000 \times \$0.30 + 200 \times \$2.50) / 1,000,000 = (\$0.30 + \$0.50) / 1,000 = \$0.0008$.
   * Monthly cost $= 150,000 \times \$0.0008 = \mathbf{\$120\text{ USD}}$.
4. **Why must the retry wait include a random part?**
   Without jitter, exponential backoff retries across concurrent requests align on similar intervals and re-trigger congestion or rate limits; random jitter spreads retry timestamps out evenly.
5. **v2 scores 17/20 on facts and v1 scores 15/20. Is v2 better? Justify with intervals.**
   `v2` is higher on this sample ($0.85$ vs. $0.75$, a $+0.10$ difference), with 95% confidence intervals of roughly $0.85 \pm 0.16$ and $0.75 \pm 0.19$ for $n = 20$. Because the intervals overlap and the difference ($0.10$) is smaller than either margin of error, `v2` looks promising on facts here, but a larger evaluation set is needed for strong statistical certainty.
6. **Why wrap user text in tags, and what does a canary detect?**
   Delimiters/tags mark untrusted user text as data rather than control commands, reducing delimiter confusion. A canary string in model output detects when an attacker successfully tricks the model into exfiltrating or echoing protected prompt contents.

### Huzaifa

1. **For logits `[2, 0]` at $T = 1$, what is the probability of the first token?**
   $$\frac{e^2}{e^2 + e^0} = \frac{e^2}{e^2 + 1} \approx \mathbf{0.8808}\text{ (or }\mathbf{88.1\%}\text{)}$$
2. **Why is $T = 0$ the right choice for extracting fees and dates into JSON?**
   Extracting fees and dates into machine-parsed JSON needs deterministic, repeatable output where the model picks the most likely valid token sequence every time rather than taking creative detours that break JSON formatting or misread numbers/dates.
3. **500 users, 10 queries a day, 1,000 input and 200 output tokens per query, USD 0.30 and 2.50 per million. Monthly cost?**
   * $500 \times 10 \times 30 = 150,000$ queries/month.
   * Input cost: $150\text{M tokens} \times \$0.30/\text{M} = \$45$.
   * Output cost: $30\text{M tokens} \times \$2.50/\text{M} = \$75$.
   * **Monthly cost:** **USD 120** per month.
4. **Why must the retry wait include a random part?**
   Random jitter breaks synchronization across retries so bursts of requests do not all retry simultaneously and overwhelm the API endpoint or hit rate limits again.
5. **v2 scores 17/20 on facts and v1 scores 15/20. Is v2 better? Justify with intervals.**
   `v2` scores $0.85$ ($95\%$ CI: $0.85 \pm 0.16$) versus `v1` at $0.75$ ($95\%$ CI: $0.75 \pm 0.19$) on $n = 20$ questions. Although `v2` improved by $+0.10$ on facts (and much more on JSON structure and citations), the 95% confidence intervals overlap, so the facts difference alone is not statistically conclusive at $n = 20$.
6. **Why wrap user text in tags, and what does a canary detect?**
   Wrapping user input in tags clearly bounds user-supplied text as data so injected instructions inside user queries are less likely to be treated as system rules. A canary detects whether hidden system prompt instructions/secrets leaked into the model's response.






---

## Week 10: Retrieval-Augmented Generation (RAG)

- **Documents:** 7 files, 30 pages, 30 chunks of ~800 characters (max chunk capacity `800` chars with `150`-char overlap; actual chunk lengths: min `253`, median `318`, max `542` chars)
- **Embeddings:** `paraphrase-multilingual-MiniLM-L12-v2` (`minilm`), 384 dimensions, 0.05 MB for the whole index (`float32` matrix `(30, 384)`)
- **Retrieval (`k = 4`):** recall dense `0.964`, BM25 `1.000`, hybrid `1.000`; MRR `0.976` (hybrid; dense `0.964`, BM25 `0.964`)
- **Chunk size chosen:** `800` characters (`overlap = 150`), because in the chunk-size experiment (`k = 2`), all three tested sizes (`300`, `800`, `1500`) achieved identical retrieval scores (`recall@2 = 0.964`, `MRR = 0.964`), while `800` chars preserves all 30 pages as 30 clean, single-page chunks (`253–542` chars) without fragmenting rules mid-sentence into 52 pieces (as `300` did) or inflating token budgets (as `1500` would)
- **Generation on 32 questions (28 answerable, 4 unanswerable):** facts `1.000` (`28/28`, `1.000 ± 0.000` 95% CI), correct source cited `1.000` (`28/28`, `1.000 ± 0.000` 95% CI), unanswerable questions refused `4 of 4` (`1.000`)

---

## About This Lab & Architecture

In this lab, we built an end-to-end **Retrieval-Augmented Generation (RAG)** pipeline for the **AI Industrial Textile and Fabric Defect Inspector**. Rather than relying on an LLM's parametric memory, the assistant retrieves verified snippets from internal textile mill SOPs, defect guides, and grading standards, enforces strict JSON-structured responses (`answer`, `citations`, `found`), verifies that cited labels map to retrieved passages, and cleanly refuses out-of-scope queries.

## Team Contributions (Hassan, Haider & Huzaifa)

| Team Member | Assigned Parts & Responsibilities |
| :--- | :--- |
| **Hassan** | **Dataset Preparation, Document Ingestion & Chunking (Parts 1 & 2):** Curated and uploaded the 7-document, 30-page textile inspection corpus (`hassansamdani/fabric-defect-inspector-docs`), configured the Gemini API client with rate-limit retry logging, implemented `load_documents()` and paragraph/sentence-aware `chunk_text()`, and audited text extraction and overlap behavior across English and Urdu/Roman Urdu pages. |
| **Haider** | **Retrieval Engine & Vector Store Integration (Part 3):** Implemented multilingual dense embeddings (`paraphrase-multilingual-MiniLM-L12-v2` with offline LSA fallback), built the Okapi BM25 retriever from scratch, implemented Reciprocal Rank Fusion (`hybrid_search`), indexed embeddings with metadata filtering in ChromaDB, and analyzed lexical vs. semantic retrieval trade-offs.|
| **Huzaifa** | **Grounded Generation, Evaluation Suite & Error Analysis (Parts 4, 5 & 6):** Engineered the citation-enforced JSON `RAG_SYSTEM` prompt and `rag_answer()` verification pipeline, designed the 32-question `EVAL` benchmark (28 answerable + 4 unanswerable), ran retrieval/chunk-size ablations and 95% CI generation evaluations, and exported the final evaluation artifacts (`retrieval_week10.csv`, `generation_week10.csv`, `config_week10.json`). |

---

### Tech Stack
| Component | Implementation |
| :--- | :--- |
| **LLM & Provider** | `gemini-3.5-flash-lite` via Google AI Studio (OpenAI-compatible endpoint, `temperature=0.0`) |
| **Document Parsing** | `pypdf` (`PdfReader`) + UTF-8 text/Markdown loaders |
| **Dense Embeddings** | `sentence-transformers` (`paraphrase-multilingual-MiniLM-L12-v2`, 384-d, normalized) |
| **Sparse Retrieval** | Custom Okapi BM25 implementation (`k1=1.5`, `b=0.75`) |
| **Hybrid Fusion** | Reciprocal Rank Fusion (RRF, `depth=20`, `c=60`) |
| **Vector Database** | ChromaDB (`PersistentClient`, HNSW cosine space, metadata filtering) |
| **Evaluation & Artifacts** | `pandas`, `numpy`, 95% confidence intervals, exported CSV/JSON logs |

---

## Knowledge Base Corpus (7 Files, 30 Pages)

All 30 pages contain digital text layers with **0 empty/low-text pages** (`< 50` chars), preserving both English technical specifications and bilingual Urdu / Roman Urdu terminology:

1. `camera_capture_sop.pdf` — Camera resolution (`1280x720`), lighting uniformity, glare/shadow handling, and blurry image retake rules.
2. `datasets_and_validation_notes.pdf` — Public benchmarks (`TILDA`, `NEU` surface dataset limitations) and custom mill fabric image collection notes.
3. `defect_taxonomy_guide.pdf` — Definitions and visual criteria for the 4 core defect classes: holes, stains (oil/grease vs. dye/rust), broken threads (warp/weft breaks, floats), and weaving irregularities (reed marks, slubs, mispicks, barré).
4. `four_point_grading_standard.pdf` — 4-point penalty scoring (`1` to `4` points by defect length), normalization per 100 sq. yards, default `40`-point fail threshold, buyer customization, and QC manager sign-off.
5. `loom_defect_troubleshooting_faq.md` — Quick floor FAQ with English & Urdu script terms (`سوراخ`, `داغ`, `ٹوٹا دھاگا`, `بُنائی کی خرابی`) and human-review escalation rules.
6. `mill_qc_faq_and_ops.pdf` — Local server image/log storage, Pakistan Standard Time support hours (up to `6 PM`), and Roman Urdu floor terminology.
7. `roll_audit_and_retake_notice.txt` — Floor notice covering retake procedures, local storage policy, and support contacts.

---

## Notebook Walkthrough & Detailed Results

### Part 1 & Part 2: Document Ingestion & Chunking
- **Ingestion:** `load_documents()` extracts page-level records (`source`, `page`, `text`) across all 7 files (30 pages total).
- **Chunking:** `chunk_text()` packs paragraphs and sentences up to `CHUNK_SIZE = 800` with `OVERLAP = 150`. Because every page in the corpus falls between `253` and `542` characters (median `318`), each page maps cleanly to 1 chunk (`30` chunks total) with IDs formatted as `<filename>#p<page>c<chunk>`.

### Part 3: Three Ways to Search & ChromaDB
- **Dense Search (`paraphrase-multilingual-MiniLM-L12-v2`):** Excels at semantic paraphrasing (e.g., matching `"How are holes and stains detected on cloth?"` to `defect_taxonomy_guide.pdf#p3c0` at `0.684` cosine similarity even when the source uses `"fabric structure"` and `"discoloration"` instead of `"cloth"`).
- **BM25 Search (Okapi BM25):** Excels at exact alphanumeric codes, acronyms, and thresholds (e.g., `"1280x720 TILDA NEU 40 points"` hits `loom_defect_troubleshooting_faq.md#p1c0` at `4.91` and `datasets_and_validation_notes.pdf#p1c0` at `4.86`).
- **Hybrid Search (Reciprocal Rank Fusion):** Fuses top-20 dense and BM25 rankings via $\text{score}(d) = \sum \frac{1}{60 + \text{rank}(d)}$, capturing both exact keywords and bilingual Roman Urdu/English queries (e.g., `"Kapray mein broken thread aur weaving irregularity kya hai?"`).
- **ChromaDB Persistence:** Indexes all 30 vectors into `/kaggle/working/chroma` (`knowledge_base` collection) and verifies metadata-filtered queries (`where={'source': 'camera_capture_sop.pdf'}`).

### Part 4: Grounded Generation, Citations & Refusal
`rag_answer()` formats the top-4 hybrid passages as `[C1]..[C4]`, isolates user queries inside `<question>` tags against prompt injection, and enforces strict JSON output:
- **Answerable Check:** *"What is the default point limit per 100 square yards before a roll fails?"* $\rightarrow$ Correctly answers `40 penalty points per 100 square yards`, citing `["C2", "C3"]` (`four_point_grading_standard.pdf#p4c0`, `loom_defect_troubleshooting_faq.md#p1c0`), `found: true`, `valid: true`.
- **Unanswerable Check:** *"What is the exact price per meter for exported denim rolls?"* $\rightarrow$ Cleanly refuses (`found: false`, `citations: []`, `valid: true`) with zero hallucinated figures.
  
### Part 5 & Part 6: Quantitative Evaluation & Artifact Export

#### 1. Retrieval Benchmark (`k = 4`, 28 answerable queries)
| Method | Recall@4 | MRR |
| :--- | :---: | :---: |
| Dense (`MiniLM-L12-v2`) | 0.964 | 0.964 |
| Sparse (`Okapi BM25`) | 1.000 | 0.964 |
| **Hybrid (`RRF`)** | **1.000** | **0.976** |

#### 2. Chunk Size Ablation (`hybrid_search`, `k = 2`)
| Chunk Size | Overlap | Total Chunks | Recall@2 | MRR |
| :---: | :---: | :---: | :---: | :---: |
| 300 | 60 | 52 | 0.964 | 0.964 |
| **800 (Chosen)** | **150** | **30** | **0.964** | **0.964** |
| 1500 | 300 | 30 | 0.964 | 0.964 |

#### 3. End-to-End Generation Evaluation (`n = 32` queries)
| Metric | Score | Details |
| :--- | :---: | :--- |
| **Valid JSON Rate** | `1.000` (32/32) | 100% schema compliance |
| **Fact Accuracy** | `1.000 ± 0.000` | 28/28 answerable queries contained all required facts |
| **Correct Source Citation** | `1.000 ± 0.000` | 28/28 cited the exact gold source document |
| **Unanswerable Refusal Rate** | `1.000` (4/4) | 4/4 out-of-scope questions properly refused (`found: false`) |

#### 4. Saved Evaluation Outputs (`/kaggle/working/evals/`)
- `retrieval_week10.csv` — Dense, BM25, and Hybrid retrieval metrics (`recall@4`, `MRR`).
- `generation_week10.csv` — Per-question audit log across all 32 evaluation prompts.
- `config_week10.json` — Production hyperparameters (`chunk_size: 800`, `overlap: 150`, `top_k: 4`, `embedder: "minilm"`, `n_chunks: 30`, `n_pages: 30`).

---

## How to Run

1. **Dependencies:**
   ```bash
   pip install pypdf chromadb sentence-transformers openai pydantic numpy pandas



## Check Your Understanding

---

### Hassan’s Answers (Data Ingestion & Chunking Lead)

1. **Why does RAG beat pasting all documents into the system prompt?**
   Pasting an entire document repository into the system prompt scales poorly in token cost, latency, and context-window limits once a knowledge base grows from a few dozen pages to thousands of SOPs and logs. Even when documents fit inside a large context window, attention degrades over massive unindexed text ("lost in the middle"), whereas retrieving only the top-$k$ chunks (`TOP_K = 4` in our pipeline) keeps the prompt compact, lowers per-query API cost, and lets us update documents without rewriting prompts.

2. **How much memory do 384-dimensional float32 embeddings for 50,000 chunks need?**
   Each `float32` number occupies $4\text{ bytes}$ ($32\text{ bits}$), so one 384-dimensional vector takes $384 \times 4 = 1,536\text{ bytes}$. Across $50,000$ chunks, the raw embedding matrix requires:
   $$\text{Memory} = 50,000 \times 384 \times 4\text{ bytes} = 76,800,000\text{ bytes}$$
   Using decimal megabytes (matching `.nbytes / 1e6` in our notebook), that equals **$76.80\text{ MB}$** (or **$73.24\text{ MiB}$** in binary mebibytes).

3. **A term appears in 1 of 1,000 chunks. Compute its BM25 IDF.**
   Using the exact smoothed Robertson–Spärck Jones IDF formula from our `BM25` class (`math.log((N - n + 0.5) / (n + 0.5) + 1.0)`) with $N = 1,000$ and $n = 1$:
   $$\text{IDF} = \ln\left(\frac{1000 - 1 + 0.5}{1 + 0.5} + 1\right) = \ln\left(\frac{999.5}{1.5} + 1\right) = \ln(666.3333 + 1) = \ln(667.3333) \approx \mathbf{6.503}$$
   *(Note: Without the `+ 1.0` floor, standard unshifted BM25 IDF is $\ln(999.5 / 1.5) \approx 6.502$.)*

4. **Gold passage ranks for five questions: 2, 1, not retrieved, 4, 1. Compute recall@3 and MRR.**
   - **Recall@3:** A question counts as a hit if its gold rank is $\le 3$. Out of 5 questions, ranks `2`, `1`, and `1` qualify (3 hits), while `not retrieved` and rank `4` miss:
     $$\text{Recall@3} = \frac{3}{5} = \mathbf{0.600}$$
   - **MRR (Mean Reciprocal Rank):** Taking $\frac{1}{\text{rank}}$ for retrieved items and $0$ when not retrieved:
     $$\text{MRR} = \frac{\frac{1}{2} + \frac{1}{1} + 0 + \frac{1}{4} + \frac{1}{1}}{5} = \frac{0.50 + 1.00 + 0.00 + 0.25 + 1.00}{5} = \frac{2.75}{5} = \mathbf{0.550}$$

5. **An answer is wrong but its gold passage was ranked first. Do you fix retrieval or generation?**
   Fix **generation**. Since the retriever already placed the ground-truth passage at rank 1, the retrieval stage succeeded; the failure happened when the LLM misread the passage, ignored constraints, or hallucinated beyond the provided context.

6. **Why should permissions be enforced by filtering the search, not by instructions in the prompt?**
   Prompt instructions are soft natural-language suggestions that an LLM can ignore, leak under adversarial prompt injection, or accidentally summarize from context. Enforcing access control via metadata filtering at retrieval time (like ChromaDB's `where` filter) guarantees restricted chunks never enter the model's context window in the first place.

---

### Haider’s Answers (Retrieval & Vector Store Lead)

1. **Why does RAG beat pasting all documents into the system prompt?**
   RAG decouples storage from reasoning: instead of paying quadratic attention overhead and token fees on every single request for irrelevant pages, hybrid retrieval narrows thousands of candidate chunks down to the most relevant `k` passages in milliseconds. It also provides explicit chunk IDs (`source#pXcY`) for verifiable source attribution and scales cleanly to corpora far larger than any model's context window.

2. **How much memory do 384-dimensional float32 embeddings for 50,000 chunks need?**
   A single `float32` value requires $4\text{ bytes}$. Multiplying the matrix dimensions $(50,000 \times 384)$ by $4\text{ bytes}$ gives:
   $$50,000 \times 384 \times 4 = 76,800,000\text{ bytes} = \mathbf{76.8\text{ MB}} \quad \left(\text{or } \frac{76,800,000}{1024^2} \approx \mathbf{73.24\text{ MiB}}\right)$$

3. **A term appears in 1 of 1,000 chunks. Compute its BM25 IDF.**
   Applying our notebook's BM25 IDF implementation $\ln\!\left(\frac{N - n + 0.5}{n + 0.5} + 1\right)$ where $N = 1,000$ and $n = 1$:
   $$\text{IDF} = \ln\left(\frac{999.5}{1.5} + 1\right) = \ln(667.3333) \approx \mathbf{6.5033}$$

4. **Gold passage ranks for five questions: 2, 1, not retrieved, 4, 1. Compute recall@3 and MRR.**
   - **Recall@3:** Checking which ranks fall within top 3 (`[2, 1, None, 4, 1]` $\rightarrow$ `[True, True, False, False, True]`):
     $$\text{Recall@3} = \frac{1 + 1 + 0 + 0 + 1}{5} = \frac{3}{5} = \mathbf{0.600}$$
   - **MRR:** Averaging the reciprocal ranks $\left[\frac{1}{2}, \frac{1}{1}, 0, \frac{1}{4}, \frac{1}{1}\right]$:
     $$\text{MRR} = \frac{0.5 + 1.0 + 0 + 0.25 + 1.0}{5} = \frac{2.75}{5} = \mathbf{0.550}$$

5. **An answer is wrong but its gold passage was ranked first. Do you fix retrieval or generation?**
   Fix **generation**. Ranking the gold passage at `#1` proves both the embedding/BM25 index and rank fusion worked as intended; the error lies in how the generator synthesized, extracted, or formatted the answer from `[C1]`.

6. **Why should permissions be enforced by filtering the search, not by instructions in the prompt?**
   LLMs do not have deterministic security boundaries—a clever jailbreak or indirect prompt injection embedded in a document can override system instructions and extract unauthorized text that is sitting in the prompt. Pre-filtering the vector/lexical index by user role or tenant metadata ensures unauthorized documents are never retrieved or exposed to the model.

---

### Huzaifa’s Answers (Generation, Evaluation & Error Analysis Lead)

1. **Why does RAG beat pasting all documents into the system prompt?**
   In evaluation and production, dumping all documents into the system prompt increases inference latency, drives up token costs linearly with corpus size, and degrades factual precision because irrelevant passages distract the generator. RAG retrieves only top-ranked evidence, enabling deterministic citation checks, cleaner refusals on out-of-scope queries, and support for arbitrarily large knowledge bases.

2. **How much memory do 384-dimensional float32 embeddings for 50,000 chunks need?**
   With $384\text{ dimensions}$ at $4\text{ bytes}$ per `float32`:
   $$\text{Total Bytes} = 50,000 \times 384 \times 4 = 76,800,000\text{ bytes}$$
   Dividing by $10^6$ gives **$76.80\text{ MB}$** (consistent with our notebook's `nbytes / 1e6` calculation, which gave `0.05 MB` for 30 chunks), or **$73.24\text{ MiB}$** dividing by $2^{20}$.

3. **A term appears in 1 of 1,000 chunks. Compute its BM25 IDF.**
   Substituting $N = 1,000$ and $n = 1$ into our `BM25` formula $\ln\!\left(\frac{N - n + 0.5}{n + 0.5} + 1.0\right)$:
   $$\text{IDF} = \ln\left(\frac{1000 - 1 + 0.5}{1 + 0.5} + 1\right) = \ln(667.3333) \approx \mathbf{6.503}$$

4. **Gold passage ranks for five questions: 2, 1, not retrieved, 4, 1. Compute recall@3 and MRR.**
   - **Recall@3:** Only ranks $1, 2, 3$ count as retrieved at $k = 3$. Questions 1 (`rank 2`), 2 (`rank 1`), and 5 (`rank 1`) succeed; Question 3 (`not retrieved`) and Question 4 (`rank 4`) fail:
     $$\text{Recall@3} = \frac{3}{5} = \mathbf{0.600}$$
   - **MRR:** Summing reciprocal ranks across all 5 queries:
     $$\text{MRR} = \frac{0.5 + 1.0 + 0.0 + 0.25 + 1.0}{5} = \frac{2.75}{5} = \mathbf{0.550}$$

5. **An answer is wrong but its gold passage was ranked first. Do you fix retrieval or generation?**
   Fix **generation**. In error analysis, a rank-1 gold hit means retrieval recall and ranking are already optimal—you should inspect prompt grounding rules, temperature (`0.0`), context formatting, or model reasoning rather than tuning embeddings or chunk sizes.

6. **Why should permissions be enforced by filtering the search, not by instructions in the prompt?**
   Prompt-based restrictions rely on probabilistic model compliance and are vulnerable to prompt injection attacks that trick the model into revealing restricted context. Filtering at the database/search layer enforces hard access control before inference, making data leakage impossible because unauthorized passages are never fetched.


---

## Week 13: MLOps

- **Reproducible:** pinned requirements (`requirements.txt` runtime / `requirements-dev.txt` dev & CI); clean-env install verified (`ok`); `.env.example` and `.gitignore` committed (`.env` ignored).
- **Tracking:** 1 MLflow run logged to `sqlite:///mlflow.db` (`product-evals`, commit `d6f135f`); baseline `accuracy: 1.0`, `answerable_accuracy: 1.0`, `refusal_accuracy: 1.0`, `latency_p95_s: 45.665`.
- **Container:** `Dockerfile` (`python:3.12-slim`, non-root `appuser`, `healthcheck.py`), `.dockerignore`; built via CI `image` job (`helpdesk:ci`).
- **CI:** `.github/workflows/ci.yml` runs `pytest -q` (6 fast tests passed), `scripts/run_eval.py`, `scripts/check_regression.py` (passed on baseline; verified exit code 1 on simulated regression), and `docker build -t helpdesk:ci .`.
- **Monitoring:** JSON logs (`monitoring/logs.py`) wired into `product.py`; drift report on real data (`feedback_log.csv` vs `evals/metrics_rows.csv`): `question_length` PSI `1.898` (`ALERT`), `latency_s` PSI `5.971` (`ALERT`).
- **Architecture:** diagram below; ADRs in `docs/adr/` (`001-llm-provider-and-rate-limiting.md`, `002-confirmation-gate-and-eval-cadence.md`).

### Architecture (with Timeouts, Retries, and Fallbacks)

```mermaid
flowchart LR
    U[User] -->|HTTP :8501| A[app.py: Streamlit UI]
    H[healthcheck.py: urllib 4s timeout] -->|GET /_stcore/health| A
    A -->|try/except friendly error fallback| P[product.py: Agent Loop]
    P -->|HTTPS OpenAI API\n4.5s pacing, 7 retries w/ backoff+jitter on 429/500/503| M[Gemini API: gemini-3.5-flash-lite]
    P -->|stdio MCP| S[textile_server.py]
    S --> D[(docs/ 7 files)]
    P -->|JSON stdout| L[monitoring/logs.py]
    P -->|pending_action| C{User Confirm?}
    C -->|Confirm| S
```

### Drift Report (Real Data: `feedback_log.csv` vs `evals/metrics_rows.csv`)

| Feature | PSI | KS Stat | KS p-value | Level |
| :--- | :---: | :---: | :---: | :---: |
| `question_length` | 1.898 | 0.457 | 0.4343 | `ALERT` |
| `latency_s` | 5.971 | 0.429 | 0.5455 | `ALERT` |

Both features show `ALERT` because the reference (`feedback_log.csv`, 7 manual queries including an 844.29s cold-start outlier) and the current batch (`evals/metrics_rows.csv`, 5 frozen eval queries) have small sample sizes and different query mixes/cold-start timings.

### Team LinkedIn Post

```text
Week 13: Textile Fabric Defect Inspector got serious about reliability.

- Every push runs our tests and evaluation
- A quality gate blocks changes that make answers worse
  (we broke it on purpose to prove it caught it)
- Runs anywhere in one container, with a health check
- Drift monitoring on real usage
#MLOps #Docker #GitHubActions #BuildInPublic
```

### Check Your Understanding

#### Hassan
1. **Why is `requirements.txt` copied before the rest of the code in the Dockerfile?**
   Docker caches each build layer. Copying `requirements.txt` and running `pip install` before `COPY . .` ensures dependencies are only reinstalled when `requirements.txt` changes, not on every code edit.
2. **An SLO of 99.9% over 30 days allows how many minutes of failure?**
   $30 \times 24 \times 60 = 43,200$ minutes; $0.1\% \times 43,200 = \mathbf{43.2\text{ minutes}}$.
3. **Three components in a chain have 99.9%, 99%, and 99.9% availability. What is the whole product's availability?**
   $0.999 \times 0.99 \times 0.999 = \mathbf{0.98802}$ (**98.80%**).
4. **Reference shares `[0.5, 0.5]`, current `[0.3, 0.7]`. Compute the PSI.**
   $(0.3 - 0.5)\ln(0.3/0.5) + (0.7 - 0.5)\ln(0.7/0.5) = -0.2(-0.5108) + 0.2(0.3365) \approx \mathbf{0.1695}$ (`watch`).
5. **A canary expects 16 errors and sees 20. Should you roll back?**
   With Poisson standard deviation $\sqrt{16} = 4$, 20 is only $1\sigma$ above 16 (within normal random noise), so do not roll back on that alone—keep watching.
6. **Why must the API key never be copied into the Docker image?**
   Anyone with the image or layer history can extract the secret, and rotating keys would require rebuilding and redeploying the image. Pass secrets at runtime via `--env-file` or environment variables.

#### Haider
1. **Why is `requirements.txt` copied before the rest of the code in the Dockerfile?**
   To preserve Docker's layer cache: code changes frequently, while dependencies change rarely, so keeping `pip install` above `COPY . .` avoids slow rebuilds.
2. **An SLO of 99.9% over 30 days allows how many minutes of failure?**
   $0.001 \times 30 \times 1440 = \mathbf{43.2\text{ minutes}}$.
3. **Three components in a chain have 99.9%, 99%, and 99.9% availability. What is the whole product's availability?**
   $0.999 \times 0.99 \times 0.999 \approx \mathbf{98.80\%}$.
4. **Reference shares `[0.5, 0.5]`, current `[0.3, 0.7]`. Compute the PSI.**
   $\sum (c_i - r_i)\ln(c_i / r_i) = (-0.2)\ln(0.6) + (0.2)\ln(1.4) \approx 0.1022 + 0.0673 = \mathbf{0.1695}$.
5. **A canary expects 16 errors and sees 20. Should you roll back?**
   No—$\sqrt{16} = 4$, so 20 errors is just $+1\sigma$ from the expected count and not statistically significant evidence of a regression.
6. **Why must the API key never be copied into the Docker image?**
   Baking secrets into image layers exposes them in registries and `docker history`, and prevents injecting separate keys per environment.

#### Huzaifa
1. **Why is `requirements.txt` copied before the rest of the code in the Dockerfile?**
   Because Docker invalidates all subsequent layers once a layer changes; copying `requirements.txt` first lets `pip install` stay cached across normal code edits.
2. **An SLO of 99.9% over 30 days allows how many minutes of failure?**
   $43,200 \times 0.001 = \mathbf{43.2\text{ minutes}}$.
3. **Three components in a chain have 99.9%, 99%, and 99.9% availability. What is the whole product's availability?**
   $0.999 \times 0.99 \times 0.999 = \mathbf{98.80\%}$.
4. **Reference shares `[0.5, 0.5]`, current `[0.3, 0.7]`. Compute the PSI.**
   $0.2 \times \ln(1.4 / 0.6) = 0.2 \times 0.8473 \approx \mathbf{0.1695}$.
5. **A canary expects 16 errors and sees 20. Should you roll back?**
   No, not yet: for a baseline of 16, $\sigma = \sqrt{16} = 4$, so 20 is only 1 standard deviation above expected.
6. **Why must the API key never be copied into the Docker image?**
   Image layers are readable by anyone who pulls the image; secrets belong in runtime environment variables or CI repository secrets, never in build artifacts.
