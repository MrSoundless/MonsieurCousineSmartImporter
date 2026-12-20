import json
import re
from decimal import Decimal

from validation import BATCH_JSON_LIMIT, InputError, _pairs, parse
from service import explain


def parse_batch(raw):
    if not isinstance(raw, str) or len(raw.encode('utf-8')) > BATCH_JSON_LIMIT:
        raise InputError('The JSON array with photos is too large.')
    source = raw.strip().lstrip('\ufeff')
    if source.startswith('```'):
        match = re.fullmatch(r'```(?:json)?\s*\n(.*?)\n```', source, re.S | re.I)
        if match:
            source = match[1]
    try:
        documents = json.loads(source, object_pairs_hook=_pairs)
    except (ValueError, RecursionError) as exc:
        raise InputError('The list contains invalid JSON or duplicate fields.') from exc
    if not isinstance(documents, list) or not 1 <= len(documents) <= 20:
        raise InputError('Use a JSON array with 1 to 20 complete recipe objects.')
    rows = []
    for index, document in enumerate(documents):
        recipe = document.get('recipe') if isinstance(document, dict) else None
        title = recipe.get('title') if isinstance(recipe, dict) else None
        row = {'index': index, 'title': title[:120] if isinstance(title, str) else f'Recept {index + 1}'}
        try:
            if isinstance(document, dict):
                document = dict(document)
                options = document.pop('import_options', {})
                if not isinstance(options, dict) or set(options) - {'category', 'complexity', 'date'} or any(
                    not isinstance(value, str) or len(value) > 120 for value in options.values()
                ):
                    raise InputError('import_options accepts only category, complexity and date as strings.')
                row['suggestions'] = options
            row['parsed'] = parse(json.dumps(document, ensure_ascii=False))
        except (ValueError, TypeError, RecursionError, OverflowError) as exc:
            row['error'] = str(exc) if isinstance(exc, InputError) else 'Invalid recipe data.'
        rows.append(row)
    return rows


def shopping_list(rows):
    totals = {}
    for row in rows:
        if not row.get('parsed'):
            continue
        for group in row['parsed']['document']['recipe']['ingredient_groups']:
            for item in group['ingredients']:
                name, unit, amount = (item[key].strip() for key in ('name', 'unit', 'amount'))
                key = (name.casefold(), unit.casefold(), item.get('optional', False), amount == 'to taste')
                if key not in totals:
                    totals[key] = [name, unit, amount if amount == 'to taste' else Decimal(0)]
                if amount != 'to taste':
                    totals[key][2] += Decimal(amount)
    return [' '.join(filter(None, [str(amount), unit, name])) + (' (optional)' if key[2] else '')
            for key, (name, unit, amount) in totals.items()]


async def import_batch(importer, account, rows, choices, report, *, photos=None):
    for row in rows:
        index = row['index']
        if index not in choices:
            continue
        report(index, 'In progress', None)
        try:
            photo = (photos or {}).get(str(index), row['parsed'].get('photo'))
            result = await importer.start(account, row['parsed'], choices[index], photo)
            if result['stage'] == 'done':
                report(index, 'Saved privately', None)
            else:
                report(index, 'Incomplete', result.get('error') or 'Open Import history to resume the existing recipe.')
        except Exception as exc:
            report(index, 'Failed', explain(exc))
