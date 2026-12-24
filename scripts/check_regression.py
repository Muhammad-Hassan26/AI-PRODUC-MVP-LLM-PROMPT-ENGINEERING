"""Fail CI if quality dropped. Usage:
python scripts/check_regression.py evals/metrics.json evals/baseline.json"""
import json
import sys

TOLERANCE = {'accuracy': 0.05, 'refusal_accuracy': 0.0}   # allowed drop
MAX_LATENCY_GROWTH = 1.5                                  # 50% slower max

new, base = (json.load(open(p)) for p in sys.argv[1:3])
failures = []
for metric, tol in TOLERANCE.items():
    if new[metric] < base[metric] - tol:
        failures.append(f'{metric}: {base[metric]:.3f} -> {new[metric]:.3f}')
if new['latency_p95_s'] > base['latency_p95_s'] * MAX_LATENCY_GROWTH + 0.5:
    failures.append(f"latency p95: {base['latency_p95_s']}s -> "
                    f"{new['latency_p95_s']}s")
if failures:
    print('QUALITY GATE FAILED:\n  ' + '\n  '.join(failures))
    sys.exit(1)
print('Quality gate passed:', {k: new[k] for k in TOLERANCE})
