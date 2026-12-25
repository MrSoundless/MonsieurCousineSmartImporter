"""Loopback-only desktop web app. Run via START.vbs (no hosted service)."""
import argparse
import asyncio
import json
import msvcrt
import os
from pathlib import Path
import secrets
import threading
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import webbrowser

from validation import BATCH_JSON_LIMIT, SINGLE_JSON_LIMIT, InputError, keys, parse
from storage import Session, Journal, data_root
from service import Backend, Importer, explain, login, public_job
from weekmenu import parse_batch, shopping_list, import_batch

HERE = Path(__file__).parent


def preview_recipe(parsed):
    return {key: value for key, value in parsed.items() if key != 'photo'} | {
        'has_photo': parsed.get('photo') is not None,
    }


def preview_week(rows, app):
    async def load_catalogs():
        catalogs, errors = {}, {}
        languages = {row['parsed']['document']['recipe']['language'] for row in rows if 'parsed' in row}
        for language in sorted(languages):
            try:
                catalogs[language] = await app.backend.options(language)
            except Exception as exc:
                errors[language] = explain(exc)
        return catalogs, errors

    catalogs, errors = asyncio.run(load_catalogs()) if app.options else ({}, {})
    return {'rows': [row | {'parsed': preview_recipe(row['parsed'])} if 'parsed' in row else row
                     for row in rows], 'shopping': shopping_list(rows),
            'catalogs': catalogs, 'catalog_errors': errors}


class App:
    def __init__(self, root):
        self.language_file = root / 'interface-language.txt'
        self.root, self.session, self.journal = root, Session(root), Journal(root)
        self.backend = Backend(self.session)
        self.importer = Importer(self.journal, self.backend, root)
        self.token = secrets.token_urlsafe(32)
        self.lock = threading.Lock()
        self.busy, self.action, self.error, self.result, self.options = False, '', None, None, None
        self.batch = []

    def account(self):
        saved = self.session.load()
        if not saved:
            raise InputError('Sign in first.')
        return saved['account_key']

    def background(self, label, work):
        with self.lock:
            if self.busy:
                raise InputError('An operation is already running. Wait for it to finish.')
            self.busy, self.action, self.error, self.result = True, label, None, None
        def worker():
            try:
                result = asyncio.run(work())
                with self.lock:
                    self.result = result
            except Exception as exc:
                with self.lock:
                    self.error = explain(exc)
            finally:
                with self.lock:
                    self.busy = False
        threading.Thread(target=worker, daemon=True).start()

    def snapshot(self):
        try:
            saved = self.session.load()
            history = [public_job(j) for j in self.journal.recent(saved['account_key'])] if saved else []
            session_error = None
        except Exception:
            saved, history = None, []
            session_error = 'The saved session could not be read. Sign in again.'
        with self.lock:
            return {'saved_session': bool(saved), 'connected': bool(self.options and saved),
                    'options': self.options, 'busy': self.busy, 'action': self.action,
                    'batch': [dict(row) for row in self.batch],
                    'error': self.error or session_error, 'result': self.result, 'history': history}


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *_):
            pass  # No URLs, recipes, photos or cookies in access logs.

        def setup(self):
            super().setup()
            self.connection.settimeout(20)

        def send(self, code, body, mime='application/json; charset=utf-8'):
            if not isinstance(body, bytes):
                body = json.dumps(body, ensure_ascii=False).encode('utf-8')
            self.send_response(code)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
            self.send_header('Connection', 'close')
            self.end_headers()
            self.close_connection = True
            self.wfile.write(body)

        def authorized(self, mutation=False):
            expected_host = f'127.0.0.1:{self.server.server_port}'
            if self.headers.get('Host') != expected_host:
                self.send(403, {'error': 'Use the local start link.'})
                return False
            if self.path.startswith('/api/'):
                if not secrets.compare_digest(self.headers.get('X-Importer-Token', ''), app.token):
                    self.send(403, {'error': 'Reopen the importer with START.cmd.'})
                    return False
            origin = self.headers.get('Origin', '')
            extension_pairing = self.path == '/api/browser-session' and re.fullmatch(r'chrome-extension://[a-p]{32}', origin)
            if mutation and origin != 'http://' + expected_host and not extension_pairing:
                self.send(403, {'error': 'Request rejected because it came from another website.'})
                return False
            return True

        def do_GET(self):
            if not self.authorized():
                return
            if self.path == '/api/status':
                self.send(200, app.snapshot())
                return
            if self.path == '/ping':
                self.send(200, {'app': 'mc-importer', 'version': 1})
                return
            assets = {'/': ('index.html', 'text/html; charset=utf-8'),
                      '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
                      '/style.css': ('style.css', 'text/css; charset=utf-8')}
            if self.path not in assets:
                self.send(404, {'error': 'Not found.'})
                return
            name, mime = assets[self.path]
            content = (HERE / 'web' / name).read_bytes()
            if name == 'index.html':
                content = content.replace(b'__TOKEN__', app.token.encode())
                try:
                    language = app.language_file.read_text(encoding='ascii').strip()
                except (OSError, UnicodeError):
                    language = ''
                content = content.replace(b'__INTERFACE_LANGUAGE__', language.encode() if language in ('en', 'nl') else b'')
            self.send(200, content, mime)

        def do_POST(self):
            if not self.authorized(mutation=True):
                return
            if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
                self.send(415, {'error': 'Expected JSON.'})
                return
            try:
                length = int(self.headers.get('Content-Length', '0'))
                limit = {
                    '/api/week-import': 2 * BATCH_JSON_LIMIT + 2000000,
                    '/api/week-preview': BATCH_JSON_LIMIT + 2000000,
                    '/api/preview': BATCH_JSON_LIMIT + 2000000,
                    '/api/import': 2 * SINGLE_JSON_LIMIT + 2000000,
                }.get(self.path, 6500000)
                if not 0 < length <= limit or self.headers.get('Transfer-Encoding'):
                    raise InputError('The request is missing or too large.')
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict):
                    raise InputError('Expected an object.')
                self.dispatch(data)
            except (InputError, ValueError, RecursionError) as exc:
                message = str(exc) if isinstance(exc, InputError) else 'Invalid request.'
                self.send(400, {'error': message})
            except Exception as exc:
                self.send(500, {'error': explain(exc)})

        def dispatch(self, data):
            if self.path == '/api/interface-language':
                keys(data, ['language'], ['language'], 'Request')
                if data['language'] not in ('en', 'nl'):
                    raise InputError('Invalid interface language.')
                with app.lock:
                    temporary = app.language_file.with_suffix('.tmp')
                    temporary.write_text(data['language'], encoding='ascii')
                    temporary.replace(app.language_file)
                self.send(200, {'saved': True})
                return
            if self.path == '/api/browser-session':
                keys(data, ['cookies'], ['cookies'], 'Pairing')
                cookies = data['cookies']
                if not isinstance(cookies, list) or not 1 <= len(cookies) <= 100:
                    raise InputError('No usable Monsieur Cuisine session was received.')
                cleaned = []
                for cookie in cookies:
                    if not isinstance(cookie, dict):
                        raise InputError('Invalid session.')
                    item = {key: cookie.get(key) for key in ('name', 'value', 'domain', 'path')}
                    if any(not isinstance(value, str) or len(value) > 16000 or '\r' in value or '\n' in value for value in item.values()):
                        raise InputError('Invalid session.')
                    if item['domain'].lstrip('.') in ('www.monsieur-cuisine.com', 'monsieur-cuisine.com'):
                        cleaned.append(item)
                if not any(item['name'].startswith('wordpress_logged_in_') for item in cleaned):
                    raise InputError('Sign in to Monsieur Cuisine in this browser first.')
                async def work():
                    # Check the candidate before replacing the current connection.
                    class CandidateSession:
                        def load(self):
                            return {'cookies': cleaned}
                    opts = await Backend(CandidateSession()).options()
                    app.session.save(cleaned)
                    with app.lock:
                        app.options = opts
                    return {'connected': True}
                app.background('Checking browser session', work)
                self.send(202, {'started': True})
            elif self.path == '/api/week-preview':
                keys(data, ['json'], ['json'], 'Request')
                rows = parse_batch(data['json'])
                self.send(200, preview_week(rows, app))
            elif self.path == '/api/week-import':
                keys(data, ['json', 'choices', 'photos'], ['json', 'choices'], 'Request')
                rows = parse_batch(data['json'])
                if not isinstance(data['choices'], dict) or not data['choices']:
                    raise InputError('Select at least one recipe.')
                eligible = {str(r['index']) for r in rows if r.get('parsed') and not r['parsed']['blocking']}
                if not set(data['choices']) <= eligible or not all(isinstance(c, dict) and c.get('checked') is True for c in data['choices'].values()):
                    raise InputError('Review the selected recipes and resolve any open issues.')
                choices = {int(k): v for k, v in data['choices'].items()}
                photos = data.get('photos', {})
                if not isinstance(photos, dict) or not set(photos) <= set(data['choices']):
                    raise InputError('Attach photos only to selected recipes.')
                async def work():
                    account = app.account()
                    with app.lock:
                        app.batch = [{'title': r['title'], 'status': 'Waiting' if r['index'] in choices else 'Skipped',
                                      'error': r.get('error')} for r in rows]
                    def report(index, status, error):
                        with app.lock:
                            app.batch[index].update(status=status, error=error)
                    await import_batch(app.importer, account, rows, choices, report, photos=photos)
                app.background('Saving recipes privately one at a time', work)
                self.send(202, {'started': True})
            elif self.path == '/api/preview':
                keys(data, ['json'], ['json'], 'Request')
                raw = data['json']
                if isinstance(raw, str) and re.match(r'^\s*\ufeff?\s*(?:```(?:json)?[ \t]*\r?\n\s*)?\[', raw, re.I):
                    rows = parse_batch(raw)
                    self.send(200, preview_week(rows, app))
                    return
                parsed = parse(data['json'])
                result = preview_recipe(parsed)
                if app.options:
                    language = parsed['document']['recipe'].get('language') or 'en-US'
                    result['options'] = asyncio.run(app.backend.options(language))
                self.send(200, result)
            elif self.path in ['/api/login', '/api/check']:
                interactive = self.path == '/api/login'
                keys(data, [] if interactive else ['language'], [], 'Request')
                language = data.get('language', 'en-US')
                if not isinstance(language, str) or not re.fullmatch(r'[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,3}', language):
                    raise InputError('Invalid recipe language.')
                async def work():
                    with app.lock:
                        app.options = None
                    opts = await login(app.session, app.backend) if interactive else await app.backend.options(language)
                    with app.lock:
                        app.options = opts
                    return {'connected': True}
                app.background('Signing in in the Lidl window' if interactive else 'Checking account', work)
                self.send(202, {'started': True})
            elif self.path == '/api/logout':
                keys(data, [], [], 'Request')
                with app.lock:
                    if app.busy:
                        raise InputError('Wait for the operation to finish.')
                    app.session.clear()
                    app.options, app.result, app.error = None, None, None
                    app.batch = []
                self.send(200, {'signed_out': True})
            elif self.path == '/api/import':
                keys(data, ['json', 'choices', 'photo'], ['json', 'choices'], 'Request')
                parsed = parse(data['json'])
                if not app.options:
                    raise InputError('Sign in or check your connection before importing.')
                if data['choices'].get('checked') is not True:
                    raise InputError('Review the recipe and verify your account first.')
                async def work():
                    photo = data.get('photo') or parsed['photo']
                    return await app.importer.start(app.account(), parsed, data['choices'], photo)
                app.background('Saving recipe privately', work)
                self.send(202, {'started': True})
            elif self.path == '/api/forget':
                keys(data, ['digest', 'checked'], ['digest', 'checked'], 'Request')
                if data['checked'] is not True or not isinstance(data['digest'], str):
                    raise InputError('Confirm that you removed the draft first.')
                with app.lock:
                    if app.busy:
                        raise InputError('Wait for the operation to finish.')
                    account = app.account()
                    job = app.journal.get(account, data['digest'])
                    if not job or job['stage'] == 'done' or not job.get('error'):
                        raise InputError('Only a failed import can be cleared.')
                    app.journal.forget(account, data['digest'])
                    app.result, app.error, app.batch = None, None, []
                self.send(200, {'forgotten': True})
            elif self.path == '/api/resume':
                keys(data, ['digest', 'checked'], ['digest', 'checked'], 'Request')
                if data['checked'] is not True:
                    raise InputError('Confirm that you want to resume this import.')
                async def work():
                    account = app.account()
                    job = app.journal.get(account, data['digest'])
                    if not job:
                        raise InputError('Import not found for this account.')
                    await app.backend.options()
                    return await app.importer.run(account, job)
                app.background('Resuming existing import', work)
                self.send(202, {'started': True})
            elif self.path == '/api/stop':
                keys(data, [], [], 'Request')
                with app.lock:
                    if app.busy:
                        raise InputError('Wait for the operation to finish before exiting.')
                self.send(200, {'stopped': True})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
            else:
                self.send(404, {'error': 'Not found.'})
    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--port', type=int, default=0)
    args = parser.parse_args()
    root = data_root()
    lock_file = (root / 'instance.lock').open('a+b')
    if lock_file.tell() == 0:
        lock_file.write(b'0')
        lock_file.flush()
    lock_file.seek(0)
    try:
        msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        try:
            port = int((root / 'port.txt').read_text())
            if 1 <= port <= 65535:
                webbrowser.open(f'http://127.0.0.1:{port}/')
        finally:
            lock_file.close()
        return
    app = App(root)
    server = ThreadingHTTPServer(('127.0.0.1', args.port), make_handler(app))
    server.daemon_threads = True
    (root / 'port.txt').write_text(str(server.server_port))
    url = f'http://127.0.0.1:{server.server_port}/'
    print(url, flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        lock_file.close()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, 'The importer could not start. Extract the entire archive and run START.cmd to see the startup error.', 'Monsieur Cuisine Importer', 16)
        raise
