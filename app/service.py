"""Private-only adapter with durable checkpoints around every remote write."""
import asyncio
import base64
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import time
from urllib.parse import urlparse
import uuid

import httpx
from PIL import Image, ImageDraw, ImageFont, ImageOps
from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).parent / 'vendor'))
from monsieur_cuisine_mcp.recipes.devices import _build_api_steps
from monsieur_cuisine_mcp.recipes.ingredients import _build_ingredient_groups
from monsieur_cuisine_mcp.recipes.nutrients import _build_nutrients
from monsieur_cuisine_mcp.recipes.payloads import _recipe_to_put_payload
from validation import InputError, parse, prepare

BASE = 'https://www.monsieur-cuisine.com'
LANG = 'en-US'


class RemoteError(RuntimeError):
    pass


def cookie_domain(domain):
    domain = domain.lstrip('.').lower()
    return domain == 'monsieur-cuisine.com' or domain.endswith('.monsieur-cuisine.com')


def explain(exc):
    if isinstance(exc, (InputError, RemoteError)):
        return str(exc)
    if isinstance(exc, (httpx.TimeoutException, httpx.NetworkError)):
        return 'The connection to Monsieur Cuisine was interrupted. Check Import history before creating another recipe.'
    return 'The operation stopped. Check Import history and sign in again if needed.'


class Backend:
    def __init__(self, session):
        self.session = session

    def client(self, language=LANG):
        saved = self.session.load()
        if not saved:
            raise RemoteError('Sign in to your Lidl account first.')
        jar = httpx.Cookies()
        for c in saved['cookies']:
            if cookie_domain(c['domain']):
                jar.set(c['name'], c['value'], domain=c['domain'], path=c.get('path', '/'))
        return httpx.AsyncClient(cookies=jar, timeout=45, follow_redirects=False, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*', 'Accept-Language': language,
            'Origin': BASE, 'Referer': BASE + '/' + language.split('-')[0].lower() + '/', 'device-type': 'web'})

    @staticmethod
    def response(response):
        if response.status_code in (401, 403):
            # Do not expose response bodies, which can include session data.
            raise RemoteError('Monsieur Cuisine refused the request (401/403). Check the draft on the website and sign in again if needed.')
        if response.status_code == 429:
            raise RemoteError('Monsieur Cuisine is rate limiting requests (429). Resume the existing import later.')
        if response.status_code >= 300:
            raise RemoteError(f'Monsieur Cuisine returned HTTP {response.status_code}. Check Import history before retrying.')
        try:
            result = response.json()
        except ValueError:
            raise RemoteError('The service returned an invalid response. Sign in again or check the service.') from None
        if not isinstance(result, dict):
            raise RemoteError('The service returned an unexpected response. Import stopped.')
        if result.get('code') not in (0, None):
            code = result.get('code')
            labels = {40004: 'The recipe is incomplete.', 40008: 'The selected category was rejected.',
                      40002: 'This status change is not allowed.'}
            detail = labels.get(code, 'The service rejected the operation.')
            safe_code = str(code) if isinstance(code, int) else 'unknown'
            raise RemoteError(f'{detail} Service code {safe_code}. Open the existing recipe on the website to check it.')
        return result

    async def call(self, endpoint, method='GET', payload=None, language=LANG):
        body = {'endpoint': endpoint, 'lang': language, 'method': method}
        if payload is not None:
            body['payload'] = payload
        async with self.client(language) as client:
            response = await client.post(BASE + '/proxy-api', json=body, headers={'x-request-id': str(uuid.uuid4())})
        return self.response(response)

    async def options(self, language=LANG):
        # A protected read proves more than merely having a cookie on disk.
        check = await self.call('api/v3/auth/user/recipes?size=1&page=1&filters[status][]=draft',
                                language=language)
        if not isinstance((check.get('data') or {}).get('recipes'), list):
            raise RemoteError('Could not verify your account. Sign in again.')
        async with self.client(language) as client:
            res = await client.post(BASE + '/wp-admin/admin-ajax.php', data={'action': 'load_recipe_post'},
                                    headers={'Referer': BASE + '/' + language.split('-')[0].lower() + '/create-recipe'})
        guide = self.response(res).get('guide') or {}
        result = {
            'complexity_levels': [{'id': int(x['id']), 'name': x['name']} for x in guide.get('level_options', [])],
            'categories': [{'id': int(x['id']), 'name': x['name']} for x in guide.get('category_options', [])],
            'serving_units': [x['unit_name'] for x in guide.get('serving_units', [])],
            'ingredient_units': [{'name': x['unit_name'], 'short_name': x.get('unit_short_name')} for x in guide.get('ingredient_units', [])]}
        if not all(result.values()) or not any(str(x.get('id')) == '13' for x in guide.get('device_options', [])):
            raise RemoteError(f'The {language} recipe options for Smart are unavailable.')
        return result

    async def get(self, recipe_id, language=LANG):
        result = await self.call(f'api/v3/auth/user/recipes/{int(recipe_id)}', language=language)
        recipe = (result.get('data') or {}).get('recipe')
        if not isinstance(recipe, dict) or str(recipe.get('id')) != str(recipe_id):
            raise RemoteError('This recipe was not found in the signed-in account.')
        return recipe

    async def upload(self, path, ai_generated, language=LANG):
        result = await self.call('api/v1/media/image/upload-url', 'POST',
                                 {'fileName': 'recipe.jpg', 'mimeType': 'image/jpeg'}, language=language)
        presign = result.get('data') or {}
        url, media_id = presign.get('url', ''), presign.get('mediaId')
        parsed = urlparse(url)
        if parsed.scheme != 'https' or not parsed.hostname or not (parsed.hostname == 'storage.googleapis.com' or parsed.hostname.endswith('.storage.googleapis.com')) or media_id is None:
            raise RemoteError('The image service returned an unrecognized upload address. Upload stopped.')
        # Signed upload has no account cookies. Never forward cookies to cloud storage.
        async with httpx.AsyncClient(timeout=45) as client:
            res = await client.put(url, content=Path(path).read_bytes(),
                                   headers={**(presign.get('extraHeaders') or {}), 'Content-Type': 'image/jpeg'})
        if res.status_code >= 300:
            raise RemoteError('The image could not be saved. No draft was created.')
        for _ in range(20):
            result = await self.call(f'api/v1/media?ids[]={media_id}', language=language)
            media = (result.get('data') or {}).get('media') or []
            if media and str(media[0].get('uploadStatus')) == '3':
                return {'portraitMediaId': None, 'landscapeMediaId': media_id,
                        'portraitIsAiGenerated': False, 'landscapeIsAiGenerated': ai_generated}
            await asyncio.sleep(1.5)
        raise RemoteError('The image is still processing. No draft was created. Try again later.')


def login_failure(stage, exc):
    """Useful startup diagnostics, without login URLs, cookies or response bodies."""
    labels = {'driver': 'The browser integration could not start',
              'browser': 'Could not open Chrome or Edge',
              'window': 'Could not open the sign-in window',
              'navigation': 'Could not load the Lidl sign-in page',
              'session': 'The sign-in window closed or became unavailable'}
    detail = type(exc).__name__
    if getattr(exc, 'winerror', None):
        detail += f', Windows error {exc.winerror}'
    # Startup errors occur before navigation/credentials and can identify missing
    # DLLs or executable paths. Never include full errors after navigation.
    if stage in ['driver', 'browser', 'window']:
        first = str(exc).splitlines()[0][:350] if str(exc) else ''
        if first:
            detail += ': ' + first
    hint = 'Check that the application and its dependencies are installed. See the README for browser pairing.'
    if stage == 'navigation':
        hint = 'Check your connection and open https://www.monsieur-cuisine.com in your regular browser.'
    return RemoteError(f'{labels.get(stage, "Sign-in was interrupted")} ({detail}). {hint}')


async def login(session, backend):
    try:
        import playwright
        driver = Path(playwright.__file__).parent / 'driver'
        required = [driver / 'node.exe', driver / 'package' / 'cli.js']
        if any(not p.is_file() for p in required):
            missing = ', '.join(p.name for p in required if not p.is_file())
            raise RemoteError(f'The browser integration is incomplete: missing {missing}. Reinstall the dependencies and consult the README.')
        return await _login(session, backend)
    except RemoteError:
        raise
    except Exception as exc:
        raise login_failure('driver', exc) from None


async def _login(session, backend):
    """The user types credentials only into Lidl's visible browser page."""
    async with async_playwright() as pw:
        browser = None
        failures = []
        for channel in ['chrome', 'msedge']:
            try:
                browser = await pw.chromium.launch(channel=channel, headless=False, timeout=15000)
                break
            except Exception as exc:
                failures.append(exc)
        if browser is None:
            raise login_failure('browser', failures[-1])
        stage = 'window'
        try:
            context = await browser.new_context(locale=LANG)
            page = await context.new_page()
            stage = 'navigation'
            await page.goto(BASE + '/en/require-login', wait_until='domcontentloaded', timeout=45000)
            stage = 'session'
            deadline = time.monotonic() + 600
            while time.monotonic() < deadline:
                if page.is_closed():
                    raise RemoteError('Sign-in was cancelled. Click Sign in to try again.')
                cookies = [c for c in await context.cookies() if cookie_domain(c['domain'])]
                if any(c['name'].startswith(('wordpress_logged_in_', 'lidl_sso_id_token')) for c in cookies):
                    session.save(cookies)
                    try:
                        return await backend.options()
                    except Exception as exc:
                        session.clear()
                        raise RemoteError('Browser sign-in succeeded, but the account connection could not be verified. ' + explain(exc)) from None
                await asyncio.sleep(1)
            raise RemoteError('Sign-in timed out after 10 minutes. Try again.')
        except RemoteError:
            raise
        except Exception as exc:
            raise login_failure(stage, exc) from None
        finally:
            try:
                await browser.close()
            except Exception:
                pass


def cover_image(root, title, supplied=None):
    """Decode only uploaded bytes, never accept an arbitrary local path from JSON."""
    ai_generated = False
    if supplied:
        if not isinstance(supplied, dict) or set(supplied) != {'data', 'ai_generated'} or type(supplied['ai_generated']) is not bool:
            raise InputError('Invalid image.')
        if not isinstance(supplied['data'], str) or len(supplied['data']) > 5600000:
            raise InputError('Use an image up to 4 MB.')
        try:
            raw = base64.b64decode(supplied['data'], validate=True)
            if len(raw) > 4 * 1024 * 1024:
                raise ValueError()
            with Image.open(io.BytesIO(raw)) as opened:
                if opened.format not in ['JPEG', 'PNG', 'WEBP'] or opened.width * opened.height > 20000000:
                    raise ValueError()
                img = ImageOps.exif_transpose(opened).convert('RGB')
                img.thumbnail((1600, 1200))
            ai_generated = supplied['ai_generated']
        except Exception:
            raise InputError('Use a valid JPG, PNG or WebP up to 4 MB and 20 megapixels.') from None
    else:
        img = Image.new('RGB', (1200, 800), '#123b32')
        draw = ImageDraw.Draw(img)
        font_path = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts/segoeui.ttf'
        font = ImageFont.truetype(str(font_path), 52) if font_path.exists() else ImageFont.load_default(size=48)
        small = ImageFont.truetype(str(font_path), 26) if font_path.exists() else ImageFont.load_default(size=26)
        draw.rounded_rectangle((70, 70, 1130, 730), radius=30, outline='#6cd9ac', width=3)
        draw.text((120, 120), 'MY RECIPE', font=small, fill='#6cd9ac')
        words, lines, line = title.split(), [], ''
        for word in words:
            candidate = (line + ' ' + word).strip()
            if draw.textlength(candidate, font=font) > 940 and line:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
        for i, line in enumerate(lines[:5]):
            draw.text((120, 240 + i * 65), line, font=font, fill='white')
        draw.text((120, 645), 'Recipe card', font=small, fill='#c5ded5')
    buffer = io.BytesIO()
    img.save(buffer, 'JPEG', quality=88)  # Deliberately drops EXIF/location metadata.
    content = buffer.getvalue()
    path = root / ('cover-' + hashlib.sha256(content).hexdigest() + '.jpg')
    path.write_bytes(content)
    return str(path), ai_generated


def make_payload(recipe, media):
    language = recipe.get('language') or LANG
    payload = {'status': 'draft', 'source': 'member', 'languageLocale': language, 'deviceTypeIds': [13],
               'title': recipe['title'], 'description': recipe.get('description', ''), 'allowSocialSharing': False,
               'complexityId': recipe['complexity_id'], 'categoryIds': recipe['category_ids'],
               'nutrients': _build_nutrients(*(recipe.get(k) for k in ['calories', 'protein', 'carbohydrate', 'fat'])),
               'thumbnail': media, 'detailsImage': media}
    payload['servingSizes'] = [{'isDefault': True, 'amount': recipe['servings_amount'], 'unit': recipe['servings_unit'],
                               'instruction': '', 'preparationTime': recipe['prep_time_minutes'],
                               'readyInTime': recipe['ready_time_minutes'],
                               'steps': _build_api_steps(recipe['steps'], language),
                               'ingredientGroups': _build_ingredient_groups(None, recipe['ingredient_groups'], language)}]
    return payload


def first_difference(expected, actual, path=''):
    """Identify the first unequal field without exposing recipe contents."""
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return path or 'recipe'
        for key, value in expected.items():
            field = f'{path}.{key}' if path else key
            if key not in actual:
                return field + ' (missing)'
            difference = first_difference(value, actual[key], field)
            if difference:
                return difference
        return None
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(expected) != len(actual):
            return path + ' (item count differs)'
        for index, (left, right) in enumerate(zip(expected, actual), 1):
            difference = first_difference(left, right, f'{path}[{index}]')
            if difference:
                return difference
        return None
    if type(expected) is bool:
        equal = type(actual) is bool and expected == actual
    elif expected is None:
        equal = actual is None
    else:
        equal = str(expected) == str(actual) or (
            type(expected) in (int, float) and type(actual) in (int, float) and expected == actual)
    return None if equal else path


def verify(recipe, payload):
    actual = _recipe_to_put_payload(recipe)
    expected = copy.deepcopy(payload)
    expected.pop('status')
    # Compare ingredients in their returned list order. The service can
    # renumber the redundant order field independently of that sequence.
    for serving in expected.get('servingSizes', []):
        for group in serving.get('ingredientGroups', []):
            for ingredient in group.get('ingredients', []):
                ingredient.pop('order', None)
    # Service ordering of metadata does not change semantics.
    for key in ['categoryIds', 'deviceTypeIds']:
        actual[key] = sorted(actual.get(key, []))
        expected[key] = sorted(expected.get(key, []))
    actual['nutrients'] = sorted(actual.get('nutrients', []), key=lambda x: x['name'])
    expected['nutrients'] = sorted(expected.get('nutrients', []), key=lambda x: x['name'])
    difference = first_difference(expected, actual)
    if difference:
        raise RemoteError(f'The saved recipe differs at {difference}. Publishing stopped. Check the existing draft on the website.')


STAGES = {'new': 'Prepared', 'uploading': 'Saving image', 'photo_ready': 'Image saved',
          'creating': 'Creating draft: outcome uncertain', 'created': 'Draft created', 'updating': 'Saving recipe',
          'saved': 'Content verified', 'publishing': 'Publishing privately', 'done': 'Saved privately'}


def public_job(job):
    language = (job.get('recipe') or {}).get('language') or LANG
    return {k: job.get(k) for k in ['digest', 'title', 'stage', 'recipe_id', 'error']} | {
        'stage_label': STAGES.get(job['stage'], job['stage']),
        'edit_url': BASE + '/' + language.split('-')[0].lower() + '/create-recipe?recipe_id=' + str(job['recipe_id']) if job.get('recipe_id') else None,
        'can_resume': job['stage'] not in ['creating', 'done']}


class Importer:
    def __init__(self, journal, backend, root):
        self.journal, self.backend, self.root = journal, backend, root

    async def start(self, account, parsed, choices, photo=None):
        # A different cover or review text must not bypass duplicate detection.
        existing = self.journal.get(account, parsed['digest'])
        if existing:
            return public_job(existing)
        language = parsed['document']['recipe'].get('language') or LANG
        options = await self.backend.options(language)  # Refresh on every new import, not only login.
        recipe = prepare(parsed, choices, options)
        path, ai = cover_image(self.root, recipe['title'], photo)
        job = {'digest': parsed['digest'], 'title': recipe['title'], 'stage': 'new', 'recipe_id': None,
               'recipe': recipe, 'photo_path': path, 'ai_generated': ai, 'error': None}
        self.journal.save(account, job['digest'], job)
        return await self.run(account, job)

    async def run(self, account, job):
        language = job['recipe'].get('language') or LANG
        def checkpoint(stage):
            job['stage'], job['error'] = stage, None
            self.journal.save(account, job['digest'], job)
        try:
            if job['stage'] == 'done':
                return public_job(job)
            if job['stage'] == 'creating':
                raise RemoteError('Draft creation may have succeeded. Check My recipes on the Monsieur Cuisine site before retrying.')
            if job['stage'] in ['new', 'uploading']:
                checkpoint('uploading')
                job['media'] = await self.backend.upload(job['photo_path'], job['ai_generated'], language=language)
                job['payload'] = make_payload(job['recipe'], job['media'])
                checkpoint('photo_ready')
            payload = job['payload']
            if job['stage'] == 'photo_ready':
                base = {k: v for k, v in payload.items() if k not in ['servingSizes', 'thumbnail', 'detailsImage']}
                checkpoint('creating')  # Must survive a crash/timeout before POST completes.
                result = await self.backend.call('api/v3/auth/user/recipes/', 'POST', base, language=language)
                recipe_id = ((result.get('data') or {}).get('recipe') or {}).get('id')
                if isinstance(recipe_id, bool) or not str(recipe_id).isdigit() or int(recipe_id) < 1:
                    raise RemoteError('No recipe ID was returned. Check My recipes before retrying.')
                job['recipe_id'] = int(recipe_id)
                checkpoint('created')  # Persist ID before any next request.
            current = await self.backend.get(job['recipe_id'], language=language)
            if current.get('status') == 'private-publish':
                verify(current, payload)
                checkpoint('done')
                return public_job(job)
            if current.get('status') != 'draft':
                raise RemoteError('The recipe is no longer a draft or private recipe. It was left as is.')
            if job['stage'] in ['created', 'updating']:
                # Resume is explicit; never write to an unrelated or published recipe.
                if current.get('title') != job['title']:
                    raise RemoteError('The title changed on the website. The import was stopped to preserve your edits.')
                checkpoint('updating')
                await self.backend.call(f"api/v3/auth/user/recipes/{job['recipe_id']}", 'PUT', payload,
                                        language=language)
                current = await self.backend.get(job['recipe_id'], language=language)
                verify(current, payload)
                checkpoint('saved')
            else:
                verify(current, payload)
            checkpoint('publishing')
            await self.backend.call(f"api/v3/auth/user/recipes/{job['recipe_id']}", 'PATCH',
                                    {'status': 'private-publish'}, language=language)
            current = await self.backend.get(job['recipe_id'], language=language)
            if current.get('status') != 'private-publish':
                raise RemoteError('Private publishing has not been confirmed. Check the existing recipe before resuming.')
            verify(current, payload)
            checkpoint('done')
        except Exception as exc:
            job['error'] = explain(exc)
            self.journal.save(account, job['digest'], job)
        return public_job(job)
