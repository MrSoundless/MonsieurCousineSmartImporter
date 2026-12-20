# Monsieur Cuisine Smart Importer

An unofficial Windows tool for importing JSON recipes into your own Monsieur Cuisine Smart (MC3.0) account. Preview recipes, save them privately, and turn a batch of recipes into a local meal plan and shopping list.

## Set up on Windows

Download the [portable Windows x64 ZIP](https://github.com/MrSoundless/MonsieurCousineSmartImporter/releases/latest/download/Monsieur-Cuisine-Smart-Importer-Windows-x64.zip), extract the whole archive, and double-click `START.cmd`. Python and the required libraries are included. Chrome or Microsoft Edge is required for browser sign-in.

### Run from source

Install Python 3.13 and have Chrome or Microsoft Edge available. Open PowerShell in this repository and run the following commands.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\START.cmd
```

Select **Sign in to Lidl** in the importer. To use your regular browser instead, sign in at [Monsieur Cuisine](https://www.monsieur-cuisine.com/en/). On `chrome://extensions` or `edge://extensions`, enable Developer mode, select **Load unpacked**, and choose the `browser-extension` folder. Open **Sign in with your regular browser** in the importer, then paste its pairing code into the extension. Keep that code private.

## Import recipes

1. Give [the English recipe prompt](PROMPT-CHATGPT-FREE.txt) to your recipe chat. Ask for the recipe JSON or start with [the sample recipe](example-recipe.json) or [sample meal plan](example-week-menu.json).
2. Paste the JSON or open its file, then choose **Preview recipes**. The app accepts one recipe or an array of up to 20.
3. Review the cooking instructions and choose any missing categories, difficulty levels, or units. Confirm and save privately. For a batch, select the recipes to save and check the result for each one.
4. Open your own recipes on your Smart using the same account. The importer can verify that the recipe was saved privately on the account. Check the device to confirm sync.

Choose a JPG, PNG, or WebP cover up to 4 MB and 20 megapixels in the importer, or include it as Base64 in `photo.data` next to `recipe`. Set `photo.ai_generated` to `true` for an AI-generated image. A selected file takes precedence. Recipes without a cover get a title card.

Cook dates and the downloadable shopping list are local planning aids. They are separate from the Monsieur Cuisine planner.

## Local data and troubleshooting

The app listens on loopback. Windows encrypts the saved session for the current Windows user. Import history and cover images are stored under `%LOCALAPPDATA%\MonsieurCuisineImporterEN`. Sign out in the importer to clear its session. Keep this data directory out of commits, release archives, and issue attachments.

If a draft already exists after an interrupted import, use **Resume existing import** in **Import history**. If the result is uncertain, check **My recipes** on the official site before retrying. Clear a failed local record only after verifying that its corresponding draft has been removed.

## Development

```powershell
$env:PYTHONPATH = (Resolve-Path app).Path
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Tests use local fixtures and mocked account operations. The interface supports English and Dutch and remembers the selected language in the browser. The importer fetches category, difficulty, serving-unit and ingredient-unit options from the recipe's JSON language. Missing language falls back to `en-US`. Real-account import and device sync for this edition have yet to be verified. Changes to the unofficial web integration can affect compatibility.

## License and credits

The original importer code is provided under [Apache License 2.0](LICENSE).

The Smart payload builders include code from [Unofficial-Monsieur-Cuisine-MCP](https://github.com/pgreda/Unofficial-Monsieur-Cuisine-MCP), commit `ff490cee770916c5f2d0a2bcbc54a9c119a0581d`. Its source and original license are retained in [app/vendor](app/vendor). Installed dependencies retain their own licenses.
