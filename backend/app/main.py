from contextlib import asynccontextmanager
import hashlib
import json
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .schemas import AnalyzeRequest, AnalyzeResponse, AnnotateRequest, AnnotateResponse, RenderRequest, RenderResponse
from .nlp.entities import Candidate, document_hash, entity_id
from .nlp.engine import detect, VERSION, PIPELINE, STEPS, SENSITIVITY, source_hashes
from .nlp.span_resolver import resolve
from .nlp.pseudonymizer import annotate, render
from .services.model_registry import ModelRegistry, ROOT


class PrivateBodyLimit:
    """Bound request data and disable caching of both errors and results."""
    def __init__(self, app, max_bytes=262144):
        self.app, self.max_bytes = app, max_bytes

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)

        response_started = False

        async def private_send(message):
            nonlocal response_started
            if message['type'] == 'http.response.start':
                response_started = True
                headers = [(k, v) for k, v in message.get('headers', []) if k.lower() != b'cache-control']
                message['headers'] = headers + [(b'cache-control', b'no-store'), (b'x-content-type-options', b'nosniff')]
            await send(message)

        parts, size = [], 0
        while True:
            event = await receive()
            if event['type'] == 'http.disconnect':
                return
            data = event.get('body', b'')
            size += len(data)
            if size > self.max_bytes:
                return await JSONResponse({'error': {'code': 'PAYLOAD_TOO_LARGE'}}, status_code=413)(scope, receive, private_send)
            parts.append(data)
            if not event.get('more_body', False):
                break
        sent = False

        async def replay():
            nonlocal sent
            if sent:
                # End-of-body is not a client disconnect. FileResponse listens
                # for the real disconnect; fabricating one truncates streaming.
                return await receive()
            sent = True
            return {'type': 'http.request', 'body': b''.join(parts), 'more_body': False}
        try:
            await self.app(scope, replay, private_send)
        except Exception:
            # Never propagate NLP exceptions with document content into Uvicorn logs.
            if not response_started:
                await JSONResponse({'error': {'code': 'INTERNAL_ERROR'}}, status_code=500)(scope, receive, private_send)


def create_app(registry=None):
    registry = registry or ModelRegistry()

    @asynccontextmanager
    async def lifespan(app):
        registry.load()
        app.state.registry = registry
        yield

    app = FastAPI(title='Privacy Slate API', version='0.1.0', lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=['http://localhost:5173', 'http://127.0.0.1:5173'],
                       allow_methods=['GET', 'POST'], allow_headers=['Content-Type'])
    app.add_middleware(PrivateBodyLimit)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # Default Pydantic errors contain input; deliberately do not echo them.
        known = {'body', 'text', 'mode', 'sensitivity', 'style', 'detectors', 'document_hash', 'spans', 'selected_ids', 'id', 'start', 'end', 'label'}
        fields = [[part if isinstance(part, int) or part in known else 'unknown_field' for part in e['loc']]
                  for e in exc.errors()]
        return JSONResponse({'error': {'code': 'INVALID_REQUEST', 'fields': fields}}, status_code=422)

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return JSONResponse({'error': {'code': exc.detail}}, status_code=exc.status_code)

    @app.exception_handler(Exception)
    async def unexpected_error(request, exc):
        return JSONResponse({'error': {'code': 'INTERNAL_ERROR'}}, status_code=500, headers={'Cache-Control': 'no-store'})

    @app.get('/api/v1/health')
    def health():
        result = {'ready': registry.ready, 'engine_version': registry.version,
                  'supported_types': ['PERSON', 'EMAIL', 'PHONE'], 'regex_diagnostics_available': True,
                  'model_version': registry.version, 'rules_version': VERSION,
                  'pipeline': PIPELINE, 'postprocess': STEPS, 'sensitivity_modes': list(SENSITIVITY),
                  'reason': registry.failure}
        return JSONResponse(result, status_code=200 if registry.ready else 503)

    @app.post('/api/v1/analyze', response_model=AnalyzeResponse)
    def analyze(body: AnalyzeRequest):
        if body.mode == 'hybrid' and not registry.ready:
            raise HTTPException(503, 'NER_CHECKPOINT_NOT_READY')
        if body.mode == 'hybrid':
            with registry.lock:
                candidates = detect(body.text, registry.nlp, sensitivity=body.sensitivity)
        else:
            candidates = detect(body.text, mode='regex')
        spans, warnings = resolve(body.text, candidates)
        if len(spans) > 500:
            raise HTTPException(422, 'TOO_MANY_ENTITIES')
        if body.mode == 'regex':
            warnings.append('REGEX_DIAGNOSTIC_ONLY_PERSON_NOT_ANALYZED')
        if not spans:
            warnings.append('NO_SUPPORTED_ENTITIES_DETECTED_NOT_A_SAFETY_GUARANTEE')
        return {'document_hash': document_hash(body.text), 'engine_version': registry.version if body.mode == 'hybrid' else VERSION,
                'mode': body.mode, 'sensitivity': body.sensitivity if body.mode == 'hybrid' else 'balanced',
                'spans': annotate(body.text, spans), 'warnings': warnings}

    @app.post('/api/v1/render', response_model=RenderResponse)
    def render_document(body: RenderRequest):
        digest = document_hash(body.text)
        if digest != body.document_hash:
            raise HTTPException(409, 'DOCUMENT_CHANGED')
        items = sorted(body.spans, key=lambda x: (x.start, x.end))
        previous_end = 0
        for span in items:
            if not span.start < span.end <= len(body.text) or span.start < previous_end:
                raise HTTPException(422, 'INVALID_OR_OVERLAPPING_SPANS')
            if span.id != entity_id(digest, span.start, span.end, span.label.value):
                raise HTTPException(422, 'ENTITY_ID_MISMATCH')
            previous_end = span.end
        try:
            return render(body.text, [Candidate(s.start, s.end, s.label.value, ()) for s in items], body.selected_ids, body.style)
        except ValueError:
            raise HTTPException(422, 'INVALID_SELECTION') from None

    @app.post('/api/v1/annotate', response_model=AnnotateResponse)
    def annotate_spans(body: AnnotateRequest):
        """Assign IDs/groups/placeholders to a reviewed span list (e.g. after manual edits).
        Stateless; the server never stores the text. Overlaps are rejected, not resolved."""
        digest = document_hash(body.text)
        if digest != body.document_hash:
            raise HTTPException(409, 'DOCUMENT_CHANGED')
        items = sorted(body.spans, key=lambda x: (x.start, x.end))
        previous_end = 0
        for span in items:
            if not span.start < span.end <= len(body.text) or span.start < previous_end:
                raise HTTPException(422, 'INVALID_OR_OVERLAPPING_SPANS')
            if not body.text[span.start:span.end].strip():
                raise HTTPException(422, 'EMPTY_SPAN')
            previous_end = span.end
        spans = [Candidate(s.start, s.end, s.label.value, tuple(sorted(set(s.detectors)))) for s in items]
        return {'document_hash': digest, 'spans': annotate(body.text, spans)}

    @app.get('/api/v1/evaluation')
    def evaluation():
        metrics_path = ROOT / 'artifacts/metrics.json'
        metrics = json.loads(metrics_path.read_text(encoding='utf-8')) if metrics_path.exists() else None
        audit_path = ROOT / 'artifacts/preprocessing_audit.json'
        audit = json.loads(audit_path.read_text(encoding='utf-8')) if audit_path.exists() else None
        split_path = ROOT / ((metrics or {}).get('split_manifest_path') or 'artifacts/split_manifest.json')
        split_hash = hashlib.sha256(split_path.read_bytes()).hexdigest() if split_path.exists() else None
        provenance = {
            'model_ready': registry.ready,
            'model_version_matches': metrics is not None and metrics.get('model_version') == registry.version,
            'rule_version_matches': metrics is not None and metrics.get('rules_version') == VERSION,
            'training_split_matches': metrics is not None and metrics.get('split_manifest_sha256') == split_hash,
            'engine_sources_match': metrics is not None and (not metrics.get('engine_source_hashes') or metrics['engine_source_hashes'] == source_hashes()),
        }
        current = (metrics is not None and registry.ready
                   and metrics.get('model_version') == registry.version
                   and metrics.get('rules_version') == VERSION
                   and split_hash is not None and metrics.get('split_manifest_sha256') == split_hash)
        if current and metrics.get('engine_source_hashes'):
            current = metrics['engine_source_hashes'] == source_hashes()
        if current and metrics.get('evaluation_manifest_sha256'):
            evaluation_path = ROOT / (metrics.get('evaluation_manifest_path') or 'artifacts/evaluation_manifest.json')
            current = evaluation_path.is_file() and hashlib.sha256(evaluation_path.read_bytes()).hexdigest() == metrics['evaluation_manifest_sha256']
        status = 'not_evaluated' if metrics is None else 'evaluated' if current else 'stale_checkpoint'
        def artifact(name):
            path = ROOT / 'artifacts' / name
            return json.loads(path.read_text(encoding='utf-8')) if path.exists() else None
        model_path = getattr(registry, 'path', None)
        training = None
        if model_path and status == 'evaluated':
            manifest_path = model_path.parent / 'training_manifest.json'
            history_path = model_path.parent / 'training_history.json'
            if manifest_path.exists():
                manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
                if manifest.get('model_version') == registry.version:
                    training = {**manifest, 'history': json.loads(history_path.read_text(encoding='utf-8')) if history_path.exists() else []}
                    # v3 manifests point to the split and the source run instead of repeating their figures.
                    split_doc = json.loads(split_path.read_text(encoding='utf-8')) if split_path.exists() else {}
                    for key, split_name in (('train_documents', 'train'), ('validation_documents', 'validation')):
                        documents = split_doc.get('splits', {}).get(split_name, {}).get('documents')
                        if documents is not None:
                            training.setdefault(key, documents)
                    if isinstance(manifest.get('validation'), dict):
                        training.setdefault('validation_best_f1', manifest['validation'].get('f1'))
                    result_path = ROOT / str(manifest.get('source_run', '')) / 'result.json'
                    if manifest.get('source_run') and result_path.is_file():
                        training.setdefault('elapsed_seconds', json.loads(result_path.read_text(encoding='utf-8')).get('train_seconds'))
        errors = artifact('error_examples.json')
        if errors and (not metrics or errors.get('model_version') != metrics.get('model_version')):
            errors = None
        if errors and errors.get('rules_version') and errors['rules_version'] != metrics.get('rules_version'):
            errors = None
        return {'status': status, 'metrics': metrics, 'dataset_audit': audit,
                'provenance': provenance,
                'training': training, 'dataset_manifest': artifact('dataset_manifest.json'),
                'error_examples': errors,
                'scope': ['PERSON', 'EMAIL', 'PHONE'], 'offset_unit': 'unicode_code_point'}

    @app.get('/api/v1/evaluation/v3')
    def evaluation_v3():
        """v3 experiment summary (validation) and, once frozen and scored, holdout v3 results."""
        def load(relative):
            path = ROOT / relative
            return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None
        summary = load('artifacts/v3/experiments/summary.json') or {}
        state = load('artifacts/v3/experiments/state.json') or {}
        final = load('reports/v3/final_report.json')
        policy = load('reports/v3/policy_selection.json')
        split = load('artifacts/v3/split_manifest.json')
        rows = [{k: v[k] for k in ['exp', 'variant', 'f1_mean', 'f1_std', 'recall_mean', 'precision_mean', 'seeds']}
                for v in summary.values()]
        curve = []
        for v in summary.values():
            if v['exp'] == 'E1' and v['variant'].startswith('base_'):
                n = v['variant'][5:]
                docs = split['splits']['train']['documents'] if n == 'full' and split else int(n) if n.isdigit() else None
                if docs:
                    curve.append({'documents': docs, 'f1': v['f1_mean']})
        status = 'final' if final else 'validation_only' if rows else 'not_available'
        return {'status': status, 'experiments': rows, 'decisions': state.get('decisions', []),
                'learning_curve': sorted(curve, key=lambda x: x['documents']),
                'holdout': final.get('holdout') if final else None,
                'policy': {'selected_steps': policy['selected_steps']} if policy else None,
                'slices': final.get('slices') if final else None}

    @app.get('/api/v1/examples')
    def examples():
        return json.loads((ROOT / 'data/demo/examples.json').read_text(encoding='utf-8'))

    # Production demo: one local Python process serves the built React app.
    # Only known SPA routes fall back to index; unknown API paths remain 404.
    frontend = ROOT / 'frontend/dist'
    if (frontend / 'assets').is_dir():
        app.mount('/assets', StaticFiles(directory=frontend / 'assets'), name='frontend-assets')

    @app.get('/', include_in_schema=False)
    @app.get('/workspace', include_in_schema=False)
    @app.get('/evaluation', include_in_schema=False)
    def frontend_page():
        if not (frontend / 'index.html').is_file():
            raise HTTPException(404, 'FRONTEND_BUILD_NOT_FOUND')
        return FileResponse(frontend / 'index.html', media_type='text/html')

    @app.get('/slate.svg', include_in_schema=False)
    def frontend_icon():
        if not (frontend / 'slate.svg').is_file():
            raise HTTPException(404, 'FRONTEND_BUILD_NOT_FOUND')
        return FileResponse(frontend / 'slate.svg', media_type='image/svg+xml')

    return app


app = create_app()
