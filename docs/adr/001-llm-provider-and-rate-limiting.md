# ADR 001: LLM Provider, Model Selection, and Retry Policy
Status: accepted, 2026-12-24
Context: Textile Fabric Defect Inspector needs low-latency, low-cost tool-calling inference for mill QC inspectors under free-tier Gemini rate limits (15 requests/min) and occasional 429/500/503 responses.
Decision: Use Google Gemini (`gemini-3.5-flash-lite` via the OpenAI-compatible endpoint `https://generativelanguage.googleapis.com/v1beta/openai/`) with `temperature=0`, a 4.5s inter-call pacing delay, and up to 7 retries with exponential backoff + jitter on 429/500/503. Keep `MODEL` and `LLM_API_KEY` configurable via environment variables.
Consequences: Inference stays within free-tier quotas and recovers from transient 5xx/429 errors without exposing stack traces. Pacing adds ~4.5s per LLM step, so we must monitor `latency_p95_s` in CI and drift reports.
