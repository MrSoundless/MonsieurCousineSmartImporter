"""Strict boundary between pasted, untrusted JSON and recipe-writing code."""
import copy
import hashlib
import json
import math
import re


class InputError(ValueError):
    pass


def fail(message):
    raise InputError(message)


def keys(obj, allowed, required, label):
    if not isinstance(obj, dict):
        fail(f'{label}: expected an object.')
    extra, missing = set(obj) - set(allowed), set(required) - set(obj)
    if extra:
        fail(f'{label}: unknown fields: {", ".join(sorted(extra))}.')
    if missing:
        fail(f'{label}: missing: {", ".join(sorted(missing))}.')


def string(value, label, maximum=5000, empty=False):
    if not isinstance(value, str) or len(value) > maximum or (not empty and not value.strip()):
        fail(f'{label}: enter text up to {maximum} characters.')
    if any(ord(c) < 32 and c not in '\n\r\t' for c in value):
        fail(f'{label}: invalid control characters.')
    # API recipe text can be rendered as HTML by the external service.
    if '<' in value or '>' in value:
        fail(f'{label}: use plain text without < or >.')


def number(value, label, low, high, integer=False):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        fail(f'{label}: expected a number from {low} to {high}.')
    if integer and type(value) is not int:
        fail(f'{label}: expected an integer.')


def array(value, label, low=0, high=100):
    if not isinstance(value, list) or not low <= len(value) <= high:
        fail(f'{label}: expected a list with {low} to {high} items.')


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail(f'Duplicate JSON field: {key}.')
        result[key] = value
    return result


PHOTO_DATA_LIMIT = 4 * ((4 * 1024 * 1024 + 2) // 3)
RECIPE_JSON_LIMIT = 256000
SINGLE_JSON_LIMIT = RECIPE_JSON_LIMIT + PHOTO_DATA_LIMIT
BATCH_JSON_LIMIT = 20 * SINGLE_JSON_LIMIT


def parse(text):
    if not isinstance(text, str) or len(text.encode('utf-8')) > SINGLE_JSON_LIMIT:
        fail('The recipe or attached photo is too large.')
    text = text.strip().lstrip('\ufeff')
    if text.startswith('```'):
        match = re.fullmatch(r'```(?:json)?\s*\n(.*?)\n```', text, re.S | re.I)
        if not match:
            fail('Copy only the complete JSON block for one recipe.')
        text = match[1]
    try:
        doc = json.loads(text, object_pairs_hook=_pairs,
                         parse_constant=lambda x: fail(f'Invalid number: {x}.'))
    except (json.JSONDecodeError, RecursionError) as exc:
        fail('Invalid JSON. Copy the full JSON block again.')
    keys(doc, ['schema_version', 'target_device', 'import_ready', 'recipe', 'review', 'photo'],
         ['schema_version', 'target_device', 'import_ready', 'recipe', 'review'], 'Export')
    photo = doc.pop('photo', None)
    if photo is not None:
        keys(photo, ['data', 'ai_generated'], ['data'], 'Foto')
        data = photo['data']
        if not isinstance(data, str) or not data or len(data) > PHOTO_DATA_LIMIT:
            fail('Photo: use Base64 from a JPG, PNG or WebP up to 4 MB.')
        if type(photo.get('ai_generated', False)) is not bool:
            fail('Photo: ai_generated must be true or false.')
        photo = {'data': data, 'ai_generated': photo.get('ai_generated', False)}
    if len(json.dumps(doc, ensure_ascii=False, separators=(',', ':')).encode('utf-8')) > RECIPE_JSON_LIMIT:
        fail('Recipe data must be at most 256 kB per recipe, excluding the photo.')
    if doc['schema_version'] != 'mc-smart-recipe/1.0' or doc['target_device'] != 'MC3.0':
        fail('This version supports mc-smart-recipe/1.0 for the Smart (MC3.0).')
    if type(doc['import_ready']) is not bool:
        fail('import_ready must be true or false. The importer always validates the recipe.')
    recipe = doc['recipe']
    required = ['title', 'servings_amount', 'servings_unit', 'prep_time_minutes',
                'ready_time_minutes', 'ingredient_groups', 'steps']
    keys(recipe, required + ['language', 'description', 'calories', 'protein', 'carbohydrate', 'fat'],
         required, 'Recipe')
    string(recipe['title'], 'Title', 120)
    string(recipe.get('description', ''), 'Description', 5000, True)
    language = recipe.get('language') or 'en-US'
    string(language, 'Language', 35)
    recipe['language'] = language
    number(recipe['servings_amount'], 'Servings', 0.1, 100)
    string(recipe['servings_unit'], 'Serving unit', 50)
    for key in ['prep_time_minutes', 'ready_time_minutes']:
        number(recipe[key], key, 1, 10080, True)
    if recipe['ready_time_minutes'] < recipe['prep_time_minutes']:
        fail('Total time must be at least as long as preparation time.')
    for key in ['calories', 'protein', 'carbohydrate', 'fat']:
        if key in recipe:
            number(recipe[key], key, 0, 100000, True)
    array(recipe['ingredient_groups'], 'Ingredient groups', 1, 20)
    for gi, group in enumerate(recipe['ingredient_groups'], 1):
        keys(group, ['name', 'ingredients'], ['name', 'ingredients'], f'Group {gi}')
        string(group['name'], f'Group {gi}: name', 120)
        array(group['ingredients'], f'Group {gi}: ingredients', 1, 100)
        for ingredient in group['ingredients']:
            keys(ingredient, ['name', 'amount', 'unit', 'optional'], ['name', 'amount', 'unit'], 'Ingredient')
            string(ingredient['name'], 'Ingredient name', 200)
            string(ingredient['amount'], 'Amount', 50)
            if ingredient['amount'] == 'naar smaak':
                ingredient['amount'] = 'to taste'
            if not re.fullmatch(r'(?:\d+(?:\.\d+)?|to taste)', ingredient['amount']):
                fail('Amounts must be positive decimals written as strings, such as "0.5", or "to taste".')
            if ingredient['amount'] != 'to taste' and float(ingredient['amount']) <= 0:
                fail('An amount must be greater than zero.')
            string(ingredient['unit'], 'Unit', 50, True)
            if 'optional' in ingredient and type(ingredient['optional']) is not bool:
                fail('optional must be true or false.')
    array(recipe['steps'], 'Steps', 1, 100)
    timed = {'rice_cooking': 2400, 'kneading': 120, 'kneading_solid_dough': 120,
             'kneading_soft_dough': 120, 'kneading_liquid_dough': 120,
             'food_processor': 120, 'puree': 120, 'smoothie': 120, 'turbo': 20}
    thermal = {'sous_vide': (40, 85, 43200), 'slow_cooking': (37, 95, 28800),
               'fermentation': (37, 65, 43200)}
    heated = False
    for index, step in enumerate(recipe['steps'], 1):
        label = f'Step {index}'
        program = step.get('program') if isinstance(step, dict) else None
        params = {'customized': ['time_seconds', 'temperature_celsius', 'speed', 'reverse'],
                  'steaming': ['time_seconds'], 'roasting': ['temperature_celsius', 'time_seconds'],
                  **dict.fromkeys(timed, ['time_seconds']),
                  **dict.fromkeys(thermal, ['temperature_celsius', 'time_seconds']),
                  'scale': ['weight_grams'], 'cooking_eggs': ['egg_size', 'egg_texture'],
                  'precleaning': ['cleaning_duration'], 'ramp': ['ramp_steps']}
        if program is not None and (not isinstance(program, str) or program not in params):
            fail(f'{label}: unknown program. Choose a program from the Smart catalog.')
        fields = ['title', 'text'] + (['program'] + params[program] if program else [])
        keys(step, fields, fields, label)
        string(step['title'], label + ': title', 120)
        string(step['text'], label + ': text')
        if not program:
            continue
        if heated and program in {'food_processor', 'puree', 'smoothie', 'turbo', 'ramp',
                                  'kneading', 'kneading_solid_dough', 'kneading_soft_dough', 'kneading_liquid_dough'}:
            fail(f'{label}: this program is blocked after heating.')
        if program in timed:
            number(step['time_seconds'], label + ': seconds', 1, timed[program], True)
            heated = heated or program == 'rice_cooking'
            continue
        if program in thermal:
            low, high, limit = thermal[program]
            number(step['time_seconds'], label + ': seconds', 60, limit, True)
            number(step['temperature_celsius'], label + ': temperature', low, high, True)
            heated = True
            continue
        if program == 'scale':
            number(step['weight_grams'], label + ': gram', 1, 5000, True)
            continue
        if program == 'cooking_eggs':
            if step['egg_size'] not in ('small', 'medium', 'large') or step['egg_texture'] not in ('soft', 'waxy_soft', 'hard'):
                fail(f'{label}: choose a valid egg size and doneness.')
            heated = True
            continue
        if program == 'precleaning':
            if step['cleaning_duration'] not in ('short', 'long'):
                fail(f'{label}: choose short or long for precleaning.')
            heated = True
            continue
        if program == 'ramp':
            array(step['ramp_steps'], label + ': ramp stages', 2, 10)
            for level in step['ramp_steps']:
                keys(level, ['speed', 'time_seconds'], ['speed', 'time_seconds'], label)
                number(level['speed'], label + ': speed', 1, 10, True)
                number(level['time_seconds'], label + ': seconds', 1, 120, True)
            if sum(level['time_seconds'] for level in step['ramp_steps']) > 120:
                fail(f'{label}: ramp programs may last up to 120 seconds in this importer.')
            continue
        limit = {'customized': 5940, 'steaming': 3600, 'roasting': 840}[program]
        number(step['time_seconds'], label + ': seconds', 1, limit, True)
        temp = step.get('temperature_celsius', 120)
        if program != 'steaming' and (type(temp) is not int or temp not in [0, 37, *range(40, 131, 5)]):
            fail(f'{label}: temperature must be 0, 37 or 40–130 °C in increments of 5.')
        if temp > 0:
            heated = True
        if program == 'customized':
            number(step['speed'], label + ': speed', 0, 10, True)
            if type(step['reverse']) is not bool:
                fail(f'{label}: reverse must be true or false.')
            if step['reverse'] and not 1 <= step['speed'] <= 3:
                fail(f'{label}: reverse rotation requires speed 1–3.')
            if heated and step['speed'] > 3:
                fail(f'{label}: high speed during or after heating is blocked because the importer cannot verify cooling.')
    review = doc['review']
    keys(review, ['preferences_applied', 'assumptions', 'nutrition_basis', 'safety_notes', 'unresolved'],
         ['preferences_applied', 'assumptions', 'nutrition_basis', 'safety_notes', 'unresolved'], 'Review')
    for key in ['preferences_applied', 'assumptions', 'safety_notes', 'unresolved']:
        array(review[key], key, 0, 50)
        for value in review[key]:
            string(value, key, 2000)
    if review['nutrition_basis'] not in ['not_estimated', 'estimated_per_serving']:
        fail('Invalid nutrition basis.')
    if any(key in recipe for key in ['calories', 'protein', 'carbohydrate', 'fat']) and review['nutrition_basis'] != 'estimated_per_serving':
        fail('Use estimated_per_serving when providing nutrition values.')
    # Exact legacy technical reminder is resolved by live option matching below.
    importer_reminders = {
        'eenheden, locale en actuele importercompatibiliteit controleren',
        'categorie en moeilijkheid selecteren in de importer',
        'categorie en moeilijkheidsgraad selecteren in de importer',
    }
    blocking = [x for x in review['unresolved']
                if ' '.join(x.casefold().split()).rstrip('.') not in importer_reminders]
    return {'document': doc, 'blocking': blocking, 'photo': photo,
            'digest': hashlib.sha256(json.dumps(recipe, sort_keys=True, ensure_ascii=False).encode()).hexdigest()}


def recipe_text(value):
    return re.sub(r'[ \t]*&[ \t]*', ' and ', value).strip()


def prepare(parsed, choices, options):
    if parsed['blocking']:
        fail('Resolve these open recipe issues first: ' + '; '.join(parsed['blocking']))
    keys(choices, ['complexity_id', 'category_id', 'servings_unit', 'unit_map', 'checked'],
         ['complexity_id', 'category_id', 'servings_unit', 'unit_map', 'checked'], 'Settings')
    if choices['checked'] is not True:
        fail('Review the recipe, quantities and accessories, and verify your account.')
    recipe = copy.deepcopy(parsed['document']['recipe'])
    for field in ('title', 'description'):
        if field in recipe:
            recipe[field] = recipe_text(recipe[field])
    for step in recipe['steps']:
        for field in ('title', 'text'):
            step[field] = recipe_text(step[field])
    for choice, collection in [('complexity_id', 'complexity_levels'), ('category_id', 'categories')]:
        number(choices[choice], choice, 1, 10**12, True)
        valid = {str(item['id']) for item in options[collection]}
        if str(choices[choice]) not in valid:
            fail('Choose a current category and difficulty from the list.')
    if choices['servings_unit'] not in options['serving_units']:
        fail('Choose a valid serving unit.')
    aliases = ({'ml', 'milliliter', 'milliliters'}, {'st', 'st.', 'stuk', 'stuks'})
    used = {item['unit'] for group in recipe['ingredient_groups'] for item in group['ingredients']}
    matches = {}
    for unit in used:
        source = unit.strip().casefold()
        equivalents = next((group for group in aliases if source in group), {source})
        matches[unit] = {
            item['name'] for item in options['ingredient_units']
            if any(isinstance(label, str) and label.strip().casefold() in equivalents
                   for label in (item['name'], item.get('short_name')))
        }
    ambiguous = {unit for unit in used if len(matches[unit]) > 1}
    keys(choices['unit_map'], used, ambiguous, 'Units')
    mapping = {}
    for unit, names in matches.items():
        if names and unit in choices['unit_map'] and choices['unit_map'][unit] not in names:
            fail(f'Choose an equivalent unit for {unit or "no unit"}.')
        if len(names) == 1:
            mapping[unit] = next(iter(names))
        elif names:
            selected = choices['unit_map'][unit]
            if selected not in names:
                fail(f'Choose an equivalent unit for {unit or "no unit"}.')
            mapping[unit] = selected
    measure = []
    only_ml = True
    for group in recipe['ingredient_groups']:
        group['name'] = recipe_text(group['name'])
        for ingredient in group['ingredients']:
            ingredient['name'] = recipe_text(ingredient['name'])
            unit = ingredient['unit']
            if unit in mapping:
                ingredient['unit'] = mapping[unit]
                continue
            only_ml = only_ml and unit.strip().casefold() in aliases[0]
            amount = ingredient['amount']
            quantity = recipe_text(' '.join(filter(None, (amount, unit)))) if amount != 'to taste' else amount
            optional = ' (optional)' if ingredient.get('optional') else ''
            measure.append(f"{group['name']}: {quantity} {ingredient['name']}{optional}")
            ingredient['amount'] = ''
            ingredient['unit'] = ''
    if measure:
        recipe['steps'].insert(0, {
            'title': 'Measure liquids' if only_ml else 'Prepare ingredients',
            'text': 'Measure or count these quantities manually. Add the ingredients at the appropriate cooking step.\n' + '\n'.join(measure),
        })
    recipe['servings_unit'] = choices['servings_unit']
    recipe['complexity_id'] = choices['complexity_id']
    recipe['category_ids'] = [choices['category_id']]
    return recipe
