"""Show v3 runner progress: current run, step, estimated time left, finished runs."""
from _bootstrap import ROOT
from datetime import datetime
import json
import re

PLANNED_RUNS = 37  # E0 3, E1 7, E2 6, E5 6 (+3 if a larger architecture wins), E3-E8 15


def main():
    log = ROOT / 'artifacts/v3/experiments/runner.log'
    if not log.exists():
        print('Runner has not started yet.')
        return
    lines = log.read_text(encoding='utf-8').splitlines()
    done = sum(' done ' in l for l in lines)
    print(f'Finished runs: {done} / ~{PLANNED_RUNS}')
    for line in lines[-4:]:
        print('  ' + line)
    if any('runner finished' in l for l in lines[-2:]):
        print('All experiments finished.')
        return
    current = next((l for l in reversed(lines) if ' train ' in l), None)
    if current and not any(' done ' + current.split(' train ')[1] in l for l in lines):
        name = current.split(' train ')[1].strip()
        started = datetime.strptime(current[:19], '%Y-%m-%d %H:%M:%S')
        run = ROOT / 'artifacts/v3/runs' / name
        spec = json.loads((run / 'spec.json').read_text(encoding='utf-8')) if (run / 'spec.json').exists() else {}
        steps = [int(m.group(1)) for m in re.finditer(r'^\s*\d+\s+(\d+)\s', (run / 'train.log').read_text(encoding='utf-8', errors='replace'), re.M)] if (run / 'train.log').exists() else []
        elapsed = (datetime.now() - started).total_seconds() / 60
        step = max(steps) if steps else 0
        total = spec.get('max_steps', 20000)
        print(f'Current run: {name} - step {step}/{total} after {elapsed:.0f} min '
              '(may stop earlier when validation stops improving)')
        if step:
            print(f'  At most ~{elapsed * (total - step) / step:.0f} min left for this run.')
    if (ROOT / 'run_local/STOP_AFTER_CURRENT').exists():
        print('Stop requested: the runner exits after the current run. It is safe to shut down once it exits.')


if __name__ == '__main__':
    main()
