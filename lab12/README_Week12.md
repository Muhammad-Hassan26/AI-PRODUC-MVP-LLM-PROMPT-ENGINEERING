## Week 12: MVP and User Testing

**Textile Fabric Defect Inspector** — an assistant for fabric inspection questions and rework tickets.
Team: Haider Ali, M. Hassan, M. Huzaifa

### Features
- Chat interface (Streamlit) over our Week 11 agent and Week 10 retrieval
- Answers show their source document and page
- Rework tickets are created only after the user presses Confirm
- Friendly error message, thumbs up/down feedback, `feedback_log.csv`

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

### Riskiest assumption
[one sentence]

### User testing (SIMULATED)
**The 3 sessions below were generated with AI. No real users took part, so these are not user evidence.**

| Task | Simulated success | 95% interval |
|---|---|---|
| T1 | [x/3] | [ ] |
| T2 | [x/3] | [ ] |
| T3 | [x/3] | [ ] |

- Simulated mean SUS: [x]
- Issues raised in simulation: [list]
- Changes made: planted test note removed from the app

### Quality over Weeks 9 to 12
| Week | Measure | Result | Set size |
|---|---|---|---|
| 9 | Facts correct | 21/21 | 25 questions |
| 10 | Facts correct / retrieval recall@4 | 1.0 / 1.0 | 32 questions |
| 11 | Agent task runs passed | 23/24 | 8 tasks, 3 runs each |
| 12 | Not yet re-run | - | - |

Sets differ between weeks, so the numbers are not directly comparable.

### Next steps
Test with 5 real users from our target group.
