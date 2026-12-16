// Worker Cloudflare : plage d'allumage de la machine Fly MobileWallet.
// 08:00 UTC (9 h Cameroun)  : rallume, avec arrêt auto si inactive
//                             (redémarre sur trafic entrant).
// 14:00 UTC (15 h Cameroun) : éteint, mais se rallume tout seul si une requête
//                             arrive (paiement, webhook pawaPay), puis se rendort.
// Secret FLY_API_TOKEN absent = ne fait RIEN (inactif tant qu'il n'est pas posé).
const API = 'https://api.machines.dev/v1';
const OFF_CRON = '0 14 * * *'; // doit correspondre au cron d'extinction déclaré dans Cloudflare

async function fly(env, method, path, body) {
  const res = await fetch(`${API}/apps/${env.FLY_APP}${path}`, {
    method,
    headers: { Authorization: `Bearer ${env.FLY_API_TOKEN}`, 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  });
  const text = await res.text();
  if (!res.ok) throw new Error(`${method} ${path} -> ${res.status} ${text}`);
  return text ? JSON.parse(text) : null;
}

async function setAuto(env, m, autostart, autostop) {
  const config = { ...m.config, services: (m.config.services || []).map(s => ({ ...s, autostart, autostop })) };
  await fly(env, 'POST', `/machines/${m.id}`, { config, skip_launch: true });
}

const sleep = ms => new Promise(r => setTimeout(r, ms));

// Le changement de config fait remplacer la machine par Fly (~2 s) : un start
// envoyé pendant ce temps est refusé (412 « machine getting replaced »).
// Attente 5 s, puis nouvel essai toutes les 5 s pendant 1 min.
async function startWithRetry(env, id) {
  const deadline = Date.now() + 60_000;
  for (let attempt = 1; ; attempt++) {
    await sleep(5_000);
    try {
      await fly(env, 'POST', `/machines/${id}/start`);
      console.log(`[fly-night] start ${id} ✓ (essai ${attempt})`);
      return;
    } catch (e) {
      console.log(`[fly-night] start ${id} essai ${attempt} ❌ ${e.message}`);
      if (Date.now() >= deadline) return;
    }
  }
}

async function run(env, action) {
  if (!env.FLY_API_TOKEN) {
    console.log(`[fly-night] ${action} ignoré : FLY_API_TOKEN absent`);
    return;
  }
  const machines = await fly(env, 'GET', '/machines');
  for (const m of machines) {
    if (action === 'off') {
      // Réveil automatique gardé la nuit : un paiement ne doit jamais échouer faute de machine.
      await setAuto(env, m, true, 'stop');
      await fly(env, 'POST', `/machines/${m.id}/stop`).catch(e => console.log(`[fly-night] stop ${m.id}: ${e.message}`));
    } else {
      await setAuto(env, m, true, 'stop');
      await startWithRetry(env, m.id);
    }
    console.log(`[fly-night] ${action} ✓ ${m.id}`);
  }
}

export default {
  async scheduled(event, env) {
    await run(env, event.cron === OFF_CRON ? 'off' : 'on');
  },
};
