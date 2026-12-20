"""Promote the validation-selected v3 run into the app (before holdout scoring).

  python backend/scripts/v3/promote_model.py <run_dir> reports/v3/policy_selection.json

* archives the shipped v2 checkpoint to artifacts/history/v2/ (once);
* copies <run_dir>/model-best to artifacts/ner/model-best and writes a registry-compatible
  training_manifest.json (self-trained only; external_weights = false);
* writes configs/rules.json for pipeline v3 with the selected post-processing steps.
"""
from _bootstrap import ROOT
from datetime import datetime, timezone
import hashlib
import json
import shutil
import sys
from pathlib import Path

from backend.artifacts import checkpoint_hash


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(run_dir, policy_path):
    run, policy = Path(run_dir).resolve(), json.loads(Path(policy_path).read_text(encoding='utf-8'))
    spec = json.loads((run / 'spec.json').read_text(encoding='utf-8'))
    result = json.loads((run / 'result.json').read_text(encoding='utf-8'))
    target = ROOT / 'artifacts/ner'
    history = ROOT / 'artifacts/history/v2'
    if not (history / 'model-best').exists():
        history.mkdir(parents=True, exist_ok=True)
        shutil.copytree(target / 'model-best', history / 'model-best')
        for name in ['training_manifest.json', 'training_history.json', 'training_environment.json']:
            if (target / name).exists():
                shutil.copy2(target / name, history / name)
    shutil.rmtree(target / 'model-best')
    shutil.copytree(run / 'model-best', target / 'model-best')
    checksum = checkpoint_hash(target / 'model-best')
    pretrained = bool(spec.get('pretrain'))
    manifest = {'initialization': 'self_pretrained' if pretrained else 'from_scratch', 'external_weights': False,
                'purpose': 'project_training', 'model_version': 'ner-' + checksum[:12], 'checkpoint_sha256': checksum,
                'source_run': run.relative_to(ROOT).as_posix(), 'spec': spec, 'device': 'gpu', 'backend': 'cupy',
                'seed': int(run.name.replace('seed', '')),
                'validation': {k: result['micro'][k] for k in ['precision', 'recall', 'f1', 'f2']},
                'split_manifest_path': 'artifacts/v3/split_manifest.json',
                'split_manifest_sha256': sha(ROOT / 'artifacts/v3/split_manifest.json'),
                'promoted_at_utc': datetime.now(timezone.utc).isoformat()}
    if pretrained:
        manifest['pretrain_corpus_manifest_sha256'] = sha(ROOT / 'artifacts/v3/pretrain_corpus_manifest.json')
    if spec.get('vectors'):
        manifest['vectors_manifest_sha256'] = sha(ROOT / 'artifacts/v3/vectors/vectors_manifest.json')
    (target / 'training_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    for name in ['training_history.json', 'training_environment.json']:
        (target / name).unlink(missing_ok=True)
    rules = {'version': 'privacy-slate-rules-v3', 'implementation': 'backend/app/nlp/engine.py', 'pipeline': 'v3',
             'selected_policy': 'v3', 'base': policy.get('base', 'email_guard'), 'postprocess': policy['selected_steps'],
             'selection_source': 'reports/v3/policy_selection.json; validation v3 only',
             'policy_selection_sha256': sha(policy_path), 'supported_types': ['EMAIL', 'PHONE'],
             'sensitivity': {'balanced': 'selected steps', 'recall': 'selected + phone_rules_v3 + field_cues + propagate_names',
                             'precision': 'selected base + denylist'},
             'confidence': None,
             'limitations': ['Not full RFC email validation', 'Phone-like IDs may be false positives',
                             'PERSON requires trained NER', 'English only']}
    (ROOT / 'configs/rules.json').write_text(json.dumps(rules, indent=2) + '\n', encoding='utf-8')
    print('promoted', manifest['model_version'], 'steps', policy['selected_steps'])


if __name__ == '__main__':
    main(*sys.argv[1:3])
