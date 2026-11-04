/**
 * Minimal receiver for the Apify "run finished" webhook. Node.js 18 or later, no dependencies.
 *
 *   APIFY_TOKEN=... WEBHOOK_SECRET=some-long-random-string node receiver.mjs
 *
 * In Apify Console, open the Actor or task > Integrations > add an HTTP webhook with the event
 * ACTOR.RUN.SUCCEEDED and the URL
 *   https://your-host.example.com/apify-webhook?secret=some-long-random-string
 *
 * What it relies on (https://docs.apify.com/platform/integrations/webhooks/actions):
 * - The default payload is {userId, createdAt, eventType, eventData, resource}.
 *   For Actor run events, `resource` is the Get Actor run object, which has `id`, `status`
 *   and `defaultDatasetId`; `eventData` has `actorId` and `actorRunId`.
 * - Apify sends the header X-Apify-Webhook-Dispatch-Id and may deliver the same call more than
 *   once, so the handler is idempotent.
 * - Requests time out after 2 minutes and non-2xx answers are retried, so the receiver answers
 *   200 first and fetches the dataset afterwards.
 * - The secret in the URL is the way the docs recommend to make sure only Apify calls you.
 */
import { createServer } from 'node:http';
import { timingSafeEqual } from 'node:crypto';

const { APIFY_TOKEN, WEBHOOK_SECRET, PORT = '8787' } = process.env;
if (!APIFY_TOKEN || !WEBHOOK_SECRET) {
  console.error('Set APIFY_TOKEN and WEBHOOK_SECRET in the environment.');
  process.exit(1);
}

const seenDispatches = new Set(); // Use a database or cache in production.

function secretMatches(given) {
  const a = Buffer.from(String(given || ''));
  const b = Buffer.from(WEBHOOK_SECRET);
  return a.length === b.length && timingSafeEqual(a, b);
}

async function fetchDatasetItems(datasetId) {
  // GET /v2/datasets/{datasetId}/items (https://docs.apify.com/api/v2/dataset-items-get)
  const url = `https://api.apify.com/v2/datasets/${encodeURIComponent(datasetId)}/items?format=json&clean=true`;
  const res = await fetch(url, { headers: { Authorization: `Bearer ${APIFY_TOKEN}` } });
  if (!res.ok) throw new Error(`Dataset request failed: HTTP ${res.status}`);
  return res.json();
}

async function handleRun(payload) {
  const run = payload.resource || {};
  if (payload.eventType !== 'ACTOR.RUN.SUCCEEDED' || !run.defaultDatasetId) {
    console.log(`Ignored event ${payload.eventType} for run ${run.id}`);
    return;
  }
  const items = await fetchDatasetItems(run.defaultDatasetId);
  console.log(`Run ${run.id} of Actor ${payload.eventData?.actorId}: ${items.length} items`);
  // Replace this with your own logic: save to a database, post to Slack, and so on.
  if (items.length > 0) console.log(JSON.stringify(items[0], null, 2));
}

const server = createServer((req, res) => {
  const url = new URL(req.url, 'http://localhost');
  if (req.method !== 'POST' || url.pathname !== '/apify-webhook') {
    res.writeHead(404).end();
    return;
  }
  if (!secretMatches(url.searchParams.get('secret'))) {
    res.writeHead(401).end();
    return;
  }

  const chunks = [];
  let size = 0;
  req.on('data', (chunk) => {
    size += chunk.length;
    if (size > 1_000_000) req.destroy(); // The default payload is a few kilobytes.
    else chunks.push(chunk);
  });
  req.on('end', () => {
    let payload;
    try {
      payload = JSON.parse(Buffer.concat(chunks).toString('utf8'));
    } catch {
      res.writeHead(400).end('Invalid JSON');
      return;
    }
    res.writeHead(200).end('OK'); // Answer first; Apify waits at most 2 minutes.

    const dispatchId = req.headers['x-apify-webhook-dispatch-id'];
    if (dispatchId && seenDispatches.has(dispatchId)) return;
    if (dispatchId) seenDispatches.add(dispatchId);

    handleRun(payload).catch((err) => console.error(`Run ${payload.resource?.id}: ${err.message}`));
  });
});

server.listen(Number(PORT), () => console.log(`Listening on http://localhost:${PORT}/apify-webhook`));
