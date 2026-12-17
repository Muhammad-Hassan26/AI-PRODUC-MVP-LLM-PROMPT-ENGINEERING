## Week 12: MVP and User Testing

# Textile Fabric Defect Inspector

**Course:** Introduction to Applied AI, BS 8th Semester, Department of Electronics
**Team:** Haider Ali, M. Hassan, M. Huzaifa

### Overview
Textile Fabric Defect Inspector is a chat-based assistant for fabric inspection work. It answers questions from our inspection documents, shows where each answer comes from, and can raise a rework ticket for a fabric roll after a person approves it. This MVP brings together our Week 10 retrieval system and our Week 11 AI agent in a single web interface.

### Key Features
- **Document-grounded answers:** the agent searches the inspection documents and shows the source file and page.
- **Refusal:** when the documents do not contain the information, the assistant says it does not have it.
- **Human confirmation:** a rework ticket is created only after the user presses **Confirm**. **Cancel** drops the action.
- **Friendly errors:** if answering fails, the user sees a short message instead of a stack trace.
- **Feedback and logging:** thumbs up/down ratings, answer times and actions are saved in `feedback_log.csv`. Phone numbers, emails and CNIC numbers in logged text are masked.

### Architecture
```mermaid
flowchart LR
    U[User] --> A[app.py: Streamlit UI]
    A --> P[product.py: agent loop]
    P --> M[Gemini model]
    P -->|MCP| S[textile_server.py: tools]
    S --> D[(docs folder)]
    P -->|side effect| C{Confirm?}
    C -->|Confirm| S
```

### Project Files
| File | Purpose |
|---|---|
| `app.py` | Web interface, confirmation step, feedback log |
| `product.py` | Agent loop and connection to the MCP server |
| `textile_server.py` | MCP server with the search and action tools |
| `requirements.txt` | Python dependencies |
| `Lab12_Analysis.ipynb` | Analysis notebook |
| `docs/` | Seven inspection documents |

### Run (Windows CMD)
```
python -m pip install -r requirements.txt
set LLM_API_KEY=your-key
set DOCS_DIR=docs
python -m streamlit run app.py
```

### Manual checks
| Scenario | Result |
|---|---|
| Penalty point limit question | 40 per 100 square yards, with source |
| Electricity bill question (not in documents) | Refused |
| Rework ticket for R-102 | Confirmation shown; ticket created |

### User Testing (Simulated)
We generated 3 user sessions with AI. **No real users took part**, so these sessions are simulations and are not evidence of real usability.

### Changes Made
- Removed the planted test note from the app.

### Quality over Weeks 9 to 12
| Week | Measure | Result | Set size |
|---|---|---|---|
| 9 | Facts correct | 21/21 | 25 questions |
| 10 | Facts correct / retrieval recall@4 | 1.0 / 1.0 | 32 questions |
| 11 | Agent task runs passed | 23/24 | 8 tasks, 3 runs each |
| 12 | Not yet re-run | - | - |

Sets differ between weeks, so the numbers are not directly comparable.

### Check Your Understanding (Haider Ali)

**1. With L = 0.31, what share of usability problems do 3 users find?**
1 - (1 - 0.31)^3 = 1 - 0.69^3 = **about 67%**.

**2. A tester answers 5, 1, 5, 1, 5, 1, 5, 1, 5, 1. What is the SUS score?**
Odd items give 5 x (5 - 1) = 20. Even items give 5 x (5 - 1) = 20. (20 + 20) x 2.5 = **100**.

**3. 3 of 5 users succeeded. Compute the adjusted Wald 95% interval.**
p = (3 + 1.96^2 / 2) / (5 + 1.96^2) = 0.557. Half-width = 1.96 x sqrt(p(1 - p) / 8.84) = 0.327. Interval: **about 23% to 88%**.

**4. Why is "Would you use this app?" a poor interview question?**
It asks people to predict the future, and they tend to say yes to be polite. Asking when they last had the problem and what they did gives evidence of real behaviour.

**5. A severity-4 issue hit one user; a severity-2 issue hit five. Which do you fix first?**
The severity-4 issue, although its score is lower (4 against 10). Severity 4 means a crash, data loss or a wrong action, so it is a blocker and is fixed first however rare.

**6. Why does the interface receive a pending_action instead of the agent calling input()?**
input() reads from the terminal, which a web user cannot see, so the app would hang. Returning pending_action lets the interface show Confirm and Cancel, and the action runs only on Confirm.
