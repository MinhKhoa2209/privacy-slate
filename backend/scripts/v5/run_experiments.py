"""Unattended, resumable v5 training on the GPU: data -> vectors -> N1 -> N2 -> N3.

    .venv\\Scripts\\python.exe backend\\scripts\\v5\\run_experiments.py            # run / resume
    .venv\\Scripts\\python.exe backend\\scripts\\v5\\run_experiments.py --smoke    # tiny CPU check

Decisions follow configs/v5/selection_rule.json and use validation v5 only; holdout v5 is never read.
Finished seeds are skipped on restart; an interrupted seed starts again.
Progress: artifacts/v5/experiments/{runner.log,state.json}.
"""
from _bootstrap import ROOT
import argparse
from datetime import datetime
import hashlib
import importlib.util
import json
import os
import shutil
import statistics
import subprocess
import sys
import time

from backend.v5.data import LABELS, read_jsonl, write_shards

RULE = json.loads((ROOT / 'configs/v5/selection_rule.json').read_text(encoding='utf-8'))
DATA = ROOT / 'data/benchmark/v5'
BASE = ROOT / 'artifacts/v5'
STOP = ROOT / 'run_local/STOP_AFTER_CURRENT'
SMOKE = False
SPEC = {'arch': 'tok2vec', 'width': 96, 'depth': 4, 'rows': [5000, 1000, 2500, 2500], 'hidden': 64, 'vectors': True,
        'schedule': 'warmup_linear', 'factory': 'ner', 'dropout': 0.2, 'max_steps': 10000, 'eval_frequency': 1000,
        'patience': 3000, 'contrast': False}


def v3_config():
    """The v3 config builder: v5 keeps the winning v3 architecture and optimiser settings."""
    sys.path.insert(0, str(ROOT / 'backend/scripts/v3'))
    spec = importlib.util.spec_from_file_location('runner_v3', ROOT / 'backend/scripts/v3/run_experiments.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.to_cfg


def config(spec, seed, train, dev):
    text = v3_config()(spec, seed, train, dev)
    return (text.replace('privacy_slate.primary_ner_scorer.v1', 'privacy_slate.v5_ner_scorer.v1')
            .replace('artifacts/v3/vectors/spacy', 'artifacts/v5/vectors/spacy').replace('aux_ents_f = 0.0\n', ''))


def log(message):
    line = f'{datetime.now():%Y-%m-%d %H:%M:%S} {message}'
    print(line, flush=True)
    (BASE / 'experiments').mkdir(parents=True, exist_ok=True)
    with (BASE / 'experiments/runner.log').open('a', encoding='utf-8') as f:
        f.write(line + '\n')


def step(*command, out=None):
    env = {**os.environ, 'PYTHONPATH': str(ROOT), 'PYTHONIOENCODING': 'utf-8'}
    code = subprocess.run([sys.executable, *map(str, command)], cwd=ROOT, env=env, stdout=out,
                          stderr=subprocess.STDOUT if out else None).returncode
    if code:
        raise RuntimeError(f'failed ({code}): {" ".join(map(str, command))}')


def prepare():
    locked = json.loads((ROOT / 'artifacts/v5/split_manifest.json').read_text(encoding='utf-8'))['splits']
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
    if any(digest(DATA / f'{n}.jsonl') != locked[n]['sha256_jsonl'] for n in ('train', 'validation')):
        log('building train/validation from the pinned Parquet')
        step('backend/scripts/v5/prepare_data.py', 'splits')
    if not SMOKE:
        log('self-trained vectors (skipped when present)')
        step('backend/scripts/v5/train_vectors.py')


def shards(name, contrast):
    target = (BASE if SMOKE else DATA) / 'shards' / f'{name}{"_contrast" if contrast else ""}'
    if not (target / 'DONE').exists():
        import spacy
        records = read_jsonl(DATA / f'{name}.jsonl')
        if SMOKE:
            records = records[:300]
        log(f'building shards {target.name} ({len(records)} documents)')
        write_shards(spacy.blank('en'), records, target, contrast)
    return target


def train(exp, spec, seed):
    run = BASE / 'runs' / exp / f'seed{seed}'
    if (run / 'result.json').exists():
        return json.loads((run / 'result.json').read_text(encoding='utf-8'))
    if STOP.exists():
        STOP.unlink()
        log(f'stop requested; exiting before {exp}/seed{seed}')
        sys.exit(0)
    shutil.rmtree(run, ignore_errors=True)
    run.mkdir(parents=True)
    (run / 'spec.json').write_text(json.dumps(spec, indent=1), encoding='utf-8')
    paths = shards('train', spec['contrast']), shards('validation', spec['contrast'])
    (run / 'config.cfg').write_text(config(spec, seed, *paths), encoding='utf-8')
    log(f'train {exp}/seed{seed}')
    started = time.time()
    with (run / 'train.log').open('w', encoding='utf-8') as out:
        step('-m', 'spacy', 'train', run / 'config.cfg', '--output', run, '--code', ROOT / 'backend/v3/spacy_ext.py',
             *([] if SMOKE else ['--gpu-id', '0']), out=out)
    shutil.rmtree(run / 'model-last', ignore_errors=True)
    with (run / 'eval.log').open('w', encoding='utf-8') as out:
        step('backend/scripts/v5/eval_run.py', run, '--seconds', round(time.time() - started), out=out)
    result = json.loads((run / 'result.json').read_text(encoding='utf-8'))
    log(f'done {exp}/seed{seed}: F1={result["micro"]["f1"] or 0:.4f} ({result["train_seconds"]}s) '
        + ' '.join(f'{k}={(result.get(k) or {}).get("f1") or 0:.3f}' for k in LABELS))
    return result


def main():
    global SMOKE, BASE
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--smoke', action='store_true')
    if p.parse_args().smoke:
        SMOKE, BASE = True, ROOT / 'artifacts/v5/smoke'
        SPEC.update(max_steps=6, eval_frequency=3, patience=6, vectors=False)
    elif os.name == 'nt':
        import ctypes  # keep Windows awake while training
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    STOP.unlink(missing_ok=True)
    log('runner start' + (' (smoke)' if SMOKE else ''))
    prepare()
    state = {'experiments': {}, 'decisions': []}

    def run(exp, spec):
        results = [train(exp, spec, s) for s in RULE['seeds']]
        f1 = [r['micro']['f1'] or 0.0 for r in results]
        state['experiments'][exp] = {
            'spec': spec, 'seeds': RULE['seeds'], 'per_seed_f1': f1, 'f1_mean': statistics.mean(f1), 'f1_std': statistics.stdev(f1),
            'per_label_f1_mean': {k: statistics.mean((r.get(k) or {}).get('f1') or 0.0 for r in results) for k in LABELS}}
        return state['experiments'][exp]

    def decide(name, base, candidate):
        gain = state['experiments'][candidate]['f1_mean'] - state['experiments'][base]['f1_mean']
        kept = gain >= RULE['keep_change_if_mean_f1_gain_at_least']
        state['decisions'].append({'change': name, 'baseline': base, 'candidate': candidate, 'f1_gain': gain, 'kept': kept})
        log(f'decision {name}: {"KEEP" if kept else "drop"} (dF1={gain:+.4f})')
        return candidate if kept else base

    def save(best, finished=False):
        seeds = state['experiments'][best]
        seed = seeds['seeds'][seeds['per_seed_f1'].index(max(seeds['per_seed_f1']))]
        state.update(best=best, best_run=f'artifacts/v5/runs/{best}/seed{seed}', finished=finished)
        (BASE / 'experiments/state.json').write_text(json.dumps(state, indent=1) + '\n', encoding='utf-8')

    run('N1', SPEC)
    save('N1')
    run('N2', {**SPEC, 'contrast': True})
    best = decide('contrast_labels', 'N1', 'N2')
    save(best)
    run('N3', {**state['experiments'][best]['spec'], 'max_steps': SPEC['max_steps'] * 2})
    best = decide('longer_training', best, 'N3')
    save(best, True)
    log(f'runner finished; best = {best}, F1 = {state["experiments"][best]["f1_mean"]:.4f}, run = {state["best_run"]}')


if __name__ == '__main__':
    main()
