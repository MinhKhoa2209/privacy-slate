"""v3 CPU latency against the P5.4 budget (p95: 1k chars <= 150 ms, 3k chars <= 300 ms).

Run against a CPU-only worker, e.g.
  python backend/scripts/serve_offline_check.py --port 8010   (separate terminal)
  python backend/scripts/v3/latency_v3.py --base-url http://127.0.0.1:8010
Synthetic text only; every sensitivity mode is measured. Writes reports/v3/latency.json.
"""
from _bootstrap import ROOT
import argparse
from datetime import datetime, timezone
import json
import platform
import time
from urllib.request import Request, urlopen

import numpy as np

BUDGET_P95_MS = {1000: 150.0, 3000: 300.0}
SENTENCE = ('Alice Smith contacted support about her order. Reply to alice@example.com or call +1 202-555-0147. '
            'Fax: +33 2 41 35 82 24. Member Name: Tumur Tumen. The team will send an update tomorrow. ')


def post(base, path, body):
    request = Request(base + '/api/v1/' + path, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--base-url', default='http://127.0.0.1:8010')
    p.add_argument('--samples', type=int, default=30)
    args = p.parse_args()
    with urlopen(args.base_url + '/api/v1/health', timeout=30) as response:
        health = json.load(response)
    rows = []
    for size, budget in BUDGET_P95_MS.items():
        text = (SENTENCE * (size // len(SENTENCE) + 1))[:size]
        for mode in ['balanced', 'recall', 'precision']:
            for _ in range(3):
                post(args.base_url, 'analyze', {'text': text, 'sensitivity': mode})
            ms = []
            for _ in range(args.samples):
                start = time.perf_counter()
                post(args.base_url, 'analyze', {'text': text, 'sensitivity': mode})
                ms.append((time.perf_counter() - start) * 1000)
            row = {'characters': size, 'sensitivity': mode, 'p50_ms': float(np.percentile(ms, 50)),
                   'p95_ms': float(np.percentile(ms, 95)), 'budget_p95_ms': budget, 'samples_ms': ms}
            row['within_budget'] = row['p95_ms'] <= budget
            rows.append(row)
            print(f"{size} chars {mode}: p50={row['p50_ms']:.1f} ms p95={row['p95_ms']:.1f} ms (budget {budget})")
    out = {'measured_at_utc': datetime.now(timezone.utc).isoformat(), 'model_version': health.get('model_version'),
           'pipeline': health.get('pipeline'), 'postprocess': health.get('postprocess'),
           'machine': {'processor': platform.processor(), 'platform': platform.platform(), 'python': platform.python_version()},
           'samples_per_cell': args.samples, 'warmup_per_cell': 3, 'client': 'single sequential client over loopback HTTP',
           'within_budget': all(r['within_budget'] for r in rows), 'rows': rows}
    (ROOT / 'reports/v3').mkdir(parents=True, exist_ok=True)
    (ROOT / 'reports/v3/latency.json').write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
