'use strict';
const button = document.getElementById('send');
const status = document.getElementById('status');
button.onclick = async () => {
  const match = /^(\d{1,5}):([A-Za-z0-9_-]{43})$/.exec(document.getElementById('code').value.trim());
  if (!match || Number(match[1]) < 1 || Number(match[1]) > 65535) {
    status.textContent = 'Copy the full pairing code from the importer.';
    return;
  }
  button.disabled = true;
  try {
    const scoped = (await chrome.cookies.getAll({url: 'https://www.monsieur-cuisine.com/proxy-api'}))
      .filter(cookie => !cookie.partitionKey);
    if (!scoped.some(cookie => cookie.name.startsWith('wordpress_logged_in_'))) {
      status.textContent = 'Sign in to Monsieur Cuisine and reopen this extension.';
      return;
    }
    // Send only cookies scoped to the recipe endpoint, including service cookies.
    const response = await fetch('http://127.0.0.1:' + match[1] + '/api/browser-session', {
      method:'POST', headers:{'Content-Type':'application/json','X-Importer-Token':match[2]},
      body: JSON.stringify({cookies: scoped})
    });
    const result = await response.json();
    status.textContent = response.ok ? 'Session sent. Check the connection status in the importer.' : result.error;
  } catch {
    status.textContent = 'Start the local importer and check the pairing code.';
  } finally { button.disabled = false; }
};
