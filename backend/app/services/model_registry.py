import json
import os
from pathlib import Path
from threading import Lock
from backend.artifacts import checkpoint_hash

ROOT = Path(__file__).resolve().parents[3]


class ModelRegistry:
    def __init__(self, model_path: Path | None = None):
        self.path = model_path or Path(os.environ.get('PRIVACY_SLATE_MODEL_PATH', ROOT / 'artifacts/ner/model-best'))
        self.path = self.path.resolve() if self.path.is_absolute() else (ROOT / self.path).resolve()
        self.nlp = None
        self.version = None
        self.failure = 'CHECKPOINT_NOT_FOUND'
        self.lock = Lock()

    def load(self):
        self.nlp = None
        self.version = None
        self.failure = 'CHECKPOINT_NOT_FOUND'
        if not self.path.is_dir():
            return
        try:
            import spacy
            import backend.v3.spacy_ext  # noqa: F401  (v3 checkpoints reference its scorer/readers)
            spacy.require_cpu()
            nlp = spacy.load(self.path)
            if 'ner' not in nlp.pipe_names or not {'PERSON', 'EMAIL', 'PHONE'} <= set(nlp.get_pipe('ner').labels):
                self.failure = 'CHECKPOINT_LABEL_MISMATCH'
                return
            manifest_path = self.path.parent / 'training_manifest.json'
            manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
            if (manifest.get('initialization') not in {'from_scratch', 'self_pretrained'} or not manifest.get('model_version')
                    or (manifest.get('initialization') == 'self_pretrained' and not manifest.get('pretrain_corpus_manifest_sha256'))
                    or manifest.get('external_weights', False)
                    or manifest.get('purpose') != 'project_training'
                    or manifest.get('checkpoint_sha256') != checkpoint_hash(self.path)):
                self.failure = 'CHECKPOINT_MANIFEST_INVALID'
                return
            self.nlp, self.version, self.failure = nlp, manifest['model_version'], None
        except Exception:
            # Do not expose paths, exception payloads or model internals to clients.
            self.failure = 'CHECKPOINT_LOAD_FAILED'

    @property
    def ready(self):
        return self.nlp is not None
