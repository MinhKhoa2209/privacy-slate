"""Check actual CuPy computation and, optionally, a tiny spaCy GPU update.

This verifies the environment, not the trained Privacy Slate model's quality.
No project dataset or pretrained weights are downloaded by this script.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import sys
import time


def run(smoke_train: bool) -> dict:
    import cupy as cp
    import numpy as np
    import spacy

    start = time.perf_counter()
    if cp.cuda.runtime.getDeviceCount() < 1:
        raise RuntimeError('No CUDA GPU is available to CuPy.')
    props = cp.cuda.runtime.getDeviceProperties(0)
    name = props['name']
    if isinstance(name, bytes):
        name = name.decode('utf-8')
    with cp.cuda.Device(0):
        # Exercise allocation, a compiled elementwise kernel and cuBLAS.
        x = cp.arange(1024, dtype=cp.float32).reshape(32, 32) / 1024
        actual = cp.asnumpy((x * x) @ x.T)
        host = cp.asnumpy(x)
        np.testing.assert_allclose(actual, (host * host) @ host.T, rtol=1e-4, atol=1e-4)
        cp.cuda.get_current_stream().synchronize()

    if not spacy.require_gpu(0):
        raise RuntimeError('spaCy did not activate GPU 0.')
    report = {
        'status': 'passed',
        'purpose': 'GPU environment verification, not project-model evaluation',
        'python': sys.version.split()[0],
        'python_executable': sys.executable,
        'platform': platform.platform(),
        'gpu': name,
        'total_vram_mib': props['totalGlobalMem'] // (1024 * 1024),
        'cuda_runtime_version': cp.cuda.runtime.runtimeGetVersion(),
        'cuda_driver_version': cp.cuda.runtime.driverGetVersion(),
        'versions': {p: importlib.metadata.version(p) for p in
                     ['spacy', 'thinc', 'cupy-cuda12x', 'numpy']},
        'cupy_elementwise_and_matmul': 'passed',
        'spacy_require_gpu': True,
    }

    if smoke_train:
        from spacy.training import Example
        from spacy.util import fix_random_seed

        fix_random_seed(42)
        nlp = spacy.blank('en')
        ner = nlp.add_pipe('ner')
        for label in ['PERSON', 'EMAIL', 'PHONE']:
            ner.add_label(label)
        synthetic = [
            ('Contact Alice Smith at alice@example.com.',
             [('Alice Smith', 'PERSON'), ('alice@example.com', 'EMAIL')]),
            ('Bob Jones can call +1 202-555-0147.',
             [('Bob Jones', 'PERSON'), ('+1 202-555-0147', 'PHONE')]),
            ('The meeting will start tomorrow.', []),
        ]
        examples = []
        for text, entities in synthetic:
            spans = [(text.index(value), text.index(value) + len(value), label)
                     for value, label in entities]
            doc = nlp.make_doc(text)
            if any(doc.char_span(a, b, alignment_mode='strict') is None for a, b, _ in spans):
                raise RuntimeError('Synthetic annotation does not align with tokenizer.')
            examples.append(Example.from_dict(doc, {'entities': spans}))

        optimizer = nlp.initialize(get_examples=lambda: examples)
        parameters = [node.get_param(key) for node in ner.model.walk()
                      for key in node.param_names if node.has_param(key)]
        gpu_parameters = [p for p in parameters if isinstance(p, cp.ndarray)]
        if ner.model.ops.name != 'cupy' or not gpu_parameters:
            raise RuntimeError('NER parameters are not on the CuPy GPU backend.')
        before = [p.copy() for p in gpu_parameters]
        losses = []
        for _ in range(3):
            step_losses = {}
            nlp.update(examples, sgd=optimizer, drop=0.0, losses=step_losses)
            value = float(step_losses['ner'])
            if not math.isfinite(value):
                raise RuntimeError('NER training loss is not finite.')
            losses.append(value)
        cp.cuda.get_current_stream().synchronize()
        changed = any(bool(cp.any(a != b).item()) for a, b in zip(before, gpu_parameters))
        if not changed:
            raise RuntimeError('GPU model parameters did not change after update.')
        report['ner_gpu_smoke_training'] = {
            'status': 'passed', 'backend': ner.model.ops.name,
            'synthetic_documents': len(examples), 'updates': len(losses),
            'losses': losses, 'parameters_changed': changed,
            'gpu_parameter_arrays': len(gpu_parameters),
            'note': 'Only an environment smoke check; no production checkpoint is saved.',
        }

    report['elapsed_seconds'] = round(time.perf_counter() - start, 3)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smoke-train', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    try:
        report = run(args.smoke_train)
    except Exception as exc:
        report = {'status': 'failed', 'error_type': type(exc).__name__, 'error': str(exc)}
    print(json.dumps(report, indent=2))
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
