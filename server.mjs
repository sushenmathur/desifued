// DESI FEUD relay: zero dependencies (Node 18+ built-ins only).
//   GET  /            player page (player.html)
//   GET  /host        host controller (desi-feud.html)
//   GET  /tv          TV view for the shared screen (tv.html): display only, never a player
//   GET  /api/hello   probe used by the host page to switch on live mode
//   GET  /api/events  Server-Sent Events: 'state', 'players', 'buzz'
//   POST /api/state   host → public game view (never contains unrevealed answers)
//   POST /api/join    player joins (auto-balanced into the smaller team)
//   POST /api/leave   player leaves
//   POST /api/buzz    face-off buzz; first valid buzz per buzzer id wins
//   POST /api/move    host moves a player to the other team
//   POST /api/kick    host removes a player
// Host-only POSTs require the x-host-pin header when HOST_PIN is set.
// One game per server process; state lives in memory (the host page is authoritative
// and re-sends its view whenever it reconnects).

import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { randomUUID, timingSafeEqual } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const DIR = path.dirname(fileURLToPath(import.meta.url));
const PORT = +process.env.PORT || 8080;
const HOST = process.env.HOST || '0.0.0.0';
const PIN = (process.env.HOST_PIN || '').trim();
const MAX_PLAYERS = 40;
const MAX_BODY = 64 * 1024;
const TEAMS = ['masala', 'tadka'];

const PAGES = { '/': 'player.html', '/play': 'player.html', '/host': 'desi-feud.html', '/tv': 'tv.html' };

let pub = null;              // latest public view from the host
let pubSeq = -Infinity;
const players = new Map();   // id → { id, name, team, joined }
const buzz = { id: null, winner: null };
const clients = new Set();   // { res, role, pid }

/* ---------- helpers ---------- */
function send(res, code, obj) {
  const body = JSON.stringify(obj);
  res.writeHead(code, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' });
  res.end(body);
}
function readJson(req) {
  return new Promise((resolve, reject) => {
    let size = 0; const chunks = [];
    req.on('data', c => { size += c.length; if (size > MAX_BODY) { reject(new Error('too large')); req.destroy(); } else chunks.push(c); });
    req.on('end', () => { try { resolve(chunks.length ? JSON.parse(Buffer.concat(chunks).toString('utf8')) : {}); } catch (e) { reject(e); } });
    req.on('error', reject);
  });
}
function isHost(req) {
  if (!PIN) return true;
  const got = Buffer.from(String(req.headers['x-host-pin'] || ''));
  const want = Buffer.from(PIN);
  return got.length === want.length && timingSafeEqual(got, want);
}
function cleanName(s) {
  return String(s || '').replace(/[\u0000-\u001f\u007f<>]/g, '').replace(/\s+/g, ' ').trim().slice(0, 20);
}
function online(id) { for (const c of clients) if (c.pid === id) return true; return false; }
function roster() {
  return [...players.values()].map(p => ({ id: p.id, name: p.name, team: p.team, online: online(p.id) }));
}
function smallerTeam() {
  const n = { masala: 0, tadka: 0 };
  for (const p of players.values()) n[p.team]++;
  if (n.masala === n.tadka) return TEAMS[Math.random() < 0.5 ? 0 : 1];
  return n.masala < n.tadka ? 'masala' : 'tadka';
}
function sse(c, event, data) { c.res.write('event: ' + event + '\ndata: ' + JSON.stringify(data) + '\n\n'); }
function broadcast(event, data) { for (const c of clients) sse(c, event, data); }
const pushPlayers = () => broadcast('players', roster());

/* ---------- routes ---------- */
async function api(req, res, url) {
  const p = url.pathname;

  if (req.method === 'GET' && p === '/api/hello') return send(res, 200, { app: 'desi-feud', pin: !!PIN });

  if (req.method === 'GET' && p === '/api/events') {
    res.writeHead(200, {
      'content-type': 'text/event-stream; charset=utf-8',
      'cache-control': 'no-store, no-transform',
      connection: 'keep-alive',
      'x-accel-buffering': 'no'
    });
    res.write('retry: 2000\n\n');
    const want = url.searchParams.get('role');
    const role = want === 'host' || want === 'tv' ? want : 'player';
    const pid = role === 'player' ? (url.searchParams.get('id') || null) : null;
    const c = { res, role, pid };
    clients.add(c);
    if (pub) sse(c, 'state', pub);
    if (buzz.winner) sse(c, 'buzz', { id: buzz.id, ...buzz.winner });
    if (pid && players.has(pid)) pushPlayers(); else sse(c, 'players', roster());
    req.on('close', () => { clients.delete(c); if (pid && players.has(pid)) pushPlayers(); });
    return;
  }

  if (req.method !== 'POST') return send(res, 404, { error: 'not found' });
  let body;
  try { body = await readJson(req); } catch (e) { return send(res, 400, { error: 'bad json' }); }

  switch (p) {
    case '/api/state': {
      if (!isHost(req)) return send(res, 401, { error: 'host pin required' });
      if (!body || typeof body !== 'object' || !Array.isArray(body.tiles)) return send(res, 400, { error: 'bad state' });
      const seq = +body.seq || 0;
      if (pub && body.gid === pub.gid && seq < pubSeq) return send(res, 200, { ok: true, stale: true });
      pub = body; pubSeq = seq;
      const bid = body.buzz && body.buzz.id;
      if (bid !== buzz.id) { buzz.id = bid || null; buzz.winner = null; }
      broadcast('state', pub);
      return send(res, 200, { ok: true });
    }
    case '/api/join': {
      const name = cleanName(body.name);
      if (!name) return send(res, 400, { error: 'Please enter your name' });
      let pl = body.id && players.get(String(body.id));
      if (pl) { pl.name = name; }
      else {
        if (players.size >= MAX_PLAYERS) return send(res, 409, { error: 'The game is full' });
        const id = body.id && /^[\w-]{8,64}$/.test(String(body.id)) ? String(body.id) : randomUUID();
        // A returning player (server restarted) keeps their team; new players balance the teams.
        const team = TEAMS.includes(body.team) && body.rejoin ? body.team : smallerTeam();
        pl = { id, name, team, joined: Date.now() };
        players.set(id, pl);
      }
      pushPlayers();
      return send(res, 200, { id: pl.id, name: pl.name, team: pl.team });
    }
    case '/api/leave': {
      if (players.delete(String(body.id))) pushPlayers();
      return send(res, 200, { ok: true });
    }
    case '/api/buzz': {
      const pl = players.get(String(body.id));
      if (!pl) return send(res, 403, { error: 'Join the game first' });
      const b = pub && pub.buzz;
      if (!b || !b.open || b.id !== body.buzzId || buzz.id !== b.id) return send(res, 200, { first: false, closed: true, winner: buzz.winner });
      if (Array.isArray(b.allowed) && !b.allowed.includes(pl.id)) return send(res, 403, { error: 'Only the two face-off players can buzz' });
      if (buzz.winner) return send(res, 200, { first: false, winner: buzz.winner });
      buzz.winner = { pid: pl.id, name: pl.name, team: pl.team };
      broadcast('buzz', { id: buzz.id, ...buzz.winner });
      return send(res, 200, { first: true, winner: buzz.winner });
    }
    case '/api/move': {
      if (!isHost(req)) return send(res, 401, { error: 'host pin required' });
      const pl = players.get(String(body.id));
      if (!pl || !TEAMS.includes(body.team)) return send(res, 400, { error: 'bad move' });
      pl.team = body.team;
      pushPlayers();
      return send(res, 200, { ok: true });
    }
    case '/api/kick': {
      if (!isHost(req)) return send(res, 401, { error: 'host pin required' });
      const id = String(body.id);
      players.delete(id);
      for (const c of clients) if (c.pid === id) sse(c, 'kicked', { id });
      pushPlayers();
      return send(res, 200, { ok: true });
    }
  }
  return send(res, 404, { error: 'not found' });
}

const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://x');
    if (url.pathname.startsWith('/api/')) return await api(req, res, url);
    if (req.method === 'GET' && url.pathname === '/healthz') return send(res, 200, { ok: true });
    const file = PAGES[url.pathname];
    if (req.method === 'GET' && file) {
      const html = await readFile(path.join(DIR, file));
      res.writeHead(200, { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer' });
      return res.end(html);
    }
    send(res, 404, { error: 'not found' });
  } catch (e) {
    if (!res.headersSent) send(res, 500, { error: 'server error' });
  }
});

// Keep SSE connections alive through proxies (cloud hosts drop idle streams).
// Players and TVs get a real event, so their pages can tell when the connection has silently died.
setInterval(() => { for (const c of clients) c.role === 'host' ? c.res.write(': ping\n\n') : sse(c, 'ping', 1); }, 20000).unref();

server.listen(PORT, HOST, () => {
  console.log(`DESI FEUD relay on http://${HOST === '0.0.0.0' ? 'localhost' : HOST}:${PORT}  (host: /host, players: /, TV: /tv)` + (PIN ? '  [HOST_PIN set]' : ''));
});
