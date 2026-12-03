"""Measure warm CPU HTTP p50/p95 on synthetic input, never quality-test records."""
from _bootstrap import ROOT
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import platform
import time
from urllib.request import Request, urlopen
import numpy as np


def request(base, path, body=None):
    payload = None if body is None else json.dumps(body).encode()
    with urlopen(Request(base+'/api/v1/'+path, data=payload,
                         headers={'Content-Type': 'application/json'}), timeout=30) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8010')
    parser.add_argument('--samples', type=int, default=30)
    args = parser.parse_args()
    if args.samples < 20:
        raise ValueError('Use at least 20 samples for these descriptive percentiles.')
    health = request(args.base_url, 'health')
    assert health['ready']
    results = []
    sentence = 'Alice Smith contacted support about her order. Reply to alice@example.com or call +1 202-555-0147. The team will review the shipping information and send an update tomorrow. '
    for size in [1000, 3000]:
        text = (sentence*(size//len(sentence)+1))[:size]
        for _ in range(3):
            request(args.base_url, 'analyze', {'text': text})
        analyze_ms, render_ms = [], []
        for _ in range(args.samples):
            start = time.perf_counter()
            analyzed = request(args.base_url, 'analyze', {'text': text})
            analyze_ms.append((time.perf_counter()-start)*1000)
            refs = [{key: span[key] for key in ['id', 'start', 'end', 'label']} for span in analyzed['spans']]
            body = {'text': text, 'document_hash': analyzed['document_hash'], 'spans': refs,
                    'selected_ids': [span['id'] for span in refs]}
            start = time.perf_counter()
            request(args.base_url, 'render', body)
            render_ms.append((time.perf_counter()-start)*1000)
        row = {'characters': len(text), 'fixture_sha256': hashlib.sha256(text.encode()).hexdigest(),
               'samples_per_endpoint': args.samples, 'warmup_analyze_requests': 3}
        for name, timings in [('analyze', analyze_ms), ('render', render_ms)]:
            row[name] = {'p50_ms': float(np.percentile(timings, 50)), 'p95_ms': float(np.percentile(timings, 95)),
                         'min_ms': min(timings), 'max_ms': max(timings), 'observations_ms': timings}
        results.append(row)
        print(size, 'chars; analyze p50/p95 ms:', row['analyze']['p50_ms'], row['analyze']['p95_ms'], flush=True)
    report = {'checked_at_utc': datetime.now(timezone.utc).isoformat(), 'model_version': health['engine_version'],
              'device': 'CPU', 'rules_version': health.get('rules_version'), 'platform': platform.platform(), 'processor': platform.processor(),
              'spacy_version': importlib.metadata.version('spacy'), 'requests': 'serial loopback HTTP, hybrid mode, full JSON response read',
              'percentiles': 'numpy.percentile, linear interpolation', 'results': results,
              'target_p95_below_2000ms_met': all(row['analyze']['p95_ms'] < 2000 for row in results),
              'limitations': 'Two repeated synthetic fixtures; warm single-client measurements; not concurrent-load or real-world SLA.'}
    (ROOT/'reports/latency.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    lines = ['# Độ trễ HTTP trên CPU', '', f"Model `{health['engine_version']}`; {args.samples} request mỗi endpoint/kích thước, sau 3 request warm-up.", '',
             '| Ký tự | Analyze p50 | Analyze p95 | Render p50 | Render p95 |', '|---|---:|---:|---:|---:|']
    for row in results:
        lines.append(f"| {row['characters']} | {row['analyze']['p50_ms']:.2f} ms | {row['analyze']['p95_ms']:.2f} ms | {row['render']['p50_ms']:.2f} ms | {row['render']['p95_ms']:.2f} ms |")
    lines.extend(['', 'Đo một client nối tiếp qua loopback; gồm HTTP, JSON, inference và resolver. Máy/phiên bản và từng lần đo nằm trong `latency.json`. Đây là hai đoạn synthetic lặp, không phải phân phối văn bản thực tế hay cam kết SLA. Mục tiêu ban đầu p95 dưới 2 giây được đối chiếu bằng trường `target_p95_below_2000ms_met` trong JSON.'])
    (ROOT/'docs/reports/latency.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
