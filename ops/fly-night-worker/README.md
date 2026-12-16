# fly-night-worker (Cloudflare)

Plage d'allumage de la machine Fly `mobilwallet-backend` (9 h – 15 h Cameroun), déclenchée par Cloudflare
(à la minute près, contrairement aux crons GitHub qui prennent des heures de retard).

- `0 8 * * *` UTC (9 h Cameroun) : autostart on + autostop `stop` + démarrage. La
  machine s'arrête ensuite d'elle-même quand elle est inactive et redémarre sur
  trafic entrant. Le démarrage attend 5 s puis réessaie toutes les 5 s pendant
  1 min (Fly refuse le start, 412, pendant les ~2 s où il applique la nouvelle config).
- `0 14 * * *` UTC (15 h Cameroun) : arrêt, autostart gardé : une requête (paiement,
  webhook pawaPay) rallume la machine, qui se rendort quand elle est inactive.

⚠️ `OFF_CRON` dans `worker.js` doit être identique au cron d'extinction déclaré dans
Cloudflare (Workers > fly-night-worker > Settings > Triggers).

Variable `FLY_APP = mobilwallet-backend`. Secret `FLY_API_TOKEN` (jeton Fly dédié) :
**absent = le Worker ne fait rien**. Le poser dans Cloudflare : Workers > fly-night-worker
> Settings > Variables and Secrets.
