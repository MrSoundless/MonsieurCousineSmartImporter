'use strict';
const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="importer-token"]').content;
const translations = {
  en: {
    pageTitle:'My recipes · Monsieur Cuisine', brandTitle:'My recipes', brandSubtitle:'For Monsieur Cuisine Smart',
    interfaceLanguage:'Language', exit:'Exit', introEyebrow:'FROM IDEA TO YOUR KITCHEN',
    introLine1:'Your next recipe,', introLine2:'on your Monsieur Cuisine.',
    introLead:'Paste your recipe JSON, review the ingredients, and save it privately.',
    accountTitle:'Your account', connectionSignedOut:'Signed out', connectionVerified:'Signed in · connection verified',
    sessionSaved:'Session saved · check connection', signInAgain:'Sign in again', accountHint:'Use the same Lidl account as on your Smart.',
    signIn:'Sign in to Lidl', checkConnection:'Check connection', signOut:'Sign out',
    browserSignInSummary:'Sign in with your regular browser', browserSignInText:'In Chrome or Edge, sign in to ',
    browserSignInLink:'Monsieur Cuisine', browserSignInAfter:'. Then open the Monsieur Cuisine Importer Link extension and paste the code below.',
    pairingCode:'Pairing code', browserReadme:'See the README for browser extension setup.',
    recipeEyebrow:'YOUR RECIPE', pasteTitle:'Paste and preview', recipeJson:'Recipe JSON',
    jsonPlaceholder:'Paste the full recipe JSON or an array of recipes…', previewRecipes:'Preview recipes',
    openFile:'Or open a file', recipePrompt:'Ask ChatGPT for mc-smart-recipe/1.0 JSON using the included recipe prompt.',
    dataTitle:'What happens to my data?', dataText:'The importer runs on this computer. It contacts Lidl, Monsieur Cuisine and image storage for sign-in and saving. Your Windows account protects the saved session with local encryption.',
    recipePreviewTitle:'Recipe preview', recipePreviewHint:'Review the ingredients and instructions before importing.',
    readyEyebrow:'READY TO IMPORT', reviewSettings:'Review import settings',
    optionsHint:'Sign in to load current categories and units.', category:'Category', difficulty:'Difficulty',
    servingUnit:'Serving unit', ingredientUnit:'Ingredient unit', chooseCategory:'Choose a category', chooseDifficulty:'Choose a level',
    chooseOption:'Choose an option', chooseUnit:'Choose the appropriate unit', chooseEquivalent:'Choose an equivalent unit',
    unitMapHint:'Choose equivalent units. Quantities are kept as entered.', coverTitle:'Recipe cover image',
    coverHint:'Choose your own cover photo or use the automatic recipe card.', chooseCover:'Choose a cover image',
    automaticCard:'Automatic recipe card', aiPhoto:'This image was AI-generated.', reviewedCheck:'I checked the ingredients, bowl fill, accessories, settings and doneness. I am using my own account.',
    savePrivate:'Save privately to Monsieur Cuisine', savedPrivate:'Saved privately to your account.',
    safetyHint:'The importer checks the format and some device limits. Review the cooking instructions yourself.',
    weekTitle:'Meal plan and shopping list', weekHint:'Paste an array of complete recipes above. You can preview it without signing in.',
    weekPreview:'Preview meal plan', weekDownload:'Download meal plan and list', weekImport:'Save selected recipes privately',
    weekPrivacy:'Your meal plan and shopping list stay on this computer.', cookDate:'Cook date',
    viewIngredients:'View ingredients and instructions', resolvePoints:'Resolve these points in your recipe chat, then paste the updated JSON:\n{points}',
    coverOptional:'Cover photo (optional)', photoAi:'This photo was AI-generated', useJsonPhoto:'Use the photo from JSON',
    useAutomaticCard:'Use the automatic recipe card', jsonCover:'The JSON includes a cover image. A selected file replaces it.',
    reviewedReady:'Reviewed and ready to import', combinedShopping:'Combined shopping list',
    shoppingHint:'Quantities reflect the recipe servings. Identical names and units are combined. Invalid recipe entries are excluded.',
    weekProcessed:'{finished} of {total} processed', mealPlan:'Meal plan', shoppingList:'Shopping list',
    unscheduled:'Unscheduled', historyTitle:'Import history',
    howTitle:'Find recipes on your Smart', howText:'Connect your Smart to Wi-Fi and sign in with the same Lidl account. Look for privately saved recipes under your own recipes. Refresh if they do not appear immediately.',
    smartCheck:'Check your Smart to confirm that the recipe has synced.', footer:'Unofficial personal importer · Windows · Smart (MC3.0)\nBased on Unofficial-Monsieur-Cuisine-MCP. Changes to the Monsieur Cuisine service can affect compatibility.',
    importPreview:'IMPORT PREVIEW', photoIncluded:'The JSON includes a cover image.', minutesTotal:'{n} min total',
    minutesPrep:'{n} min prep', ingredients:'Ingredients', instructions:'Instructions', optional:'optional',
    customSettings:'Custom settings', steaming:'Steam', roasting:'Roast', heatOff:'heat off',
    seconds:'sec', speed:'speed', counterclockwise:'counterclockwise', clockwise:'clockwise',
    estimated:'Estimated per serving: {calories} kcal · {protein} g protein · {carbohydrate} g carbohydrates · {fat} g fat',
    appliedPreferences:'Applied preferences', assumptions:'Assumptions', safetyNotes:'Safety notes',
    resolveRecipe:'Resolve these points in your recipe chat:\n{points}', manualQuantity:'Quantities with ‘{unit}’ will appear in a manual preparation step.',
    noUnit:'no unit', statusBusy:'{action}…', statusBusySignIn:'{action}… Finish signing in in the browser window.',
    statusDone:'The recipe is private on your account. Open it on your Smart.', statusCreating:'The result is uncertain. Check the import history below.',
    statusUnreachable:'The local importer is unreachable. Restart it with START.', stopped:'The importer has stopped. You can close this tab.',
    checkMyRecipes:'Check My recipes on the official website before trying again.', confirmedPrivate:'Confirmed private on your account. Check your Smart for the recipe.',
    openInMC:'Open in Monsieur Cuisine', resumeExisting:'Resume existing import', clearLocal:'Clear local import record',
    resumeConfirm:'Resume this import with the previously reviewed contents? This may overwrite later draft edits.',
    clearConfirm:'Have you removed the recipe or draft from Monsieur Cuisine? Clearing this record lets the same JSON create a new draft.',
    actions: {'Saving recipe privately':'Saving recipe privately','Checking account':'Checking account','Signing in in the Lidl window':'Signing in in the Lidl window','Saving recipes privately one at a time':'Saving recipes privately one at a time','Checking browser session':'Checking browser session','Resuming existing import':'Resuming existing import'},
    stageLabels: {'Prepared':'Prepared','Saving image':'Saving image','Image saved':'Image saved','Creating draft: outcome uncertain':'Creating draft: outcome uncertain','Draft created':'Draft created','Saving recipe':'Saving recipe','Content verified':'Content verified','Publishing privately':'Publishing privately','Saved privately':'Saved privately'},
    weekStatuses: {'In progress':'In progress','Waiting':'Waiting','Skipped':'Skipped','Saved privately':'Saved privately','Incomplete':'Incomplete','Failed':'Failed'}
  },
  nl: {
    pageTitle:'Mijn recepten · Monsieur Cuisine', brandTitle:'Mijn recepten', brandSubtitle:'Voor Monsieur Cuisine Smart',
    interfaceLanguage:'Taal', exit:'Afsluiten', introEyebrow:'VAN IDEE NAAR JE KEUKEN',
    introLine1:'Je volgende recept,', introLine2:'op je Monsieur Cuisine.',
    introLead:'Plak je recept-JSON, controleer de ingrediënten en sla het privé op.',
    accountTitle:'Je account', connectionSignedOut:'Afgemeld', connectionVerified:'Aangemeld · verbinding gecontroleerd',
    sessionSaved:'Sessie opgeslagen · verbinding controleren', signInAgain:'Opnieuw aanmelden', accountHint:'Gebruik hetzelfde Lidl-account als op je Smart.',
    signIn:'Aanmelden bij Lidl', checkConnection:'Verbinding controleren', signOut:'Afmelden',
    browserSignInSummary:'Aanmelden met je gewone browser', browserSignInText:'Meld je in Chrome of Edge aan bij ',
    browserSignInLink:'Monsieur Cuisine', browserSignInAfter:'. Open daarna de Monsieur Cuisine Importer Link-extensie en plak de onderstaande code.',
    pairingCode:'Koppelcode', browserReadme:'Zie de README voor het instellen van de browserextensie.',
    recipeEyebrow:'JE RECEPT', pasteTitle:'Plakken en bekijken', recipeJson:'Recept-JSON',
    jsonPlaceholder:'Plak de volledige recept-JSON of een lijst met recepten…', previewRecipes:'Recepten bekijken',
    openFile:'Of open een bestand', recipePrompt:'Vraag ChatGPT om mc-smart-recipe/1.0-JSON met de meegeleverde receptprompt.',
    dataTitle:'Wat gebeurt er met mijn gegevens?', dataText:'De importer draait op deze computer. Hij neemt contact op met Lidl, Monsieur Cuisine en beeldopslag voor aanmelden en opslaan. Je Windows-account beschermt de opgeslagen sessie lokaal.',
    recipePreviewTitle:'Receptvoorbeeld', recipePreviewHint:'Controleer ingrediënten en instructies vóór het importeren.',
    readyEyebrow:'KLAAR OM TE IMPORTEREN', reviewSettings:'Importinstellingen controleren',
    optionsHint:'Meld je aan om actuele categorieën en eenheden te laden.', category:'Categorie', difficulty:'Moeilijkheid',
    servingUnit:'Portie-eenheid', ingredientUnit:'Ingrediënt-eenheid', chooseCategory:'Kies een categorie', chooseDifficulty:'Kies een niveau',
    chooseOption:'Kies een optie', chooseUnit:'Kies de juiste eenheid', chooseEquivalent:'Kies een equivalente eenheid',
    unitMapHint:'Kies equivalente eenheden. Hoeveelheden blijven zoals ingevoerd.', coverTitle:'Omslagafbeelding',
    coverHint:'Kies je eigen foto of gebruik de automatische receptkaart.', chooseCover:'Kies een omslagafbeelding',
    automaticCard:'Automatische receptkaart', aiPhoto:'Deze afbeelding is door AI gemaakt.', reviewedCheck:'Ik heb ingrediënten, komvulling, accessoires, instellingen en gaarheid gecontroleerd. Ik gebruik mijn eigen account.',
    savePrivate:'Privé opslaan in Monsieur Cuisine', savedPrivate:'Privé opgeslagen in je account.',
    safetyHint:'De importer controleert het formaat en enkele apparaatlimieten. Controleer de kookinstructies zelf.',
    weekTitle:'Weekmenu en boodschappenlijst', weekHint:'Plak hierboven een lijst met volledige recepten. Je kunt het menu bekijken zonder aan te melden.',
    weekPreview:'Weekmenu bekijken', weekDownload:'Weekmenu en lijst downloaden', weekImport:'Geselecteerde recepten privé opslaan',
    weekPrivacy:'Je weekmenu en boodschappenlijst blijven op deze computer.', cookDate:'Kookdatum',
    viewIngredients:'Ingrediënten en instructies bekijken', resolvePoints:'Los deze punten op in je receptchat en plak daarna de bijgewerkte JSON:\n{points}',
    coverOptional:'Omslagfoto (optioneel)', photoAi:'Deze foto is door AI gemaakt', useJsonPhoto:'Gebruik de foto uit de JSON',
    useAutomaticCard:'Gebruik de automatische receptkaart', jsonCover:'De JSON bevat een omslagafbeelding. Een gekozen bestand vervangt deze.',
    reviewedReady:'Gecontroleerd en klaar om te importeren', combinedShopping:'Gecombineerde boodschappenlijst',
    shoppingHint:'Hoeveelheden zijn gebaseerd op de porties. Gelijke namen en eenheden worden gecombineerd. Ongeldige recepten worden overgeslagen.',
    weekProcessed:'{finished} van {total} verwerkt', mealPlan:'Weekmenu', shoppingList:'Boodschappenlijst',
    unscheduled:'Niet ingepland', historyTitle:'Importgeschiedenis',
    howTitle:'Vind recepten op je Smart', howText:'Verbind je Smart met Wi-Fi en meld je aan met hetzelfde Lidl-account. Zoek privé-opgeslagen recepten onder je eigen recepten. Vernieuw als ze niet meteen verschijnen.',
    smartCheck:'Controleer je Smart om te bevestigen dat het recept is gesynchroniseerd.', footer:'Onofficiële persoonlijke importer · Windows · Smart (MC3.0)\nGebaseerd op Unofficial-Monsieur-Cuisine-MCP. Wijzigingen in de Monsieur Cuisine-dienst kunnen compatibiliteit beïnvloeden.',
    importPreview:'IMPORTVOORBEELD', photoIncluded:'De JSON bevat een omslagafbeelding.', minutesTotal:'{n} min totaal',
    minutesPrep:'{n} min voorbereiding', ingredients:'Ingrediënten', instructions:'Instructies', optional:'optioneel',
    customSettings:'Aangepaste instellingen', steaming:'Stomen', roasting:'Braden', heatOff:'verwarming uit',
    seconds:'sec', speed:'snelheid', counterclockwise:'linksom', clockwise:'rechtsom',
    estimated:'Geschat per portie: {calories} kcal · {protein} g eiwit · {carbohydrate} g koolhydraten · {fat} g vet',
    appliedPreferences:'Toegepaste voorkeuren', assumptions:'Aannames', safetyNotes:'Veiligheidsnotities',
    resolveRecipe:'Los deze punten op in je receptchat:\n{points}', manualQuantity:'Hoeveelheden met ‘{unit}’ verschijnen in een handmatige voorbereidingsstap.',
    noUnit:'geen eenheid', statusBusy:'{action}…', statusBusySignIn:'{action}… Voltooi het aanmelden in het browservenster.',
    statusDone:'Het recept staat privé in je account. Open het op je Smart.', statusCreating:'De uitkomst is onzeker. Controleer de importgeschiedenis hieronder.',
    statusUnreachable:'De lokale importer is niet bereikbaar. Start hem opnieuw met START.', stopped:'De importer is gestopt. Je kunt dit tabblad sluiten.',
    checkMyRecipes:'Controleer Mijn recepten op de officiële website vóór een volgende poging.', confirmedPrivate:'Privé bevestigd in je account. Controleer je Smart voor het recept.',
    openInMC:'Openen in Monsieur Cuisine', resumeExisting:'Bestaande import hervatten', clearLocal:'Lokale importrecord wissen',
    resumeConfirm:'Deze import hervatten met de eerder gecontroleerde inhoud? Latere conceptwijzigingen kunnen worden overschreven.',
    clearConfirm:'Heb je het recept of concept uit Monsieur Cuisine verwijderd? Door deze record te wissen kun je dezelfde JSON opnieuw importeren.',
    actions: {'Saving recipe privately':'Recept privé opslaan','Checking account':'Account controleren','Signing in in the Lidl window':'Aanmelden in het Lidl venster','Saving recipes privately one at a time':'Recepten één voor één privé opslaan','Checking browser session':'Browsersessie controleren','Resuming existing import':'Bestaande import hervatten'},
    stageLabels: {'Prepared':'Voorbereid','Saving image':'Afbeelding opslaan','Image saved':'Afbeelding opgeslagen','Creating draft: outcome uncertain':'Concept maken: uitkomst onzeker','Draft created':'Concept gemaakt','Saving recipe':'Recept opslaan','Content verified':'Inhoud gecontroleerd','Publishing privately':'Privé publiceren','Saved privately':'Privé opgeslagen'},
    weekStatuses: {'In progress':'Bezig','Waiting':'Wachtend','Skipped':'Overgeslagen','Saved privately':'Privé opgeslagen','Incomplete':'Onvolledig','Failed':'Mislukt'}
  }
};
let uiLanguage = document.querySelector('meta[name="interface-language"]').content ||
  localStorage.getItem('mc-importer-language') || 'en';
function t(key, values={}) {
  const template = translations[uiLanguage]?.[key] ?? translations.en[key] ?? key;
  return String(template).replace(/\{(\w+)\}/g, (_, name) => values[name] ?? `{${name}}`);
}
function translateAction(action) {
  return translations[uiLanguage]?.actions?.[action] || action;
}
function translateStage(stage) {
  return translations[uiLanguage]?.stageLabels?.[stage] || stage;
}
function translateWeekStatus(status) {
  return translations[uiLanguage]?.weekStatuses?.[status] || status;
}
function applyLanguage(language) {
  uiLanguage = language === 'nl' ? 'nl' : 'en';
  localStorage.setItem('mc-importer-language', uiLanguage);
  document.documentElement.lang = uiLanguage;
  document.title = t('pageTitle');
  document.querySelectorAll('[data-i18n]').forEach(el => el.textContent = t(el.dataset.i18n));
  document.querySelectorAll('[data-i18n-placeholder]').forEach(el => el.placeholder = t(el.dataset.i18nPlaceholder));
  $('app-language').value = uiLanguage;
  lastHistory = '';
  renderHistory();
  if (parsed) renderRecipe();
  else fillOptions();
}
let state = {}, parsed = null, previewOptions = null, lastOptions = '', lastHistory = '', stopped = false, autoChecked = false;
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
function changed() {parsed=null; previewOptions=null; sourceAtPreview=''; $('reviewed').checked=false; $('publish-panel').hidden=true; $('recipe').hidden=true; $('empty').hidden=false; $('import').disabled=true;}
$('json').addEventListener('input', changed);
$('json-file').addEventListener('change', async e => {const f=e.target.files[0]; if(!f)return; if(f.size>117000000){showError('The JSON file with photos is too large.');return;} $('json').value=await f.text(); changed();});
function option(select, label, value, selected=false) {const el=text('option',label);el.value=value;el.selected=selected;select.append(el);}
function sortedOptions(items, label, difficulty = false) {
  const rank = new Map([['easy',0],['simple',0],['eenvoudig',0],['medium',1],['average',1],['gemiddeld',1],['hard',2],['difficult',2],['moeilijk',2]]);
  const order = value => rank.get(value.trim().toLowerCase()) ?? 3;
  const collator = new Intl.Collator(uiLanguage, {numeric:true, sensitivity:'base'});
  return [...items].sort((a,b) => (difficulty ? order(label(a)) - order(label(b)) : 0) || collator.compare(label(a),label(b)));
}
function fillOptions() {
  const opts=state.options, fingerprint=JSON.stringify(opts);
  if(!parsed || !opts){$('options').hidden=true; $('options-hint').hidden=false; return;}
  $('options').hidden=false; $('options-hint').hidden=true;
  if(lastOptions===fingerprint)return;
  lastOptions=fingerprint;
  for(const [id,items] of [['category',opts.categories],['complexity',opts.complexity_levels]]) {
    $(id).replaceChildren(); option($(id),t('chooseOption'),'');
    sortedOptions(items, item => item.name, id === 'complexity').forEach(item=>option($(id),item.name,item.id));
  }
  $('serving-unit').replaceChildren(); option($('serving-unit'),t('chooseUnit'),'');
  sortedOptions(opts.serving_units, unit => unit).forEach(unit=>option($('serving-unit'),unit,unit,unit.toLowerCase()===parsed.document.recipe.servings_unit.toLowerCase()));
  $('unit-map').replaceChildren();unitSelects.clear();
  const units=[...new Set(parsed.document.recipe.ingredient_groups.flatMap(g=>g.ingredients.map(i=>i.unit)))];
  for(const unit of units) {
    if (!opts.ingredient_units.some(item => unitMatches(item, unit))) {
      $('unit-map').append(text('p', t('manualQuantity',{unit:unit || t('noUnit')}), 'small'));
      continue;
    }
    const label=text('label',`Ingredients: ${unit || 'no unit'}`),select=document.createElement('select');
    option(select,t('chooseEquivalent'),'__unselected__');
    const match = matchingUnit(opts.ingredient_units, unit);
    sortedOptions(opts.ingredient_units.filter(x => unitMatches(x, unit)), x => x.name).forEach(x=>option(select,x.short_name ? `${x.name} (${x.short_name})`:x.name,x.name));
    if (match !== undefined) { select.value = match; label.hidden = true; }
    label.append(select);$('unit-map').append(label);unitSelects.set(unit,select);
    select.addEventListener('change',()=>{$('reviewed').checked=false;enable();});
  }
}
function renderRecipe() {
  const doc=parsed.document,r=doc.recipe,container=$('recipe'); container.replaceChildren();
  container.append(text('p',t('importPreview'),'eyebrow'),text('h2',r.title));
  if (parsed.has_photo) container.append(text('p', t('photoIncluded'), 'small'));
  if(r.description)container.append(text('p',r.description));
  const meta=text('div','','recipe-meta');[`${r.servings_amount} ${r.servings_unit}`,t('minutesTotal',{n:r.ready_time_minutes}),t('minutesPrep',{n:r.prep_time_minutes})].forEach(v=>meta.append(text('span',v,'tag')));container.append(meta);
  const ingredients=document.createElement('details');ingredients.className='recipe-section';ingredients.append(text('summary',t('ingredients')));
  for(const g of r.ingredient_groups){ingredients.append(text('h3',g.name));const list=text('ul','','ingredients');g.ingredients.forEach(i=>list.append(text('li',`${i.amount} ${i.unit} ${i.name}${i.optional?` (${t('optional')})`:''}`)));ingredients.append(list);}
  container.append(ingredients);
  const instructions=document.createElement('details');instructions.className='recipe-section';instructions.append(text('summary',`${t('instructions')} (${r.steps.length})`));const list=text('ol','','steps');
  r.steps.forEach(s=>{const li=document.createElement('li');li.append(text('strong',s.title),text('p',s.text));
    if(s.program){const names={customized:t('customSettings'),steaming:t('steaming'),roasting:t('roasting')};let label=`${names[s.program] || s.program}${"time_seconds" in s ? " · " + s.time_seconds + " " + t('seconds') : ""}`;
      if('temperature_celsius' in s)label+=s.temperature_celsius===0?' · '+t('heatOff'):` · ${s.temperature_celsius} °C`;
      if('speed' in s)label+=` · ${t('speed')} ${s.speed} · ${s.reverse?t('counterclockwise'):t('clockwise')}`;
      if ('weight_grams' in s) label += ' · ' + s.weight_grams + ' g';
      for (const key of ['egg_size', 'egg_texture', 'cleaning_duration']) if (key in s) label += ' · ' + s[key];
      if ('ramp_steps' in s) label += ' · ' + s.ramp_steps.map(level => level.speed + ' / ' + level.time_seconds + ' sec').join(', ');
      li.append(text('p',label,'step-settings'));}list.append(li);});instructions.append(list);container.append(instructions);
  if('calories' in r || 'protein' in r){container.append(text('p',t('estimated',{calories:r.calories ?? '?',protein:r.protein ?? '?',carbohydrate:r.carbohydrate ?? '?',fat:r.fat ?? '?'}),'small'));}
  for(const [key,label] of [['preferences_applied',t('appliedPreferences')],['assumptions',t('assumptions')],['safety_notes',t('safetyNotes')]]) {
    if(doc.review[key].length){const details=document.createElement('details');details.className='recipe-section';details.append(text('summary',label));doc.review[key].forEach(x=>details.append(text('p',x)));container.append(details);}
  }
  if(parsed.blocking.length)container.append(text('div',t('resolveRecipe',{points:parsed.blocking.join('\n')}),'error'));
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
    if (result.options) {
      previewOptions = result.options;
      state.options = previewOptions;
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
function checkConnection() {
  const raw = $('json').value.trim().replace(/^\x60{3}(?:json)?\s*\r?\n/i, '').replace(/\r?\n\x60{3}$/, '');
  let language;
  try {
    const document = JSON.parse(raw);
    const recipe = Array.isArray(document) ? document.find(item => item?.recipe)?.recipe : document?.recipe;
    language = recipe?.language;
  } catch {
    // The recipe field can still be empty or incomplete during sign-in.
  }
  previewOptions = null;
  return action('check', {language: language || (uiLanguage === 'nl' ? 'nl-NL' : 'en-US')});
}
$('check').addEventListener('click', checkConnection);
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
$('stop').addEventListener('click',async()=>{try{await api('stop',{});stopped=true;$('status').hidden=false;$('status').textContent=t('stopped');document.querySelectorAll('button').forEach(b=>b.disabled=true);}catch(e){showError(e.message);}});
function renderHistory(){const fingerprint=JSON.stringify(state.history)+state.busy;if(fingerprint===lastHistory)return;lastHistory=fingerprint;$('history').replaceChildren();$('history-panel').hidden=!state.history?.length;
  for(const job of state.history||[]){const box=text('div','','history-item');box.append(text('strong',job.title),text('p',translateStage(job.stage_label)));
    if(job.error)box.append(text('p',job.error,'error'));
    if(job.stage==='creating')box.append(text('p',t('checkMyRecipes'),'small'));
    if(job.stage==='done')box.append(text('p',t('confirmedPrivate'),'small'));
    if(job.edit_url){const a=text('a',t('openInMC'));a.href=job.edit_url;a.target='_blank';a.rel='noopener noreferrer';box.append(a);}
    if(job.can_resume && !state.busy){const b=text('button',t('resumeExisting'),'secondary');b.addEventListener('click',()=>{if(confirm(t('resumeConfirm')))action('resume',{digest:job.digest,checked:true});});box.append(b);}
    if (job.error && job.stage !== 'done' && !state.busy) {
      const forget = text('button', t('clearLocal'), 'quiet');
      forget.onclick = () => {
        if (confirm(t('clearConfirm'))) {
          action('forget', {digest:job.digest, checked:true});
        }
      };
      box.append(forget);
    }
    $('history').append(box);}
}
async function refresh(){if(stopped)return;try{state=await api('status');if(previewOptions)state.options=previewOptions;$('connection').textContent=state.connected?t('connectionVerified'):state.saved_session?t('sessionSaved'):t('connectionSignedOut');$('login').textContent=state.saved_session?t('signInAgain'):t('signIn');$('check').hidden=!state.saved_session;$('logout').hidden=!state.saved_session;
    const result=state.result, action=translateAction(state.action), message=state.busy?(state.action.includes('Lidl window')?t('statusBusySignIn',{action}):t('statusBusy',{action})):state.error || result?.error || (result?.stage==='done'?t('statusDone'):result?.stage==='creating'?t('statusCreating'):'');
    $('status').hidden=!message;$('status').textContent=message;$('status').className=state.error||result?.error?'error':'';
    fillOptions();renderHistory();enable();refreshWeek();
    if(state.saved_session&&!autoChecked&&!state.busy){autoChecked=true;await checkConnection();}
  }catch(e){if(!stopped){$('status').hidden=false;$('status').textContent=t('statusUnreachable');state.connected=false;enable();}}}
applyLanguage(uiLanguage);
let saveLanguage = Promise.resolve();
$('app-language').addEventListener('change', () => {
  const language = $('app-language').value;
  applyLanguage(language);
  saveLanguage = saveLanguage.then(() => api('interface-language', {language})).catch(error => showError(error.message));
});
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

function weekSelect(label, entries, hint, allowId = false) {
  const field = text('label', label);
  const select = document.createElement('select');
  option(select, t('chooseOption'), '');
  const wanted = normalize(hint);
  const idMatches = allowId && /^\d+$/.test(wanted)
    ? entries.filter(entry => String(entry.value) === wanted)
    : [];
  const matches = idMatches.length ? idMatches : entries.filter(entry =>
    entry.names.some(name => name != null && normalize(name) === wanted));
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
    const dateLabel = text('label', t('cookDate'));
    dateLabel.append(date);
    item.append(dateLabel);
    const details = document.createElement('details');
    details.append(text('summary', t('viewIngredients')));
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
    const opts = week.catalogs?.[recipe.language];
    if (row.parsed.blocking.length) {
      item.append(text('p', t('resolvePoints',{points:row.parsed.blocking.join('\n')}), 'error'));
    }
    else if (week.catalog_errors?.[recipe.language]) {
      item.append(text('p', week.catalog_errors[recipe.language], 'error'));
    }
    else if (!opts) {
      item.append(text('p', uiLanguage === 'nl'
        ? 'Controleer de verbinding en bekijk het weekmenu opnieuw om de receptopties te laden.'
        : 'Check the connection and preview the meal plan again to load the recipe options.', 'small'));
    }
    else {
      if (previous?.photoControls) {
        fields.photoControls = previous.photoControls;
        fields.photo = previous.photo;
        fields.photoAI = previous.photoAI;
      } else {
        fields.photoControls = document.createElement('div');
        fields.photo = document.createElement('input');
        fields.photo.type = 'file';
        fields.photo.accept = 'image/jpeg,image/png,image/webp';
        const label = text('label', t('coverOptional'));
        label.append(fields.photo);
        fields.photoAI = document.createElement('input');
        fields.photoAI.type = 'checkbox';
        const aiLabel = text('label', ' '+t('photoAi'), 'checkline');
        aiLabel.prepend(fields.photoAI);
        aiLabel.hidden = true;
        fields.photo.onchange = () => {
          aiLabel.hidden = !fields.photo.files.length;
          fields.photoAI.checked = false;
        };
        const clear = text('button', row.parsed.has_photo ? t('useJsonPhoto') : t('useAutomaticCard'), 'quiet');
        clear.onclick = () => {
          fields.photo.value = '';
          fields.photo.onchange();
        };
        fields.photoControls.append(label, aiLabel, clear);
      }
      item.append(fields.photoControls);
      if (row.parsed.has_photo) item.append(text('p',t('jsonCover'),'small'));
      const categoryEntries = sortedOptions(opts.categories, item => item.name).map(({id,name}) => ({value:id,names:[name]}));
      const complexityEntries = sortedOptions(opts.complexity_levels, item => item.name, true).map(({id,name}) => ({value:id,names:[name]}));
      const servingEntries = sortedOptions(opts.serving_units, name => name).map(name => ({value:name,names:[name]}));
      for (const [key,label,entries,hint] of [
        ['category',t('category'),categoryEntries,row.suggestions?.category],
        ['complexity',t('difficulty'),complexityEntries,row.suggestions?.complexity],
        ['serving',t('servingUnit'),servingEntries,recipe.servings_unit]
      ]) {
        const [labelElement, select] = weekSelect(label, entries, hint, key === 'category' || key === 'complexity');
        fields[key] = select;
        item.append(labelElement);
      }
      const units = new Set(recipe.ingredient_groups.flatMap(group => group.ingredients.map(i => i.unit)));
      const entries = sortedOptions(opts.ingredient_units, unit => unit.name).map(unit => ({value:unit.name,names:[unit.name,unit.short_name]}));
      for (const unit of units) {
        const choices = entries.filter(entry => unitMatches({name:entry.names[0], short_name:entry.names[1]}, unit));
        if (!choices.length) {
          item.append(text('p', t('manualQuantity',{unit:unit || t('noUnit')}), 'small'));
          continue;
        }
        const [label, select] = weekSelect(`${t('ingredientUnit')}: ${unit || t('noUnit')}`, choices, unit);
        const match = matchingUnit(opts.ingredient_units, unit);
        if (match) { select.value = match; label.hidden = true; }
        fields.units.set(unit, select);
        item.append(label);
      }
      const check = document.createElement('input');
      check.type = 'checkbox';
      fields.check = check;
      const checkLabel = text('label', t('reviewedReady'), 'checkline');
      checkLabel.prepend(check);
      item.append(checkLabel);
      for (const select of item.querySelectorAll('select')) select.onchange = () => { check.checked = false; refreshWeek(); };
      check.onchange = refreshWeek;
    }
    list.append(item);
  }
  const shopping = $('week-shopping');
  shopping.replaceChildren(text('h3',t('combinedShopping')));
  const items = document.createElement('ul');
  week.shopping.forEach(line => items.append(text('li',line)));
  shopping.append(items, text('p',t('shoppingHint'),'small'));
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
      $('week-progress').append(text('h3', t('weekProcessed',{finished,total})));
      rows.forEach(row => $('week-progress').append(text('p', `${row.title} — ${translateWeekStatus(row.status)}${row.error ? ': ' + row.error : ''}`)));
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
  const lines = planned.map(fields => `${fields.date.value || t('unscheduled')} — ${fields.row.title}`);
  const url = URL.createObjectURL(new Blob([[t('mealPlan'), ...lines, '', t('shoppingList'), ...week.shopping].join('\n')], {type:'text/plain;charset=utf-8'}));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'meal-plan-and-shopping-list.txt';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
