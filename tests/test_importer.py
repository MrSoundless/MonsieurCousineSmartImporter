import asyncio
import copy
import json
from pathlib import Path
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
import httpx

from validation import InputError, parse, prepare
from service import Importer, RemoteError, Backend, cover_image, cookie_domain, make_payload, verify
from storage import Journal, Session
from server import App, make_handler


def document():
    return {'schema_version':'mc-smart-recipe/1.0','target_device':'MC3.0','import_ready':False,
            'recipe':{'title':'Komkommersalade','description':'Frisse salade','language':'en-US',
                      'servings_amount':2,'servings_unit':'porties','prep_time_minutes':5,'ready_time_minutes':5,
                      'ingredient_groups':[{'name':'Salade','ingredients':[{'name':'Komkommer','amount':'200','unit':'g'}]}],
                      'steps':[{'title':'Hakken','text':'Doe komkommer in de kom en sluit het deksel met maatbeker.',
                                'program':'customized','time_seconds':5,'temperature_celsius':0,'speed':5,'reverse':False},
                               {'title':'Serveren','text':'Laat de messen stoppen en verdeel over twee kommen.'}]},
            'review':{'preferences_applied':[],'assumptions':[],'nutrition_basis':'not_estimated','safety_notes':[],
                      'unresolved':['Eenheden, locale en actuele importercompatibiliteit controleren.']}}


OPTIONS = {'complexity_levels':[{'id':1,'name':'Makkelijk'}], 'categories':[{'id':2,'name':'Salade'}],
           'serving_units':['Servings'], 'ingredient_units':[{'name':'Gram','short_name':'g'}]}
CHOICES = {'complexity_id':1,'category_id':2,'servings_unit':'Servings','unit_map':{'g':'Gram'},'checked':True}


def stored(payload, recipe_id=42):
    result = copy.deepcopy(payload)
    result['id'] = recipe_id
    result['deviceTypes'] = [{'id':x} for x in result.pop('deviceTypeIds')]
    result['complexity'] = {'id': result.pop('complexityId')}
    result['categories'] = [{'id':x} for x in result.pop('categoryIds')]
    for key in ['thumbnail','detailsImage']:
        value = result[key]
        result[key] = {'landscapeMedia':{'id':value['landscapeMediaId'],'isAiGenerated':value['landscapeIsAiGenerated']}, 'portraitMedia':None}
    return result


class FakeBackend:
    def __init__(self):
        self.calls, self.current, self.problem, self.option_language = [], None, None, None
    async def options(self, language='en-US'):
        self.option_language = language
        return OPTIONS
    async def upload(self, path, ai, language='en-US'):
        return {'landscapeMediaId':8,'portraitMediaId':None,'landscapeIsAiGenerated':ai,'portraitIsAiGenerated':False}
    async def call(self, endpoint, method='GET', payload=None, language='en-US'):
        self.calls.append((method,copy.deepcopy(payload)))
        if method=='POST':
            self.current = {'id':42, 'status':'draft','title':payload['title']}
            if self.problem=='post_timeout':
                raise httpx.ReadTimeout('no response')
            return {'code':0,'data':{'recipe':{'id':42}}}
        if method=='PUT':
            if self.problem=='put_timeout':
                self.problem=None
                raise httpx.ReadTimeout('no response')
            self.current = stored(payload)
            if self.problem=='changed_speed':
                self.current['servingSizes'][0]['steps'][0]['mode']['deviceSettings'][0]['speed']=10
            if self.problem=='business_error':
                raise RemoteError('Test business rejection')
            return {'code':0}
        if method=='PATCH':
            self.current['status']=payload['status']
            if self.problem=='patch_timeout':
                self.problem=None
                raise httpx.ReadTimeout('no response')
            return {'code':0}
        raise AssertionError(method)
    async def get(self, recipe_id, language='en-US'):
        return copy.deepcopy(self.current)


class ValidationTests(unittest.TestCase):
    def test_legacy_dutch_export_preserves_language_and_title(self):
        source = document()
        recipe = source['recipe']
        recipe.update(language='nl-NL', title='Komkommersalade')
        recipe['ingredient_groups'][0]['ingredients'][0]['amount'] = '1'
        parsed = parse(json.dumps(source))
        recipe = parsed['document']['recipe']
        self.assertEqual(recipe['language'], 'nl-NL')
        self.assertEqual(recipe['title'], 'Komkommersalade')
        self.assertEqual(recipe['ingredient_groups'][0]['ingredients'][0]['amount'], '1')
        payload = make_payload(prepare(parsed, CHOICES, OPTIONS), None)
        self.assertEqual(payload['languageLocale'], 'nl-NL')

    def test_other_language_is_preserved_and_missing_language_falls_back(self):
        source = document()
        source['recipe']['language'] = 'fr-FR'
        self.assertEqual(parse(json.dumps(source))['document']['recipe']['language'], 'fr-FR')
        source['recipe'].pop('language')
        self.assertEqual(parse(json.dumps(source))['document']['recipe']['language'], 'en-US')

    def test_rice_program_builds_and_keeps_heat_guard(self):
        doc = document()
        step = {'title':'Rijst koken','text':'Kies het rijstprogramma.',
                'program':'rice_cooking','time_seconds':1800}
        doc['recipe']['steps'] = [step]
        prepared = prepare(parse(json.dumps(doc)), CHOICES, OPTIONS)
        payload = make_payload(prepared, None)
        mode = payload['servingSizes'][0]['steps'][0]['mode']
        self.assertEqual(mode['type'], 'rice_cooking')
        self.assertEqual(mode['deviceSettings'][0]['time'], 1800)
        doc['recipe']['steps'].append({'title':'Mixen','text':'Mix.', 'program':'turbo','time_seconds':5})
        with self.assertRaises(InputError):
            parse(json.dumps(doc))

    def test_readback_ignores_ingredient_renumbering_only(self):
        parsed = parse(json.dumps(document()))
        recipe = prepare(parsed, CHOICES, OPTIONS)
        recipe['ingredient_groups'][0]['ingredients'].append({'name':'Zout','amount':'1','unit':'Gram'})
        media = {'portraitMediaId':None, 'landscapeMediaId':8, 'portraitIsAiGenerated':False, 'landscapeIsAiGenerated':False}
        payload = make_payload(recipe, media)
        actual = stored(payload)
        ingredients = actual['servingSizes'][0]['ingredientGroups'][0]['ingredients']
        for index, ingredient in enumerate(ingredients, 1):
            ingredient['order'] = index
        verify(actual, payload)
        ingredients.reverse()
        with self.assertRaises(RemoteError):
            verify(actual, payload)

    def parsed(self, doc=None): return parse(json.dumps(doc or document()))
    def test_valid_and_fenced(self):
        raw=json.dumps(document())
        self.assertEqual(parse('```json\n'+raw+'\n```')['digest'],parse(raw)['digest'])
    def test_duplicate_keys_and_nan_rejected(self):
        for raw in ['{"recipe":1,"recipe":2}','{"x":NaN}']:
            with self.assertRaises(InputError):parse(raw)
    def test_unknown_and_local_path_rejected(self):
        for key in ['image_path','category_ids','__proto__']:
            doc=document();doc['recipe'][key]='C:/private'
            with self.assertRaises(InputError):self.parsed(doc)
    def test_program_boundary_and_manual_settings(self):
        for changes in [{'program':'turbo'},{'time_seconds':5.5},{'reverse':'false'},{'temperature_celsius':131},{'speed':True}]:
            doc=document();doc['recipe']['steps'][0].update(changes)
            with self.assertRaises(InputError):self.parsed(doc)
        doc=document();doc['recipe']['steps'][1]['speed']=1
        with self.assertRaises(InputError):self.parsed(doc)
    def test_hot_then_heating_off_is_not_cool(self):
        doc=document(); first=doc['recipe']['steps'][0];first.update(temperature_celsius=100,speed=1)
        doc['recipe']['steps'].append({**first,'temperature_celsius':0,'speed':5})
        with self.assertRaises(InputError):self.parsed(doc)
    def test_reverse_limit(self):
        doc=document();doc['recipe']['steps'][0]['reverse']=True
        with self.assertRaises(InputError):self.parsed(doc)
    def test_html_rejected(self):
        doc=document();doc['recipe']['title']='<img src=x onerror=alert(1)>'
        with self.assertRaises(InputError):self.parsed(doc)
    def test_unresolved_safety_blocks(self):
        doc=document();doc['review']['unresolved']=['Onbekende veilige snelheid']
        with self.assertRaises(InputError):prepare(self.parsed(doc),CHOICES,OPTIONS)
    def test_mapping_no_mutation(self):
        parsed=self.parsed();result=prepare(parsed,CHOICES,OPTIONS)
        self.assertEqual(result['ingredient_groups'][0]['ingredients'][0]['unit'],'Gram')
        self.assertEqual(parsed['document']['recipe']['ingredient_groups'][0]['ingredients'][0]['unit'],'g')
        self.assertNotIn('review',result)
    def test_invalid_options_and_confirmation(self):
        for update in [{'checked':False},{'category_id':999},{'servings_unit':'unknown'},{'unit_map':{'g':'kg'}}]:
            with self.assertRaises(InputError):prepare(self.parsed(),CHOICES|update,OPTIONS)
    def test_nutrition_basis(self):
        doc=document();doc['recipe']['calories']=100
        with self.assertRaises(InputError):self.parsed(doc)
    def test_cookie_domain_boundary(self):
        self.assertTrue(cookie_domain('.monsieur-cuisine.com'))
        self.assertFalse(cookie_domain('evilmonsieur-cuisine.com'))
    def test_business_failure_on_http_200(self):
        with self.assertRaises(RemoteError): Backend.response(httpx.Response(200,json={'code':40004,'message':'secret'}))


class TransactionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.backend=FakeBackend();self.journal=Journal(self.root)
        self.importer=Importer(self.journal,self.backend,self.root);self.parsed=parse(json.dumps(document()))
    async def asyncTearDown(self):self.temp.cleanup()
    async def start(self):return await self.importer.start('account-a',self.parsed,CHOICES)
    async def resume(self):return await self.importer.run('account-a',self.journal.get('account-a',self.parsed['digest']))
    async def test_import_fetches_options_for_recipe_language(self):
        self.parsed['document']['recipe']['language'] = 'nl-NL'
        await self.start()
        self.assertEqual(self.backend.option_language, 'nl-NL')
    async def test_complete_private_readback_and_dedupe(self):
        result=await self.start();self.assertEqual(result['stage'],'done')
        self.assertEqual([x[0] for x in self.backend.calls],['POST','PUT','PATCH'])
        self.assertEqual(self.backend.calls[-1][1],{'status':'private-publish'})
        self.assertEqual(self.backend.calls[1][1]['servingSizes'][0]['steps'][0]['mode']['deviceSettings'][0]['time'],5)
        self.assertTrue(self.backend.calls[1][1]['servingSizes'][0]['steps'][0]['mode']['deviceSettings'][0]['clockwise'])
        await self.start();await self.resume();self.assertEqual(len(self.backend.calls),3)
    async def test_post_timeout_never_recreates_even_after_restart(self):
        self.backend.problem='post_timeout';result=await self.start();self.assertEqual(result['stage'],'creating')
        self.importer=Importer(Journal(self.root),self.backend,self.root)
        await self.start();await self.resume();self.assertEqual(len(self.backend.calls),1)
    async def test_put_timeout_resumes_known_id(self):
        self.backend.problem='put_timeout';result=await self.start()
        self.assertEqual(result['recipe_id'],42);self.assertEqual(result['stage'],'updating')
        result=await self.resume();self.assertEqual(result['stage'],'done')
        self.assertEqual(sum(m=='POST' for m,p in self.backend.calls),1)
    async def test_publish_timeout_reads_before_retry(self):
        self.backend.problem='patch_timeout';result=await self.start();self.assertEqual(result['stage'],'publishing')
        result=await self.resume();self.assertEqual(result['stage'],'done')
        self.assertEqual(sum(m=='PATCH' for m,p in self.backend.calls),1)
    async def test_readback_difference_blocks_publication(self):
        self.backend.problem='changed_speed';result=await self.start()
        self.assertIsNotNone(result['error']);self.assertFalse(any(m=='PATCH' for m,p in self.backend.calls))
    async def test_changed_title_stops_resume(self):
        self.backend.problem='put_timeout';await self.start();self.backend.current['title']='Ander recept'
        result=await self.resume();self.assertIn('title',result['error']);self.assertEqual(len(self.backend.calls),2)
    async def test_other_account_does_not_get_history(self):
        await self.start();self.assertEqual(self.journal.recent('account-b'),[])
    async def test_forget_allows_retry_and_keeps_other_accounts_separate(self):
        self.backend.problem = 'post_timeout'
        await self.start()
        digest = self.parsed['digest']
        self.journal.forget('account-b', digest)
        self.assertIsNotNone(self.journal.get('account-a', digest))
        self.journal.forget('account-a', digest)
        self.backend.problem = None
        self.assertEqual((await self.start())['stage'], 'done')
    async def test_unknown_before_post_no_job(self):
        with self.assertRaises(InputError):await self.importer.start('account-a',self.parsed,CHOICES|{'category_id':999})
        self.assertEqual(self.backend.calls,[]);self.assertEqual(self.journal.recent('account-a'),[])


class LocalSecurityTests(unittest.TestCase):
    def test_double_click_rejected_while_worker_active(self):
        with tempfile.TemporaryDirectory() as tmp:
            app=App(Path(tmp));started=threading.Event();release=threading.Event();finished=threading.Event()
            async def waiting():
                started.set()
                await asyncio.to_thread(release.wait, 2)
                finished.set()
            app.background('test',waiting);self.assertTrue(started.wait(2))
            try:
                with self.assertRaises(InputError):app.background('duplicate',waiting)
            finally:
                release.set();self.assertTrue(finished.wait(2))
    def test_ai_cover_metadata_roundtrip(self):
        r=prepare(parse(json.dumps(document())),CHOICES,OPTIONS)
        p=make_payload(r,{'portraitMediaId':None,'landscapeMediaId':8,'portraitIsAiGenerated':False,'landscapeIsAiGenerated':True})
        verify(stored(p),p)
    def test_session_encryption_and_logout(self):
        with tempfile.TemporaryDirectory() as tmp:
            session=Session(Path(tmp));cookies=[{'name':'wordpress_logged_in_test','value':'person|secret','domain':'.monsieur-cuisine.com'}]
            session.save(cookies);self.assertNotIn(b'secret',session.path.read_bytes())
            self.assertEqual(session.load()['cookies'],cookies);session.clear();self.assertIsNone(session.load())
    def test_photo_rejects_bad_bytes_and_card_is_jpeg(self):
        with tempfile.TemporaryDirectory() as tmp:
            path,ai=cover_image(Path(tmp),'Mijn recept')
            self.assertEqual(Path(path).read_bytes()[:2],b'\xff\xd8');self.assertFalse(ai)
            with self.assertRaises(InputError):cover_image(Path(tmp),'x',{'data':'../secret','ai_generated':False})
    def test_http_origin_token_and_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            app=App(Path(tmp));server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(app))
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f'http://127.0.0.1:{server.server_port}'
            try:
                with httpx.Client(base_url=base) as client:
                    res=client.get('/');self.assertEqual(res.status_code,200);self.assertIn('frame-ancestors',res.headers['content-security-policy'])
                    self.assertEqual(client.get('/api/status').status_code,403)
                    self.assertEqual(client.get('/',headers={'Host':'evil.test'}).status_code,403)
                    headers={'X-Importer-Token':app.token,'Origin':base}
                    res=client.post('/api/preview',headers=headers,json={'json':json.dumps(document())});self.assertEqual(res.status_code,200)
                    array_json = json.dumps([document(), document()])
                    for supplied in (array_json, '```json\n' + array_json + '\n```'):
                        res = client.post('/api/preview', headers=headers, json={'json': supplied})
                        self.assertEqual(res.status_code, 200)
                        self.assertEqual(len(res.json()['rows']), 2)
                    self.assertEqual(client.post('/api/preview',headers=headers|{'Origin':'https://evil.test'},json={}).status_code,403)
                    self.assertEqual(client.get('/api/status',headers=headers).status_code,200)
                    result = client.post('/api/interface-language', headers=headers, json={'language': 'nl'})
                    self.assertEqual(result.status_code, 200)
                    self.assertEqual(App(Path(tmp)).language_file.read_text(encoding='ascii'), 'nl')
                    self.assertIn('name="interface-language" content="nl"', client.get('/').text)
                    self.assertEqual(client.get('/../storage.py').status_code,404)
            finally:
                server.shutdown();server.server_close();thread.join()


if __name__=='__main__':unittest.main()
