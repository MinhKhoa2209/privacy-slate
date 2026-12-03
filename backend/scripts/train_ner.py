"""Train a three-label spaCy NER from scratch; never tune on test."""
from _bootstrap import ROOT
import argparse
import hashlib
import importlib.metadata
import json
import math
import random
import time
import spacy
from spacy.tokens import DocBin
from spacy.training import Example
from spacy.util import fix_random_seed
from backend.artifacts import checkpoint_hash
from backend.evaluation import score_records


def main():
    config = json.loads((ROOT/'configs/ner_training.json').read_text(encoding='utf-8'))
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--device', choices=['gpu', 'cpu'], default=config['device'])
    p.add_argument('--max-epochs', type=int, default=config['max_epochs'])
    p.add_argument('--patience', type=int, default=config['patience'])
    p.add_argument('--batch-tokens', type=int, default=config['batch_tokens'])
    p.add_argument('--seed', type=int, default=config['seed'])
    p.add_argument('--train-limit', type=int)
    p.add_argument('--validation-limit', type=int)
    p.add_argument('--smoke', action='store_true', help='Mark output as non-production; API refuses this checkpoint.')
    p.add_argument('--output', type=str)
    args = p.parse_args()
    if min(args.max_epochs, args.patience, args.batch_tokens) < 1:
        raise ValueError('Training limits must be positive.')
    if any(limit is not None and limit < 1 for limit in [args.train_limit, args.validation_limit]):
        raise ValueError('Sample limits must be positive.')
    if not args.smoke and (args.train_limit is not None or args.validation_limit is not None):
        raise ValueError('Use --smoke for limited-data runs; prepare a versioned split for a project run.')
    if args.device == 'gpu':
        spacy.require_gpu(0)
    else:
        spacy.require_cpu()
    fix_random_seed(args.seed)
    nlp = spacy.blank('en')
    ner = nlp.add_pipe('ner')
    for label in ['PERSON', 'EMAIL', 'PHONE']:
        ner.add_label(label)
    source = ROOT/'data/benchmark'
    split_manifest = json.loads((ROOT/'artifacts/split_manifest.json').read_text(encoding='utf-8'))
    for split, suffix in [('train', 'spacy'), ('validation', 'jsonl')]:
        expected = split_manifest['splits'][split]['sha256_docbin' if suffix == 'spacy' else 'sha256_jsonl']
        if hashlib.sha256((source/f'{split}.{suffix}').read_bytes()).hexdigest() != expected:
            raise ValueError('Prepared split checksum mismatch; rerun prepare_training.py.')
    train = list(DocBin().from_disk(source/'train.spacy').get_docs(nlp.vocab))
    validation = [json.loads(line) for line in (source/'validation.jsonl').read_text(encoding='utf-8').splitlines()]
    train = train[:args.train_limit] if args.train_limit is not None else train
    validation = validation[:args.validation_limit] if args.validation_limit is not None else validation
    if not train or not validation:
        raise ValueError('Empty training/validation data.')
    output = (ROOT/args.output).resolve() if args.output else ROOT/('artifacts/ner-smoke' if args.smoke else 'artifacts/ner')
    output.mkdir(parents=True, exist_ok=True)
    if (output/'training_manifest.json').exists():
        raise FileExistsError('Output contains a previous run. Choose a new --output directory.')
    optimizer = nlp.initialize(get_examples=lambda: [Example(nlp.make_doc(d.text), d) for d in train[:100]])
    optimizer.learn_rate = config['learning_rate']
    history, best, stale = [], -1., 0
    start = time.perf_counter()
    for epoch in range(1, args.max_epochs+1):
        epoch_start = time.perf_counter()
        order = list(range(len(train))); random.Random(args.seed+epoch).shuffle(order)
        batch, tokens, losses = [], 0, {}
        for idx in order:
            gold = train[idx]
            if batch and tokens+len(gold) > args.batch_tokens:
                nlp.update(batch, sgd=optimizer, drop=config['dropout'], losses=losses)
                batch, tokens = [], 0
            batch.append(Example(nlp.make_doc(gold.text), gold)); tokens += len(gold)
        if batch:
            nlp.update(batch, sgd=optimizer, drop=config['dropout'], losses=losses)
        if not math.isfinite(float(losses['ner'])):
            raise RuntimeError('Non-finite training loss.')
        metrics = score_records(validation, lambda text: [(e.start_char,e.end_char,e.label_) for e in nlp(text).ents])
        f1 = metrics['micro']['f1']
        if f1 is None:
            raise ValueError('Validation contains no measurable entities.')
        row = {'epoch': epoch, 'train_loss': float(losses['ner']), 'validation': metrics,
               'seconds': time.perf_counter()-epoch_start}
        history.append(row)
        (output/'training_history.json').write_text(json.dumps(history, indent=2),encoding='utf-8')
        if f1 > best:
            gain = f1-best
            best, best_epoch = f1, epoch
            nlp.to_disk(output/'model-best')
            stale = 0 if gain >= config['min_delta'] else stale+1
        else:
            stale += 1
        print(f'Epoch {epoch}: loss={losses["ner"]:.3f}, validation F1={f1:.4f}',flush=True)
        if stale >= args.patience:
            break
    nlp.to_disk(output/'model-last')
    checksum = checkpoint_hash(output/'model-best')
    manifest = {'initialization': 'from_scratch', 'purpose': 'environment_smoke' if args.smoke else 'project_training',
                'model_version': 'ner-'+checksum[:12], 'checkpoint_sha256': checksum,
                'device': args.device, 'backend': ner.model.ops.name, 'seed': args.seed,
                'config': {**config, 'device': args.device, 'seed': args.seed,
                           'max_epochs': args.max_epochs, 'patience': args.patience, 'batch_tokens': args.batch_tokens},
                'best_epoch': best_epoch, 'validation_best_f1': best,
                'train_documents': len(train), 'validation_documents': len(validation),
                'elapsed_seconds': time.perf_counter()-start,
                'split_manifest_sha256': hashlib.sha256((ROOT/'artifacts/split_manifest.json').read_bytes()).hexdigest(),
                'versions': {name: importlib.metadata.version(name) for name in ['spacy','thinc','numpy']}}
    (output/'training_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('Saved run:',output,flush=True)


if __name__ == '__main__':
    main()
