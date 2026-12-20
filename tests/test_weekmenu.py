import json
import unittest
from unittest.mock import AsyncMock

from test_importer import document
from weekmenu import parse_batch, shopping_list, import_batch
from validation import prepare
from test_importer import OPTIONS, CHOICES


class WeekmenuTests(unittest.IsolatedAsyncioTestCase):
    async def test_embedded_photo_routes_to_its_recipe_and_can_be_replaced(self):
        source = document()
        source['photo'] = {'data': 'YWJj'}
        rows = parse_batch(json.dumps([source, document()]))
        embedded = {'data': 'YWJj', 'ai_generated': False}
        self.assertEqual(rows[0]['parsed']['photo'], embedded)
        self.assertNotIn('photo', rows[0]['parsed']['document'])
        self.assertEqual(rows[0]['parsed']['digest'], rows[1]['parsed']['digest'])
        importer = AsyncMock()
        importer.start.return_value = {'stage': 'done'}
        await import_batch(importer, 'account', rows, {0: {}, 1: {}}, lambda *event: None)
        self.assertEqual([call.args[3] for call in importer.start.await_args_list], [embedded, None])
        replacement = {'data': 'ZGVm', 'ai_generated': True}
        await import_batch(importer, 'account', rows, {0: {}},
                           lambda *event: None, photos={'0': replacement})
        self.assertEqual(importer.start.await_args.args[3], replacement)

    async def test_batch_passes_only_the_photo_for_each_recipe(self):
        rows = parse_batch(json.dumps([document(), document(), document()]))
        importer = AsyncMock()
        importer.start.return_value = {'stage': 'done'}
        photo = {'data': 'example', 'ai_generated': True}
        await import_batch(importer, 'account', rows, {0: {}, 2: {}},
                           lambda *event: None, photos={'2': photo})
        calls = importer.start.await_args_list
        self.assertEqual(len(calls), 2)
        self.assertIsNone(calls[0].args[3])
        self.assertEqual(calls[1].args[3], photo)

    def test_ampersands_removed_from_prepared_recipe_text(self):
        source = document()
        recipe = source['recipe']
        recipe['title'] = 'Ei & kaas'
        recipe['description'] = 'Snel & eenvoudig'
        recipe['ingredient_groups'][0]['name'] = 'Dressing & salade'
        recipe['ingredient_groups'][0]['ingredients'][0]['name'] = 'Peper&zout'
        recipe['steps'][0]['title'] = 'Snijden & mengen'
        recipe['steps'][0]['text'] = 'Voeg peper & zout toe.'
        row = parse_batch(json.dumps([source]))[0]
        prepared = prepare(row['parsed'], CHOICES, OPTIONS)
        self.assertEqual(prepared['title'], 'Ei and kaas')
        self.assertNotIn('&', json.dumps(prepared))
        self.assertEqual(source['recipe']['title'], 'Ei & kaas')

    def test_unknown_units_become_manual_preparation(self):
        source = document()
        source['recipe']['ingredient_groups'][0]['ingredients'] += [
            {'name': 'Ei', 'amount': '2', 'unit': 'st'},
            {'name': 'Peterselie', 'amount': '1', 'unit': 'bosje'},
        ]
        rows = parse_batch(json.dumps([source]))
        recipe = prepare(rows[0]['parsed'], CHOICES, OPTIONS)
        self.assertEqual(recipe['steps'][0]['title'], 'Prepare ingredients')
        self.assertIn('2 st Ei', recipe['steps'][0]['text'])
        self.assertIn('1 bosje Peterselie', recipe['steps'][0]['text'])
        self.assertEqual(recipe['steps'][1:], source['recipe']['steps'])
        self.assertEqual(shopping_list(rows), ['200 g Komkommer', '2 st Ei', '1 bosje Peterselie'])

    def test_import_metadata_reminder_does_not_hide_choices(self):
        source = document()
        source['review']['unresolved'] = ['Categorie en moeilijkheid selecteren in de importer.']
        row = parse_batch(json.dumps([source]))[0]
        self.assertEqual(row['parsed']['blocking'], [])
        self.assertEqual(prepare(row['parsed'], CHOICES, OPTIONS)['category_ids'], [2])
        source['review']['unresolved'].append('Pastasoort en kooktijd bevestigen')
        row = parse_batch(json.dumps([source]))[0]
        self.assertEqual(row['parsed']['blocking'], ['Pastasoort en kooktijd bevestigen'])

    def test_ml_fallback_preserves_shopping_and_existing_steps(self):
        source = document()
        source['recipe']['ingredient_groups'][0]['ingredients'] = [
            {'name': 'Water', 'amount': '250', 'unit': 'ml'}
        ]
        rows = parse_batch(json.dumps([source]))
        choices = CHOICES | {'unit_map': {}}
        recipe = prepare(rows[0]['parsed'], choices, OPTIONS)
        self.assertIn('250 ml Water', recipe['steps'][0]['text'])
        self.assertEqual(recipe['steps'][1:], source['recipe']['steps'])
        self.assertEqual(shopping_list(rows), ['250 ml Water'])
        self.assertEqual(recipe['ingredient_groups'][0]['ingredients'][0]['unit'], '')
        with_ml = OPTIONS | {'ingredient_units': [{'name': 'Milliliter', 'short_name': None}]}
        recipe = prepare(rows[0]['parsed'], choices, with_ml)
        self.assertEqual(recipe['steps'], source['recipe']['steps'])
        self.assertEqual(recipe['ingredient_groups'][0]['ingredients'][0]['unit'], 'Milliliter')

    async def test_invalid_item_and_remote_failure_do_not_stop_batch(self):
        first = document()
        first['import_options'] = {'date': '2026-12-07', 'category': 'Salade'}
        last = document()
        last['recipe']['title'] = 'Tweede salade'
        rows = parse_batch(json.dumps([first, None, last]))
        self.assertIn('error', rows[1])
        self.assertEqual(rows[0]['suggestions']['category'], 'Salade')
        self.assertNotIn('import_options', rows[0]['parsed']['document'])
        self.assertEqual(shopping_list(rows), ['400 g Komkommer'])
        importer = AsyncMock()
        importer.start.side_effect = [RuntimeError('test'), {'stage': 'done'}]
        progress = []
        await import_batch(importer, 'account', rows, {0: {}, 2: {}}, lambda *event: progress.append(event))
        self.assertEqual([(i, status) for i, status, _ in progress],
                         [(0, 'In progress'), (0, 'Failed'), (2, 'In progress'), (2, 'Saved privately')])
