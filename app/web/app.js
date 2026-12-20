'use strict';
const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="importer-token"]').content;
let state = {}, parsed = null, lastOptions = '', lastHistory = '', stopped = false, autoChecked = false;
let requestPending = false, sourceAtPreview = '';
const unitSelects = new Map();
const text = (tag, content, cls) => {const e = document.createElement(tag); e.textContent = content; if(cls)e.className=cls; return e;};
async function api(path, body) {
  const res = await fetch('/api/' + path, {method: body === undefined ? 'GET' : 'POST',
    headers: {'Content-Type':'application/json','X-Importer-Token':token},
    ...(body === undefined ? {} : {body:JSON.stringify(body)})});
  const data = await res.json();
  if(!res.ok) throw new Error(data.error || 'The request could not be processed.');
  return data;
}
function showError(message) {$('input-error').hidden=false; $('input-error').textContent=message;}
function changed() {parsed=null; sourceAtPreview=''; $('reviewed').checked=false; $('publish-panel').hidden=true; $('recipe').hidden=true; $('empty').hidden=false; $('import').disabled=true;}
$('json').addEventListener('input', changed);
$('json-file').addEventListener('change', async e => {const f=e.target.files[0]; if(!f)return; if(f.size>117000000){showError('The JSON file with photos is too large.');return;} $('json').value=await f.text(); changed();});
function option(select, label, value, selected=false) {const el=text('option',label);el.value=value;el.selected=selected;select.append(el);}
function fillOptions() {
  const opts=state.options, fingerprint=JSON.stringify(opts);
  if(!parsed || !opts){$('options').hidden=true; $('options-hint').hidden=false; return;}
  $('options').hidden=false; $('options-hint').hidden=true;
  if(lastOptions===fingerprint)return;
  lastOptions=fingerprint;
  for(const [id,items] of [['category',opts.categories],['complexity',opts.complexity_levels]]) {
    $(id).replaceChildren(); option($(id),'Choose an option','');
    items.forEach(item=>option($(id),item.name,item.id));
  }
  $('serving-unit').replaceChildren(); option($('serving-unit'),'Choose the appropriate unit','');
  opts.serving_units.forEach(unit=>option($('serving-unit'),unit,unit,unit.toLowerCase()===parsed.document.recipe.servings_unit.toLowerCase()));
  $('unit-map').replaceChildren();unitSelects.clear();
  const units=[...new Set(parsed.document.recipe.ingredient_groups.flatMap(g=>g.ingredients.map(i=>i.unit)))];
  for(const unit of units) {
    if (!opts.ingredient_units.some(item => unitMatches(item, unit))) {
      $('unit-map').append(text('p', `Quantities with ‘${unit || 'no unit'}’ will appear in a manual preparation step.`, 'small'));
      continue;
    }
    const label=text('label',`Ingredients: ${unit || 'no unit'}`),select=document.createElement('select');
    option(select,'Choose an equivalent unit','__unselected__');
    const match = matchingUnit(opts.ingredient_units, unit);
    opts.ingredient_units.filter(x => unitMatches(x, unit)).forEach(x=>option(select,x.short_name ? `${x.name} (${x.short_name})`:x.name,x.name));
    if (match !== undefined) { select.value = match; label.hidden = true; }
    label.append(select);$('unit-map').append(label);unitSelects.set(unit,select);
    select.addEventListener('change',()=>{$('reviewed').checked=false;enable();});
  }
}
function renderRecipe() {
  const doc=parsed.document,r=doc.recipe,container=$('recipe'); container.replaceChildren();
  container.append(text('p','IMPORT PREVIEW','eyebrow'),text('h2',r.title));
  if (parsed.has_photo) container.append(text('p', 'The JSON includes a cover image.', 'small'));
  if(r.description)container.append(text('p',r.description));
  const meta=text('div','','recipe-meta');[`${r.servings_amount} ${r.servings_unit}`,`${r.ready_time_minutes} min total`,`${r.prep_time_minutes} min prep`].forEach(v=>meta.append(text('span',v,'tag')));container.append(meta);
  for(const g of r.ingredient_groups){container.append(text('h3',g.name));const list=text('ul','','ingredients');g.ingredients.forEach(i=>list.append(text('li',`${i.amount} ${i.unit} ${i.name}${i.optional?' (optional)':''}`)));container.append(list);}
  container.append(text('h3','Instructions'));const list=text('ol','','steps');
  r.steps.forEach(s=>{const li=document.createElement('li');li.append(text('strong',s.title),text('p',s.text));
    if(s.program){const names={customized:'Custom settings',steaming:'Steam',roasting:'Roast'};let label=`${names[s.program] || s.program}${"time_seconds" in s ? " · " + s.time_seconds + " sec" : ""}`;
      if('temperature_celsius' in s)label+=s.temperature_celsius===0?' · heat off':` · ${s.temperature_celsius} °C`;
      if('speed' in s)label+=` · speed ${s.speed} · ${s.reverse?'counterclockwise':'clockwise'}`;
      if ('weight_grams' in s) label += ' · ' + s.weight_grams + ' g';
      for (const key of ['egg_size', 'egg_texture', 'cleaning_duration']) if (key in s) label += ' · ' + s[key];
      if ('ramp_steps' in s) label += ' · ' + s.ramp_steps.map(level => level.speed + ' / ' + level.time_seconds + ' sec').join(', ');
      li.append(text('p',label,'step-settings'));}list.append(li);});container.append(list);
  if('calories' in r || 'protein' in r){container.append(text('p',`Estimated per serving: ${r.calories ?? '?'} kcal · ${r.protein ?? '?'} g protein · ${r.carbohydrate ?? '?'} g carbohydrates · ${r.fat ?? '?'} g fat`,'small'));}
  for(const [key,label] of [['preferences_applied','Applied preferences'],['assumptions','Assumptions'],['safety_notes','Safety notes']]) {
    if(doc.review[key].length){const box=text('div','','notes');box.append(text('h3',label));doc.review[key].forEach(x=>box.append(text('p',x)));container.append(box);}
  }
  if(parsed.blocking.length)container.append(text('div','Resolve these points in your recipe chat:\n'+parsed.blocking.join('\n'),'error'));
  $('empty').hidden=true;container.hidden=false;$('publish-panel').hidden=false;lastOptions='';fillOptions();enable();
}
function enable() {
  const busy=state.busy || requestPending;
  for(const id of ['login','check','logout','preview','stop'])$(id).disabled=busy;
  const allUnits=[...unitSelects.values()].every(s=>s.value!=='__unselected__');
  $('import').disabled=busy || !parsed || sourceAtPreview!==$('json').value || !state.connected || parsed.blocking.length>0 || !$('reviewed').checked || !$('category').value || !$('complexity').value || !$('serving-unit').value || !allUnits;
}
async function action(path,body) {
  if(requestPending)return;
  requestPending=true;$('input-error').hidden=true;enable();
  try {await api(path,body); await refresh();} catch(err){showError(err.message);}
  finally {requestPending=false;enable();}
}
$('preview').addEventListener('click', async () => {
  const input = $('json').value;
  $('input-error').hidden = true;
  try {
    const result = await api('preview', {json:input});
    if (input !== $('json').value) return;
    if (result.rows) {
      changed();
      showWeek(result, input);
      $('week-panel').scrollIntoView({block:'start'});
      return;
    }
    resetWeek();
    parsed = result;
    sourceAtPreview = input;
    $('reviewed').checked = false;
    renderRecipe();
  } catch (error) {
    changed();
    resetWeek();
    showError(error.message);
  }
});
$('login').addEventListener('click',()=>action('login',{}));
$('check').addEventListener('click',()=>action('check',{}));
$('logout').addEventListener('click',()=>action('logout',{}));
$('reviewed').addEventListener('change',enable);
for(const id of ['category','complexity','serving-unit'])$(id).addEventListener('change',()=>{$('reviewed').checked=false;enable();});
$('photo').addEventListener('change',()=>{const f=$('photo').files[0];$('photo-name').textContent=f ? `${f.name} · ${(f.size/1048576).toFixed(1)} MB`:'Automatic recipe card';$('ai-line').hidden=!f;$('reviewed').checked=false;enable();});
async function photoData(file = $('photo').files[0], aiGenerated = $('photo-ai').checked) {
  if (!file) return null;
  if (file.size > 4 * 1024 * 1024) throw new Error('Use an image up to 4 MB.');
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve({data:reader.result.split(',')[1], ai_generated:aiGenerated});
    reader.onerror = () => reject(new Error('Could not read the image.'));
    reader.readAsDataURL(file);
  });
}
$('import').addEventListener('click',async()=>{try{const unit_map=Object.fromEntries([...unitSelects].map(([key,select])=>[key,select.value]));await action('import',{json:$('json').value,choices:{complexity_id:Number($('complexity').value),category_id:Number($('category').value),servings_unit:$('serving-unit').value,unit_map,checked:$('reviewed').checked},photo:await photoData()});}catch(e){showError(e.message);}});
$('stop').addEventListener('click',async()=>{try{await api('stop',{});stopped=true;$('status').hidden=false;$('status').textContent='The importer has stopped. You can close this tab.';document.querySelectorAll('button').forEach(b=>b.disabled=true);}catch(e){showError(e.message);}});
function renderHistory(){const fingerprint=JSON.stringify(state.history)+state.busy;if(fingerprint===lastHistory)return;lastHistory=fingerprint;$('history').replaceChildren();$('history-panel').hidden=!state.history?.length;
  for(const job of state.history||[]){const box=text('div','','history-item');box.append(text('strong',job.title),text('p',job.stage_label));
    if(job.error)box.append(text('p',job.error,'error'));
    if(job.stage==='creating')box.append(text('p','Check My recipes on the official website before trying again.','small'));
    if(job.stage==='done')box.append(text('p','Confirmed private on your account. Check your Smart for the recipe.','small'));
    if(job.edit_url){const a=text('a','Open in Monsieur Cuisine');a.href=job.edit_url;a.target='_blank';a.rel='noopener noreferrer';box.append(a);}
    if(job.can_resume && !state.busy){const b=text('button','Resume existing import','secondary');b.addEventListener('click',()=>{if(confirm('Resume this import with the previously reviewed contents? This may overwrite later draft edits.'))action('resume',{digest:job.digest,checked:true});});box.append(b);}
    if (job.error && job.stage !== 'done' && !state.busy) {
      const forget = text('button', 'Clear local import record', 'quiet');
      forget.onclick = () => {
        if (confirm('Have you removed the recipe or draft from Monsieur Cuisine? Clearing this record lets the same JSON create a new draft.')) {
          action('forget', {digest:job.digest, checked:true});
        }
      };
      box.append(forget);
    }
    $('history').append(box);}
}
async function refresh(){if(stopped)return;try{state=await api('status');$('connection').textContent=state.connected?'Signed in · connection verified':state.saved_session?'Session saved · check connection':'Signed out';$('login').textContent=state.saved_session?'Sign in again':'Sign in to Lidl';$('check').hidden=!state.saved_session;$('logout').hidden=!state.saved_session;
    const result=state.result, message=state.busy?`${state.action}…${state.action.includes('Lidl window')?' Finish signing in in the browser window.':''}`:state.error || result?.error || (result?.stage==='done'?'The recipe is private on your account. Open it on your Smart.':result?.stage==='creating'?'The result is uncertain. Check the import history below.':'');
    $('status').hidden=!message;$('status').textContent=message;$('status').className=state.error||result?.error?'error':'';
    fillOptions();renderHistory();enable();refreshWeek();
    if(state.saved_session&&!autoChecked&&!state.busy){autoChecked=true;await action('check',{});}
  }catch(e){if(!stopped){$('status').hidden=false;$('status').textContent='The local importer is unreachable. Restart it with START.';state.connected=false;enable();}}}
refresh();setInterval(refresh,1800);

$('pairing-code').value = location.port + ':' + token;

let week = null;
let weekSource = '';
let weekOptions = '';
let weekProgress = '';
const weekInputs = new Map();
const normalize = value => String(value ?? '').trim().toLowerCase();

function matchingUnit(units, hint) {
  const matches = new Set(units.filter(unit => unitMatches(unit, hint)).map(unit => unit.name));
  return matches.size === 1 ? matches.values().next().value : undefined;
}

function unitMatches(unit, hint) {
  const names = [unit.name, unit.short_name].filter(name => name != null).map(normalize);
  const source = normalize(hint);
  for (const equivalent of [
    ['ml', 'milliliter', 'milliliters'],
    ['st', 'st.', 'stuk', 'stuks']
  ]) {
    if (equivalent.includes(source)) return names.some(name => equivalent.includes(name));
  }
  return names.includes(source);
}

function weekSelect(label, entries, hint) {
  const field = text('label', label);
  const select = document.createElement('select');
  option(select, 'Choose an option', '');
  const matches = entries.filter(entry => entry.names.some(name => name != null && normalize(name) === normalize(hint)));
  entries.forEach(entry => option(select, entry.names[0], entry.value, matches.length === 1 && entry === matches[0]));
  field.append(select);
  return [field, select];
}

function renderWeek() {
  const list = $('week-items');
  const old = new Map(weekInputs);
  list.replaceChildren();
  weekInputs.clear();
  for (const row of week.rows) {
    const item = text('div', '', 'history-item');
    item.append(text('h3', row.title));
    if (row.error) {
      item.append(text('p', row.error, 'error'));
      list.append(item);
      continue;
    }
    const recipe = row.parsed.document.recipe;
    const previous = old.get(row.index);
    const date = document.createElement('input');
    date.type = 'date';
    date.value = previous?.date.value ?? row.suggestions?.date ?? '';
    const dateLabel = text('label', 'Cook date');
    dateLabel.append(date);
    item.append(dateLabel);
    const details = document.createElement('details');
    details.append(text('summary', 'View ingredients and instructions'));
    for (const group of recipe.ingredient_groups) {
      for (const ingredient of group.ingredients) details.append(text('p', `${ingredient.amount} ${ingredient.unit} ${ingredient.name}`));
    }
    for (const step of recipe.steps) {
      const settings = step.program ? ' · ' + Object.entries(step).filter(([key]) => !['title','text'].includes(key)).map(([key, value]) => `${key}: ${value}`).join(', ') : '';
      details.append(text('p', `${step.title} — ${step.text}${settings}`));
    }
    item.append(details);
    const fields = {date, row, units: new Map()};
    weekInputs.set(row.index, fields);
    const opts = state.options;
    if (row.parsed.blocking.length) {
      item.append(text('p', 'Resolve these points in your recipe chat, then paste the updated JSON:\n' + row.parsed.blocking.join('\n'), 'error'));
    }
    else if (opts) {
      if (previous?.photoControls) {
        fields.photoControls = previous.photoControls;
        fields.photo = previous.photo;
        fields.photoAI = previous.photoAI;
      } else {
        fields.photoControls = document.createElement('div');
        fields.photo = document.createElement('input');
        fields.photo.type = 'file';
        fields.photo.accept = 'image/jpeg,image/png,image/webp';
        const label = text('label', 'Cover photo (optional)');
        label.append(fields.photo);
        fields.photoAI = document.createElement('input');
        fields.photoAI.type = 'checkbox';
        const aiLabel = text('label', ' This photo was AI-generated', 'checkline');
        aiLabel.prepend(fields.photoAI);
        aiLabel.hidden = true;
        fields.photo.onchange = () => {
          aiLabel.hidden = !fields.photo.files.length;
          fields.photoAI.checked = false;
        };
        const clear = text('button', row.parsed.has_photo ? 'Use the photo from JSON' : 'Use the automatic recipe card', 'quiet');
        clear.onclick = () => {
          fields.photo.value = '';
          fields.photo.onchange();
        };
        fields.photoControls.append(label, aiLabel, clear);
      }
      item.append(fields.photoControls);
      if (row.parsed.has_photo) item.append(text('p','The JSON includes a cover image. A selected file replaces it.','small'));
      const categoryEntries = opts.categories.map(({id,name}) => ({value:id,names:[name]}));
      const complexityEntries = opts.complexity_levels.map(({id,name}) => ({value:id,names:[name]}));
      const servingEntries = opts.serving_units.map(name => ({value:name,names:[name]}));
      for (const [key,label,entries,hint] of [
        ['category','Category',categoryEntries,row.suggestions?.category],
        ['complexity','Difficulty',complexityEntries,row.suggestions?.complexity],
        ['serving','Serving unit',servingEntries,recipe.servings_unit]
      ]) {
        const [labelElement, select] = weekSelect(label, entries, hint);
        fields[key] = select;
        item.append(labelElement);
      }
      const units = new Set(recipe.ingredient_groups.flatMap(group => group.ingredients.map(i => i.unit)));
      const entries = opts.ingredient_units.map(unit => ({value:unit.name,names:[unit.name,unit.short_name]}));
      for (const unit of units) {
        const choices = entries.filter(entry => unitMatches({name:entry.names[0], short_name:entry.names[1]}, unit));
        if (!choices.length) {
          item.append(text('p', `Quantities with ‘${unit || 'no unit'}’ will appear in a manual preparation step.`, 'small'));
          continue;
        }
        const [label, select] = weekSelect(`Ingredient unit: ${unit || 'no unit'}`, choices, unit);
        const match = matchingUnit(opts.ingredient_units, unit);
        if (match) { select.value = match; label.hidden = true; }
        fields.units.set(unit, select);
        item.append(label);
      }
      const check = document.createElement('input');
      check.type = 'checkbox';
      fields.check = check;
      const checkLabel = text('label', 'Reviewed and ready to import', 'checkline');
      checkLabel.prepend(check);
      item.append(checkLabel);
      for (const select of item.querySelectorAll('select')) select.onchange = () => { check.checked = false; refreshWeek(); };
      check.onchange = refreshWeek;
    }
    list.append(item);
  }
  const shopping = $('week-shopping');
  shopping.replaceChildren(text('h3','Combined shopping list'));
  const items = document.createElement('ul');
  week.shopping.forEach(line => items.append(text('li',line)));
  shopping.append(items, text('p','Quantities reflect the recipe servings. Identical names and units are combined. Invalid recipe entries are excluded.','small'));
  $('week-download').hidden = false;
}

function refreshWeek() {
  const optionsKey = JSON.stringify(state.options);
  if (week && weekOptions !== optionsKey) {
    weekOptions = optionsKey;
    renderWeek();
  }
  const currentProgress = JSON.stringify(state.batch || []);
  if (currentProgress !== weekProgress) {
    weekProgress = currentProgress;
    const rows = state.batch || [];
    $('week-progress').replaceChildren();
    if (rows.length) {
      const finished = rows.filter(row => !['In progress','Waiting','Skipped'].includes(row.status)).length;
      const total = rows.filter(row => row.status !== 'Skipped').length;
      $('week-progress').append(text('h3', `${finished} of ${total} processed`));
      rows.forEach(row => $('week-progress').append(text('p', `${row.title} — ${row.status}${row.error ? ': ' + row.error : ''}`)));
    }
  }
  const selected = [...weekInputs.values()].filter(fields => fields.check?.checked);
  $('week-preview').disabled = !!(state.busy || requestPending);
  $('week-import').disabled = !week || !state.connected || state.busy || requestPending ||
    !selected.length || selected.some(fields => !fields.category.value || !fields.complexity.value ||
      !fields.serving.value || [...fields.units.values()].some(select => !select.value));
}

function resetWeek() {
  week = null;
  weekInputs.clear();
  $('week-items').replaceChildren();
  $('week-shopping').replaceChildren();
  $('week-download').hidden = true;
  refreshWeek();
}
$('json').addEventListener('input', resetWeek);
$('json-file').addEventListener('change', resetWeek);
function showWeek(result, input) {
  resetWeek();
  week = result;
  weekSource = input;
  weekOptions = JSON.stringify(state.options);
  renderWeek();
  refreshWeek();
}
$('week-preview').onclick = async () => {
  if (requestPending) return;
  requestPending = true;
  refreshWeek();
  const input = $('json').value;
  $('input-error').hidden = true;
  try {
    const result = await api('week-preview', {json:input});
    if (input !== $('json').value) return;
    showWeek(result, input);
  } catch (error) {
    resetWeek();
    showError(error.message);
  } finally { requestPending = false; refreshWeek(); }
};
$('week-import').onclick = async () => {
  const source = weekSource;
  if (requestPending || state.busy || source !== $('json').value) return;
  const choices = {};
  const photosToRead = [];
  for (const [index, fields] of weekInputs) {
    if (!fields.check?.checked) continue;
    choices[index] = {checked:true, category_id:Number(fields.category.value), complexity_id:Number(fields.complexity.value),
      servings_unit:fields.serving.value, unit_map:Object.fromEntries([...fields.units].map(([key, select]) => [key, select.value]))};
    const file = fields.photo.files[0];
    if (file) photosToRead.push({index, file, ai:fields.photoAI.checked, title:fields.row.title});
  }
  const photos = {};
  requestPending = true;
  refreshWeek();
  try {
    for (const {index, file, ai, title} of photosToRead) {
      try { photos[index] = await photoData(file, ai); }
      catch (error) { throw new Error(title + ' — ' + error.message); }
    }
  } catch (error) {
    showError(error.message);
    return;
  } finally { requestPending = false; refreshWeek(); }
  if (source !== $('json').value || source !== weekSource) return;
  await action('week-import', {json:source, choices, photos});
  refreshWeek();
};
$('week-download').onclick = () => {
  const planned = [...weekInputs.values()].sort((a,b) => (a.date.value || '9999').localeCompare(b.date.value || '9999'));
  const lines = planned.map(fields => `${fields.date.value || 'Unscheduled'} — ${fields.row.title}`);
  const url = URL.createObjectURL(new Blob([['Meal plan', ...lines, '', 'Shopping list', ...week.shopping].join('\n')], {type:'text/plain;charset=utf-8'}));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'meal-plan-and-shopping-list.txt';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
