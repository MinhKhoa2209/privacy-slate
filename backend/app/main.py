from contextlib import asynccontextmanager
import json
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .schemas import MAX_CHARACTERS, MAX_SPANS, AnalyzeRequest, AnalyzeResponse, AnnotateRequest, AnnotateResponse, RenderRequest, RenderResponse
from .nlp.entities import Candidate, document_hash, entity_id
from .nlp import engine
from .nlp.engine import VERSION, SENSITIVITY
from .nlp.entities import LABELS
from .documents import MAX_BYTES as MAX_UPLOAD, ExtractionError, extract, sniff
from .evaluation_report import evaluation_payload
from .nlp.span_resolver import resolve
from .nlp.pseudonymizer import annotate, render, replacements
from .export import mask_docx, redact_pdf
from .services.model_registry import ModelRegistry, ROOT


class PrivateBodyLimit:
    """Bound request data and disable caching of both errors and results."""
    def __init__(self, app, max_bytes=4 * 1024 * 1024, upload_bytes=MAX_UPLOAD + 65536):
        self.app, self.max_bytes, self.upload_bytes = app, max_bytes, upload_bytes

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        path = scope.get('path')
        limit = (self.upload_bytes if path == '/api/v1/extract' else
                 self.upload_bytes + self.max_bytes if path == '/api/v1/export' else self.max_bytes)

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
            if size > limit:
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
                       allow_methods=['GET', 'POST'], allow_headers=['Content-Type'],
                       expose_headers=['X-Replaced-Occurrences'])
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
        result = {'ready': registry.ready, 'engine_version': registry.version, 'model_version': registry.version,
                  'vi_model_version': getattr(registry, 'vi_version', None), 'rules_version': VERSION,
                  'supported_types': list(LABELS), 'languages': ['en', 'vi'],
                  'sensitivity_modes': list(SENSITIVITY), 'reason': registry.failure,
                  'limits': {'characters': MAX_CHARACTERS, 'spans': MAX_SPANS, 'upload_bytes': MAX_UPLOAD}}
        return JSONResponse(result, status_code=200 if registry.ready else 503)

    @app.post('/api/v1/analyze', response_model=AnalyzeResponse)
    def analyze(body: AnalyzeRequest):
        if body.mode == 'regex':
            candidates, language, segments = engine.detect(body.text, mode='regex'), 'en', []
        else:
            if not registry.ready:
                raise HTTPException(503, 'NER_CHECKPOINT_NOT_READY')
            with registry.lock:
                candidates, language, segments = engine.analyze(body.text, registry.nlp, getattr(registry, 'vi_nlp', None), body.sensitivity)
        spans, warnings = resolve(body.text, candidates)
        if len(spans) > MAX_SPANS:
            raise HTTPException(422, 'TOO_MANY_ENTITIES')
        if body.mode == 'regex':
            warnings.append('REGEX_DIAGNOSTIC_ONLY_PERSON_NOT_ANALYZED')
        if not spans:
            warnings.append('NO_SUPPORTED_ENTITIES_DETECTED_NOT_A_SAFETY_GUARANTEE')
        if language != 'en' and getattr(registry, 'vi_nlp', None) is None:
            warnings.append('VI_MODEL_NOT_LOADED_RULES_ONLY')
        vi_version = getattr(registry, 'vi_version', None)
        version = f'{registry.version}+{vi_version}' if vi_version else registry.version
        return {'document_hash': document_hash(body.text), 'engine_version': f'{version}/{VERSION}' if body.mode == 'hybrid' else VERSION,
                'mode': body.mode, 'sensitivity': body.sensitivity if body.mode == 'hybrid' else 'balanced',
                'language': language, 'segments': [{'start': a, 'end': b, 'language': lang} for a, b, lang in segments],
                'spans': annotate(body.text, spans), 'warnings': warnings}

    @app.post('/api/v1/extract')
    async def extract_document(request: Request):
        """Raw file bytes in, extracted text out. Nothing is written to disk or logged."""
        data = await request.body()
        try:
            return extract(data)
        except ExtractionError as error:
            raise HTTPException(413 if error.code in ('FILE_TOO_LARGE', 'TOO_MANY_PAGES', 'TOO_MANY_CHARACTERS') else 422, error.code) from None

    def checked_spans(body):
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
        return [Candidate(s.start, s.end, s.label.value, ()) for s in items]

    @app.post('/api/v1/render', response_model=RenderResponse)
    def render_document(body: RenderRequest):
        spans = checked_spans(body)
        try:
            return render(body.text, spans, body.selected_ids, body.style)
        except ValueError:
            raise HTTPException(422, 'INVALID_SELECTION') from None

    @app.post('/api/v1/export')
    async def export_document(request: Request):
        """Masked copy of the original file. Body: 4-byte big-endian length, a render request as JSON,
        then the original file bytes. The file is extracted again and must give the reviewed text."""
        data = await request.body()
        if len(data) < 4:
            raise HTTPException(422, 'INVALID_EXPORT_BODY')
        size = int.from_bytes(data[:4], 'big')
        if not 0 < size <= len(data) - 4:
            raise HTTPException(422, 'INVALID_EXPORT_BODY')
        try:
            body = RenderRequest.model_validate_json(data[4:4 + size])
        except ValueError:
            raise HTTPException(422, 'INVALID_EXPORT_BODY') from None
        original = data[4 + size:]
        try:
            kind = sniff(original) if original else 'txt'
            if kind not in ('docx', 'pdf'):
                raise HTTPException(422, 'EXPORT_NEEDS_DOCX_OR_PDF')
            extracted = extract(original)
            if 'OCR_USED' in extracted['warnings']:
                raise HTTPException(422, 'EXPORT_NEEDS_TEXT_LAYER')
            if extracted['text'] != body.text:
                raise HTTPException(409, 'FILE_DOES_NOT_MATCH_TEXT')
            spans = checked_spans(body)
            try:
                chosen, _ = replacements(body.text, spans, body.selected_ids, body.style)
            except ValueError:
                raise HTTPException(422, 'INVALID_SELECTION') from None
            if not chosen:
                raise HTTPException(422, 'NOTHING_SELECTED')
            if kind == 'docx':
                content, report = mask_docx(original, chosen)
                media = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            else:
                content, report = redact_pdf(original, [c for c in chosen])
                media = 'application/pdf'
        except ExtractionError as error:
            raise HTTPException(413 if error.code in ('FILE_TOO_LARGE', 'TOO_MANY_PAGES', 'TOO_MANY_CHARACTERS') else 422, error.code) from None
        return Response(content, media_type=media, headers={'X-Replaced-Occurrences': str(report['replaced']),
                                                            'Cache-Control': 'no-store'})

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
        return evaluation_payload(registry)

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
