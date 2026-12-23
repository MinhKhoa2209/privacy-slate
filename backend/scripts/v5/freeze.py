"""Record exactly what will be scored on holdout v5. Run once, commit, then run evaluate_current.py."""
from _bootstrap import ROOT
from datetime import datetime, timezone
import hashlib
import json
import sys

from backend.app.nlp import engine


def main():
    path = ROOT / 'artifacts/v5/freeze_manifest.json'
    if path.exists():
        sys.exit('v5 is already frozen.')
    model = json.loads((ROOT / 'artifacts/ner/training_manifest.json').read_text(encoding='utf-8'))
    sha = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
    path.write_text(json.dumps({
        'frozen_at_utc': datetime.now(timezone.utc).isoformat(), 'model_version': model['model_version'],
        'checkpoint_sha256': model['checkpoint_sha256'], 'rules_version': engine.VERSION, 'served_labels': engine.SERVED,
        'engine_source_hashes': engine.source_hashes(), 'holdout_manifest_sha256': sha('artifacts/v5/holdout_manifest.json'),
        'selection_rule_sha256': sha('configs/v5/selection_rule.json')}, indent=2) + '\n', encoding='utf-8')
    print(path.read_text(encoding='utf-8'))


if __name__ == '__main__':
    main()
