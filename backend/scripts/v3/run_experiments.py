"""Unattended, resumable runner for the v3 experiment plan (E0-E8) on the training GPU.

    .venv\\Scripts\\python.exe backend\\scripts\\v3\\run_experiments.py            # run / resume
    .venv\\Scripts\\python.exe backend\\scripts\\v3\\run_experiments.py --smoke    # tiny CPU check

Every run trains with `spacy train`, then backend/scripts/v3/eval_run.py scores model-best on
validation v3. Components are added cumulatively and kept only if configs/v3/selection_rule.json
says so (mean over seeds, validation only). Holdout v3 is never read here.
Progress: artifacts/v3/experiments/{runner.log,state.json,summary.json}.
"""
from _bootstrap import ROOT
import argparse
from datetime import datetime, timezone
import json
import os
import shutil
import statistics
import subprocess
import sys
import time

EXP = ROOT / 'artifacts/v3/experiments'
RUNS = ROOT / 'artifacts/v3/runs'
SHARDS = ROOT / 'data/benchmark/v3/shards'
RULE = json.loads((ROOT / 'configs/v3/selection_rule.json').read_text(encoding='utf-8'))
SEEDS = RULE['seeds']
SMOKE = False
STOP = ROOT / 'run_local/STOP_AFTER_CURRENT'


def log(message):
    line = f'{datetime.now().strftime("%Y-%m-%d %H:%M:%S")} {message}'
    print(line, flush=True)
    with (EXP / 'runner.log').open('a', encoding='utf-8') as f:
        f.write(line + '\n')


def load_state():
    path = EXP / 'state.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'decisions': [], 'best': None}


def save_state(state):
    tmp = EXP / 'state.json.tmp'
    tmp.write_text(json.dumps(state, indent=2), encoding='utf-8')
    tmp.replace(EXP / 'state.json')


# ----------------------------------------------------------------------------- data
def ensure_shards(subset, mode):
    """subset: int document prefix or 'full' / 'full_aug'; mode: primary | aux_min | aux."""
    name = f'train_{subset}_{mode}'
    target = SHARDS / name
    if (target / 'DONE').exists():
        return target
    import spacy
    from backend.v3.prepare import read_jsonl, write_shards
    if str(subset).startswith('full_aug'):
        from backend.v3.augment import augment_records
        records = augment_records(read_jsonl(ROOT / 'data/benchmark/v3/train.jsonl'))
    else:
        limit = None if subset == 'full' else int(subset)
        records = read_jsonl(ROOT / 'data/benchmark/v3/train.jsonl', limit=limit)
    if SMOKE:
        records = records[:300]
    log(f'building shards {name} ({len(records)} docs)')
    write_shards(spacy.blank('en'), records, mode, target)
    return target


def ensure_dev(mode):
    target = SHARDS / f'validation_{mode}'
    if (target / 'DONE').exists():
        return target
    import spacy
    from backend.v3.prepare import read_jsonl, write_shards
    records = read_jsonl(ROOT / 'data/benchmark/v3/validation.jsonl')
    write_shards(spacy.blank('en'), records[:200] if SMOKE else records, mode, target)
    return target


# ----------------------------------------------------------------------------- config
BASE = {'arch': 'tok2vec', 'width': 96, 'depth': 4, 'rows': [5000, 1000, 2500, 2500], 'hidden': 64,
        'vectors': False, 'pretrain': False, 'schedule': 'constant', 'factory': 'ner', 'mode': 'primary',
        'subset': 'full', 'augment': False, 'dropout': 0.2, 'max_steps': 20000, 'eval_frequency': 1000,
        'patience': 5000}
if RULE.get('plan') == 'minimal':  # amendment 2026-12-19 (configs/v3/selection_rule.json)
    BASE = {**BASE, 'max_steps': 10000, 'patience': 3000}


def to_cfg(spec, seed, train_path, dev_path, init_tok2vec=None):
    q = lambda p: json.dumps(str(p).replace('\\', '/'))
    vectors = q(ROOT / 'artifacts/v3/vectors/spacy') if spec['vectors'] else 'null'
    init = q(init_tok2vec) if init_tok2vec else 'null'
    if spec['arch'] == 'v2_internal':
        components = f"""
[nlp]
lang = "en"
pipeline = ["ner"]
batch_size = 256
disabled = []
before_creation = null
after_creation = null
after_pipeline_creation = null
tokenizer = {{"@tokenizers":"spacy.Tokenizer.v1"}}
vectors = {{"@vectors":"spacy.Vectors.v1"}}

[components]

[components.ner]
factory = "{spec['factory']}"

[components.ner.scorer]
@scorers = "privacy_slate.primary_ner_scorer.v1"

[components.ner.model]
@architectures = "spacy.TransitionBasedParser.v2"
state_type = "ner"
extra_state_tokens = false
hidden_width = 64
maxout_pieces = 2
use_upper = true
nO = null

[components.ner.model.tok2vec]
@architectures = "spacy.HashEmbedCNN.v2"
pretrained_vectors = null
width = 96
depth = 4
embed_size = 2000
window_size = 1
maxout_pieces = 3
subword_features = true
"""
    else:
        components = f"""
[nlp]
lang = "en"
pipeline = ["tok2vec", "ner"]
batch_size = 256
disabled = []
before_creation = null
after_creation = null
after_pipeline_creation = null
tokenizer = {{"@tokenizers":"spacy.Tokenizer.v1"}}
vectors = {{"@vectors":"spacy.Vectors.v1"}}

[components]

[components.tok2vec]
factory = "tok2vec"

[components.tok2vec.model]
@architectures = "spacy.Tok2Vec.v2"

[components.tok2vec.model.embed]
@architectures = "spacy.MultiHashEmbed.v2"
width = {spec['width']}
attrs = ["NORM", "PREFIX", "SUFFIX", "SHAPE"]
rows = {json.dumps(spec['rows'])}
include_static_vectors = {str(spec['vectors']).lower()}

[components.tok2vec.model.encode]
@architectures = "spacy.MaxoutWindowEncoder.v2"
width = {spec['width']}
depth = {spec['depth']}
window_size = 1
maxout_pieces = 3

[components.ner]
factory = "{spec['factory']}"

[components.ner.scorer]
@scorers = "privacy_slate.primary_ner_scorer.v1"

[components.ner.model]
@architectures = "spacy.TransitionBasedParser.v2"
state_type = "ner"
extra_state_tokens = false
hidden_width = {spec['hidden']}
maxout_pieces = 2
use_upper = true
nO = null

[components.ner.model.tok2vec]
@architectures = "spacy.Tok2VecListener.v1"
width = {spec['width']}
upstream = "tok2vec"
"""
    if spec['schedule'] == 'warmup_linear':
        schedule = f"""
[training.optimizer.learn_rate]
@schedules = "warmup_linear.v1"
warmup_steps = 500
total_steps = {spec['max_steps']}
initial_rate = 0.001

[training.batcher.size]
@schedules = "compounding.v1"
start = 1000
stop = 4000
compound = 1.001
t = 0.0
"""
        averages, lr_line, size_line = 'true', '', ''
    else:
        schedule, averages, lr_line, size_line = '', 'false', 'learn_rate = 0.001', 'size = 4000'
    return f"""[paths]
train = {q(train_path)}
dev = {q(dev_path)}
vectors = {vectors}
init_tok2vec = {init}

[system]
gpu_allocator = null
seed = {seed}
{components}
[corpora]

[corpora.train]
@readers = "privacy_slate.ShuffledShards.v1"
path = ${{paths.train}}
seed = {seed}

[corpora.dev]
@readers = "privacy_slate.Shards.v1"
path = ${{paths.dev}}

[training]
dev_corpus = "corpora.dev"
train_corpus = "corpora.train"
seed = ${{system.seed}}
gpu_allocator = ${{system.gpu_allocator}}
dropout = {spec['dropout']}
accumulate_gradient = 1
patience = {spec['patience']}
max_epochs = -1
max_steps = {spec['max_steps']}
eval_frequency = {spec['eval_frequency']}
frozen_components = []
annotating_components = []
before_to_disk = null
before_update = null

[training.batcher]
@batchers = "spacy.batch_by_words.v1"
discard_oversize = false
tolerance = 0.2
get_length = null
{size_line}

[training.logger]
@loggers = "spacy.ConsoleLogger.v1"
progress_bar = false

[training.optimizer]
@optimizers = "Adam.v1"
beta1 = 0.9
beta2 = 0.999
L2_is_weight_decay = true
L2 = 0.01
grad_clip = 1.0
use_averages = {averages}
eps = 0.00000001
{lr_line}
{schedule}
[training.score_weights]
ents_f = 1.0
ents_p = 0.0
ents_r = 0.0
ents_per_type = null
aux_ents_f = 0.0

[pretraining]

[initialize]
vectors = ${{paths.vectors}}
init_tok2vec = ${{paths.init_tok2vec}}
vocab_data = null
lookups = null
before_init = null
after_init = null

[initialize.components]

[initialize.tokenizer]
"""


# ----------------------------------------------------------------------------- running
def run_one(exp, variant, spec, seed, init_tok2vec=None):
    run = RUNS / exp / variant / f'seed{seed}'
    if (run / 'result.json').exists():
        return json.loads((run / 'result.json').read_text(encoding='utf-8'))
    if STOP.exists():
        log('stop requested (run_local/STOP_AFTER_CURRENT); exiting cleanly before ' + f'{exp}/{variant}/seed{seed}')
        STOP.unlink()
        sys.exit(0)
    if run.exists():
        shutil.rmtree(run)  # partial run from an interruption
    run.mkdir(parents=True)
    subset = spec['subset'] if not spec['augment'] else 'full_aug'
    train = ensure_shards(subset, spec['mode'])
    dev = ensure_dev(spec['mode'])
    if SMOKE:
        spec = {**spec, 'max_steps': 6, 'eval_frequency': 3, 'patience': 6}
    (run / 'spec.json').write_text(json.dumps(spec, indent=1), encoding='utf-8')
    cfg = run / 'config.cfg'
    cfg.write_text(to_cfg(spec, seed, train, dev, init_tok2vec), encoding='utf-8')
    env = {**os.environ, 'PYTHONPATH': str(ROOT), 'PYTHONIOENCODING': 'utf-8'}
    command = [sys.executable, '-m', 'spacy', 'train', str(cfg), '--output', str(run),
               '--code', str(ROOT / 'backend/v3/spacy_ext.py')]
    if not SMOKE:
        command += ['--gpu-id', '0']
    log(f'train {exp}/{variant}/seed{seed}')
    started = time.time()
    with (run / 'train.log').open('w', encoding='utf-8') as out:
        code = subprocess.run(command, stdout=out, stderr=subprocess.STDOUT, env=env, cwd=ROOT).returncode
    if code != 0:
        raise RuntimeError(f'spacy train failed for {run}; see {run / "train.log"}')
    shutil.rmtree(run / 'model-last', ignore_errors=True)
    with (run / 'eval.log').open('w', encoding='utf-8') as out:
        code = subprocess.run([sys.executable, str(ROOT / 'backend/scripts/v3/eval_run.py'), str(run)],
                              stdout=out, stderr=subprocess.STDOUT, env=env, cwd=ROOT).returncode
    if code != 0:
        raise RuntimeError(f'evaluation failed for {run}; see {run / "eval.log"}')
    result = json.loads((run / 'result.json').read_text(encoding='utf-8'))
    result['train_seconds'] = round(time.time() - started)
    (run / 'result.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    m = result['micro']
    f = lambda x: 'n/a' if x is None else f'{x:.4f}'
    log(f'done {exp}/{variant}/seed{seed}: P={f(m["precision"])} R={f(m["recall"])} F1={f(m["f1"])} '
        f'({result["train_seconds"]}s)')
    return result


def run_seeds(exp, variant, spec, seeds=None, init_tok2vec=None):
    results = [run_one(exp, variant, spec, s, init_tok2vec) for s in (seeds or SEEDS)]
    agg = {k: [r['micro'][k] or 0.0 for r in results] for k in ['precision', 'recall', 'f1', 'f2']}
    summary = {'exp': exp, 'variant': variant, 'spec': spec, 'seeds': seeds or SEEDS,
               **{f'{k}_mean': statistics.mean(v) for k, v in agg.items()},
               **{f'{k}_std': (statistics.stdev(v) if len(v) > 1 else 0.0) for k, v in agg.items()},
               'per_seed_f1': agg['f1']}
    path = EXP / 'summary.json'
    data = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    data[f'{exp}/{variant}'] = summary
    path.write_text(json.dumps(data, indent=1), encoding='utf-8')
    return summary


def decide(state, name, baseline, candidate, spec_if_kept):
    gain = candidate['f1_mean'] - baseline['f1_mean']
    recall_drop = baseline['recall_mean'] - candidate['recall_mean']
    keep = (gain >= RULE['keep_component_if']['mean_f1_gain_at_least']
            and recall_drop <= RULE['keep_component_if']['mean_recall_drop_at_most'])
    entry = {'component': name, 'kept': keep, 'f1_gain': gain, 'recall_change': -recall_drop,
             'baseline': f"{baseline['exp']}/{baseline['variant']}", 'candidate': f"{candidate['exp']}/{candidate['variant']}",
             'decided_at_utc': datetime.now(timezone.utc).isoformat()}
    if not any(d['component'] == name for d in state['decisions']):
        state['decisions'].append(entry)
    if keep:
        state['best'] = {'spec': spec_if_kept, 'summary': candidate}
    save_state(state)
    log(f'decision {name}: {"KEEP" if keep else "drop"} (dF1={gain:+.4f}, dR={-recall_drop:+.4f})')
    return keep


def pretrain(spec):
    """spacy pretrain (characters objective) for the current tok2vec architecture."""
    out = (EXP.parent if SMOKE else ROOT / 'artifacts/v3') / 'pretrain' / f"w{spec['width']}d{spec['depth']}{'v' if spec['vectors'] else ''}"
    epochs = 2 if SMOKE else (3 if RULE.get('plan') == 'minimal' else 8)
    if (out / 'DONE').exists():
        return out / (out / 'DONE').read_text(encoding='utf-8').strip()
    corpus = ROOT / 'data/pretrain/corpus.jsonl'
    env = {**os.environ, 'PYTHONPATH': str(ROOT), 'PYTHONIOENCODING': 'utf-8'}
    if not corpus.exists():
        log('building pretraining corpus')
        subprocess.run([sys.executable, str(ROOT / 'backend/scripts/v3/build_pretrain_corpus.py'), '--format', 'jsonl'],
                       check=True, env=env, cwd=ROOT)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    if SMOKE:  # spacy pretrain ignores the reader limit; give it a tiny corpus instead
        small = out / 'corpus_smoke.jsonl'
        with corpus.open(encoding='utf-8') as src:
            small.write_text(''.join(next(src) for _ in range(300)), encoding='utf-8')
        corpus = small
    base = to_cfg({**spec, 'pretrain': False}, 42, ensure_shards(6000, 'primary'), ensure_dev('primary'))
    cfg = base.replace('[pretraining]\n', f"""[pretraining]
max_epochs = {epochs}
dropout = 0.2
n_save_every = null
n_save_epoch = null
component = "tok2vec"
layer = ""
corpus = "corpora.pretrain"

[pretraining.batcher]
@batchers = "spacy.batch_by_words.v1"
size = 3000
discard_oversize = false
tolerance = 0.2
get_length = null

[pretraining.objective]
@architectures = "spacy.PretrainCharacters.v1"
maxout_pieces = 3
hidden_size = 300
n_characters = 4

[pretraining.optimizer]
@optimizers = "Adam.v1"
beta1 = 0.9
beta2 = 0.999
L2_is_weight_decay = true
L2 = 0.01
grad_clip = 1.0
use_averages = true
eps = 0.00000001
learn_rate = 0.001

[corpora.pretrain]
@readers = "spacy.JsonlCorpus.v1"
path = {json.dumps(str(corpus).replace(chr(92), '/'))}
min_length = 5
max_length = 0
limit = 0
""")
    (out / 'pretrain.cfg').write_text(cfg, encoding='utf-8')
    command = [sys.executable, '-m', 'spacy', 'pretrain', str(out / 'pretrain.cfg'), str(out),
               '--code', str(ROOT / 'backend/v3/spacy_ext.py')]
    if not SMOKE:
        command += ['--gpu-id', '0']
    log(f'pretrain {out.name} ({epochs} epochs)')
    with (out / 'pretrain.log').open('w', encoding='utf-8') as f:
        if subprocess.run(command, stdout=f, stderr=subprocess.STDOUT, env=env, cwd=ROOT).returncode:
            raise RuntimeError(f'spacy pretrain failed; see {out / "pretrain.log"}')
    final = out / 'model-last.bin'
    if not final.exists():
        numbered = sorted(out.glob('model[0-9]*.bin'), key=lambda p: int(p.stem[5:]))
        final = numbered[-1]
    (out / 'DONE').write_text(final.name, encoding='utf-8')
    return final


# ----------------------------------------------------------------------------- plan
def main():
    global SMOKE, RUNS, EXP, SHARDS
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--smoke', action='store_true', help='tiny CPU run of every stage into artifacts/v3/smoke')
    args = p.parse_args()
    if args.smoke:
        SMOKE = True
        base = ROOT / 'artifacts/v3/smoke'
        RUNS, EXP, SHARDS = base / 'runs', base / 'experiments', base / 'shards'
        globals()['SEEDS'] = [42, 43]
    EXP.mkdir(parents=True, exist_ok=True)
    if os.name == 'nt' and not SMOKE:
        import ctypes  # keep Windows awake while experiments run (ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    STOP.unlink(missing_ok=True)  # a fresh start clears an old stop request
    state = load_state()
    log('runner start' + (' (smoke)' if SMOKE else ''))

    # E0: v2 recipe on 6k v3 documents (same architecture and schedule as the shipped model).
    e0 = run_seeds('E0', 'v2_recipe_6k', {**BASE, 'arch': 'v2_internal', 'subset': 6000, 'max_steps': 15000,
                                          'eval_frequency': 500, 'patience': 2500})
    minimal = RULE.get('plan') == 'minimal'
    # E1: learning curve with the v3 base config; full data with all seeds.
    for n in ([6000] if SMOKE or minimal else [6000, 12000, 25000, 50000]):
        run_seeds('E1', f'base_{n}', {**BASE, 'subset': n}, seeds=[42])
    e1 = run_seeds('E1', 'base_full', BASE)
    if state['best'] is None:
        state['best'] = {'spec': BASE, 'summary': e1}
        save_state(state)
    best = state['best']

    # E2: auxiliary labels (minimal, then all).
    a = run_seeds('E2', 'aux_min', {**best['spec'], 'mode': 'aux_min'})
    pick, pick_spec = a, {**best['spec'], 'mode': 'aux_min'}
    if not minimal:
        b = run_seeds('E2', 'aux_all', {**best['spec'], 'mode': 'aux'})
        if b['f1_mean'] > a['f1_mean']:
            pick, pick_spec = b, {**best['spec'], 'mode': 'aux'}
    decide(state, 'aux_labels', best['summary'], pick, pick_spec)
    best = state['best']

    # E5: architecture screen on 25k (1 seed), finalist on full data (skipped in the minimal plan).
    grid = [] if minimal else [(96, 4, 64), (192, 4, 64), (256, 4, 64), (192, 6, 64), (256, 6, 128), (256, 8, 128)]
    screen = [(run_seeds('E5', f'screen_w{w}d{d}h{h}', {**best['spec'], 'subset': 25000, 'width': w, 'depth': d,
                                                          'hidden': h, 'max_steps': 12000}, seeds=[42]), (w, d, h))
              for w, d, h in (grid[:2] if SMOKE else grid)]
    top, (w, d, h) = max(screen, key=lambda item: item[0]['f1_mean']) if screen else (None, (best['spec']['width'], best['spec']['depth'], best['spec']['hidden']))
    if (w, d, h) != (best['spec']['width'], best['spec']['depth'], best['spec']['hidden']):
        spec = {**best['spec'], 'width': w, 'depth': d, 'hidden': h}
        decide(state, 'architecture', best['summary'], run_seeds('E5', f'full_w{w}d{d}h{h}', spec), spec)
    best = state['best']

    # E3: self-trained static vectors.
    if (ROOT / 'artifacts/v3/vectors/spacy').exists():
        spec = {**best['spec'], 'vectors': True}
        decide(state, 'static_vectors', best['summary'], run_seeds('E3', 'vectors', spec), spec)
        best = state['best']
    else:
        log('E3 skipped: artifacts/v3/vectors/spacy missing')

    # E4: self-supervised tok2vec pretraining on the unlabelled corpus.
    weights = pretrain(best['spec'])
    spec = {**best['spec'], 'pretrain': True}
    decide(state, 'pretrain', best['summary'], run_seeds('E4', 'pretrain', spec, init_tok2vec=weights), spec)
    best = state['best']
    init = pretrain(best['spec']) if best['spec']['pretrain'] else None

    # E6: warmup + linear decay, compounding batch, parameter averaging.
    spec = {**best['spec'], 'schedule': 'warmup_linear'}
    decide(state, 'schedule', best['summary'], run_seeds('E6', 'warmup_linear', spec, init_tok2vec=init), spec)
    best = state['best']

    # E7: augmentation and hard negatives (train side only).
    spec = {**best['spec'], 'augment': True}
    decide(state, 'augmentation', best['summary'], run_seeds('E7', 'augment', spec, init_tok2vec=init), spec)
    best = state['best']

    # E8: beam-trained NER (skipped in the minimal plan).
    if not minimal:
        spec = {**best['spec'], 'factory': 'beam_ner'}
        decide(state, 'beam_training', best['summary'], run_seeds('E8', 'beam_ner', spec, init_tok2vec=init), spec)
    state['finished_at_utc'] = datetime.now(timezone.utc).isoformat()
    save_state(state)
    log(f"runner finished; best = {state['best']['summary']['exp']}/{state['best']['summary']['variant']} "
        f"F1={state['best']['summary']['f1_mean']:.4f}")


if __name__ == '__main__':
    main()
