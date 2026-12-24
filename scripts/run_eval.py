"""Run the frozen evaluation set through the product; log to MLflow.
Usage: python scripts/run_eval.py --out evals/metrics.json [--no-mlflow]"""
import argparse
import json
import os
import subprocess
import sys
import time

import pandas as pd

sys.path.insert(0, os.getcwd())
from product import answer                     # the same code users run


def git_commit():
    try:
        return subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'],
                                       text=True).strip()
    except Exception:
        return 'unknown'


def evaluate(path='evals/questions.csv'):
    qs = pd.read_csv(path, keep_default_na=False)
    rows = []
    for _, r in qs.iterrows():
        t0 = time.perf_counter()
        out = answer(r.question, [])
        secs = time.perf_counter() - t0
        text = out['answer'].lower()
        if r.answerable:
            ok = r.must_include.lower() in text
        else:                                   # must refuse, not invent
            ok = ('could not find' in text
                  or 'not in the documents' in text
                  or 'do not have that information' in text
                  or 'not have that information' in text)
        rows.append({'question': r.question, 'ok': ok, 'seconds': secs,
                     'answerable': bool(r.answerable)})
    df = pd.DataFrame(rows)
    return df, {
        'n': len(df),
        'accuracy': round(float(df.ok.mean()), 4),
        'answerable_accuracy': round(float(df[df.answerable].ok.mean()), 4),
        'refusal_accuracy': round(float(df[~df.answerable].ok.mean()), 4),
        'latency_p95_s': round(float(df.seconds.quantile(0.95)), 3),
    }


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='evals/metrics.json')
    ap.add_argument('--no-mlflow', action='store_true')
    a = ap.parse_args()
    df, metrics = evaluate()
    metrics['commit'] = git_commit()
    with open(a.out, 'w') as f:
        json.dump(metrics, f, indent=2)
    df.to_csv(a.out.replace('.json', '_rows.csv'), index=False)
    print(json.dumps(metrics, indent=2))
    if not a.no_mlflow:
        import mlflow
        mlflow.set_tracking_uri('sqlite:///mlflow.db')   # not ./mlruns
        mlflow.set_experiment('product-evals')
        with mlflow.start_run(run_name=metrics['commit']):
            mlflow.log_params({'model': os.getenv('MODEL', 'unset'),
                               'n_questions': metrics['n']})
            mlflow.log_metrics({k: v for k, v in metrics.items()
                                if isinstance(v, (int, float))})
            mlflow.log_artifact(a.out.replace('.json', '_rows.csv'))
