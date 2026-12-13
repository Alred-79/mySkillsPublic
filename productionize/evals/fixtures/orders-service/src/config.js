const fs = require('fs');

// Runtime config is fetched from a config service and hot-reloaded, on a DIFFERENT path
// than code deploys: it lands instantly, globally, with no canary and no staging.

function loadConfig() {
  const raw = fs.readFileSync(process.env.CONFIG_PATH || '/etc/orders/config.json', 'utf8');
  return JSON.parse(raw);
}

// applied on every hot reload
let current = loadConfig();
function reload() {
  current = loadConfig();
}

module.exports = { loadConfig, reload, get: () => current };
