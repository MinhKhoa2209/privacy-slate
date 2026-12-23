import json
import os
from pathlib import Path
from threading import Lock
from backend.app.nlp.engine import SERVED
from backend.artifacts import checkpoint_hash

ROOT = Path(__file__).resolve().parents[3]


def _resolve(path):
    path = Path(path)
    return path.resolve() if path.is_absolute() else (ROOT / path).resolve()


class ModelRegistry:
    """The self-trained English NER checkpoint with its training manifest."""

    def __init__(self, model_path: Path | None = None):
        self.path = _resolve(model_path or os.environ.get('PRIVACY_SLATE_MODEL_PATH', 'artifacts/ner/model-best'))
        self.nlp = self.version = None
        self.failure = 'CHECKPOINT_NOT_FOUND'
        self.lock = Lock()

    def load(self):
        self.nlp, self.version, self.failure = self._load(self.path, set(SERVED))

    @staticmethod
    def _load(path, labels):
        """Returns (nlp, version, failure); never raises and never exposes paths or internals."""
        if not path.is_dir():
            return None, None, 'CHECKPOINT_NOT_FOUND'
        try:
            import spacy
            import backend.v3.spacy_ext  # noqa: F401  (checkpoints reference its scorers and readers)
            spacy.require_cpu()
            nlp = spacy.load(path)
            if 'ner' not in nlp.pipe_names or not labels <= set(nlp.get_pipe('ner').labels):
                return None, None, 'CHECKPOINT_LABEL_MISMATCH'
            manifest_path = path.parent / 'training_manifest.json'
            manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
            if (manifest.get('initialization') not in {'from_scratch', 'self_pretrained'} or not manifest.get('model_version')
                    or (manifest.get('initialization') == 'self_pretrained' and not manifest.get('pretrain_corpus_manifest_sha256'))
                    or manifest.get('external_weights', False)
                    or manifest.get('purpose') != 'project_training'
                    or manifest.get('checkpoint_sha256') != checkpoint_hash(path)):
                return None, None, 'CHECKPOINT_MANIFEST_INVALID'
            return nlp, manifest['model_version'], None
        except Exception:
            # Do not expose paths, exception payloads or model internals to clients.
            return None, None, 'CHECKPOINT_LOAD_FAILED'

    @property
    def ready(self):
        return self.nlp is not None
