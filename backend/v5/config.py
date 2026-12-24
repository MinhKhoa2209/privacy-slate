"""spaCy training config for v5: the architecture and optimiser settings that won the v3 experiments."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def to_cfg(spec, seed, train_path, dev_path):
    q = lambda p: json.dumps(str(p).replace('\\', '/'))
    vectors = q(ROOT / 'artifacts/v5/vectors/spacy') if spec['vectors'] else 'null'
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
@scorers = "privacy_slate.v5_ner_scorer.v1"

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
    return f"""[paths]
train = {q(train_path)}
dev = {q(dev_path)}
vectors = {vectors}
init_tok2vec = null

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
use_averages = true
eps = 0.00000001

{schedule}
[training.score_weights]
ents_f = 1.0
ents_p = 0.0
ents_r = 0.0
ents_per_type = null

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
