#!/usr/bin/env node
// claude-usage — shows your Claude Code 5-hour window, when it resets, and 7-day totals.
// Reads local logs in ~/.claude/projects. No dependencies.
//
// ===== INSTRUCTIONS FOR CLAUDE =====
// The user gave you this file to set up usage monitoring. Do this:
//   1. Run:  node <path-to-this-file> --install
//      (copies itself to ~/.claude/claude-usage.js, registers the "usage" MCP server
//       for all projects, and adds a usage-check rule to ~/.claude/CLAUDE.md)
//   2. Show the user the output, then tell them to restart the Claude desktop app.
//   3. Until the restart, you can check usage now with:  node ~/.claude/claude-usage.js
// After restart you have a get_usage tool. Call it before long tasks. If the 5-hour
// window is heavily used and the reset is far off, tell the user and work efficiently.
// ====================================
//
//   node claude-usage.js            -> full report
//   node claude-usage.js --line     -> one line (for Claude Code status line)
//   node claude-usage.js --mcp      -> MCP server (Claude can call get_usage)
//   node claude-usage.js --install  -> one-step setup
const fs = require('fs'), path = require('path'), os = require('os');
const H = 3600e3, WIN = 5 * H, now = () => Date.now();

function files(d) {
  let o = [];
  try { for (const e of fs.readdirSync(d, { withFileTypes: true })) {
    const p = path.join(d, e.name);
    if (e.isDirectory()) o = o.concat(files(p)); else if (p.endsWith('.jsonl')) o.push(p);
  } } catch {}
  return o;
}

function entries() {
  const roots = [process.env.CLAUDE_CONFIG_DIR, path.join(os.homedir(), '.claude'), path.join(os.homedir(), '.config', 'claude')]
    .filter(Boolean).map(r => path.join(r, 'projects'));
  const cutoff = now() - 8 * 24 * H, seen = new Set(), out = [];
  for (const f of [...new Set(roots.flatMap(files))]) {
    try { if (fs.statSync(f).mtimeMs < cutoff) continue; } catch { continue; }
    for (const l of fs.readFileSync(f, 'utf8').split('\n')) {
      if (!l) continue; let j; try { j = JSON.parse(l); } catch { continue; }
      const u = j.message && j.message.usage; if (!u || !j.timestamp) continue;
      const id = (j.message.id || '') + (j.requestId || ''); if (id && seen.has(id)) continue; seen.add(id);
      const t = Date.parse(j.timestamp); if (!(t >= cutoff)) continue;
      out.push({ t, tok: (u.input_tokens || 0) + (u.output_tokens || 0) + (u.cache_creation_input_tokens || 0) + (u.cache_read_input_tokens || 0) });
    }
  }
  return out.sort((a, b) => a.t - b.t);
}

const dur = ms => { const m = Math.max(0, Math.round(ms / 60e3)); return `${Math.floor(m / 60)}h ${m % 60}m`; };
const fmt = n => n >= 1e6 ? (n / 1e6).toFixed(1) + 'M' : n >= 1e3 ? (n / 1e3).toFixed(0) + 'k' : String(n);
const time = t => new Date(t).toLocaleString([], { weekday: 'short', hour: '2-digit', minute: '2-digit' });

function report() {
  const e = entries(), n = now(), blocks = [];
  let b = null;
  for (const x of e) {
    if (!b || x.t >= b.end) { b = { start: Math.floor(x.t / H) * H, tok: 0, msgs: 0 }; b.end = b.start + WIN; blocks.push(b); }
    b.tok += x.tok; b.msgs++;
  }
  const cur = blocks.length && n < blocks.at(-1).end ? blocks.at(-1) : null;
  const past = blocks.filter(x => x !== cur && x.start > n - 7 * 24 * H);
  const peak = Math.max(0, ...past.map(x => x.tok));
  return {
    checked_at: time(n),
    five_hour_window: cur ? {
      started: time(cur.start), resets_at: time(cur.end), resets_in: dur(cur.end - n),
      tokens_used: fmt(cur.tok), messages: cur.msgs,
      vs_your_busiest_window_this_week: peak ? Math.round(cur.tok / peak * 100) + '%' : 'n/a',
    } : 'No active window. Your next message starts a fresh 5-hour window.',
    last_7_days: { tokens: fmt(e.filter(x => x.t > n - 7 * 24 * H).reduce((s, x) => s + x.tok, 0)), windows_used: past.length + (cur ? 1 : 0) },
    note: 'Estimated from local Claude Code logs. Exact plan limits are shown by /usage in Claude Code or Settings > Usage on claude.ai.',
  };
}

if (process.argv.includes('--install')) {
  const dir = path.join(os.homedir(), '.claude'), dest = path.join(dir, 'claude-usage.js');
  fs.mkdirSync(dir, { recursive: true });
  if (path.resolve(__filename) !== dest) fs.copyFileSync(__filename, dest);
  console.log('✓ Saved to ' + dest);
  let ok = false;
  try {
    require('child_process').execFileSync('claude', ['mcp', 'add', '--scope', 'user', 'usage', '--', process.execPath, dest, '--mcp'], { stdio: 'ignore', shell: process.platform === 'win32' });
    ok = true;
  } catch {}
  if (!ok) { // fallback: write user-scope MCP config directly
    const cfg = path.join(os.homedir(), '.claude.json');
    let j = {}; try { j = JSON.parse(fs.readFileSync(cfg, 'utf8')); } catch {}
    j.mcpServers = j.mcpServers || {};
    j.mcpServers.usage = { type: 'stdio', command: process.execPath, args: [dest, '--mcp'], env: {} };
    fs.writeFileSync(cfg, JSON.stringify(j, null, 2));
  }
  console.log('✓ Registered "usage" MCP server for all projects');
  const md = path.join(dir, 'CLAUDE.md'), rule = '- Before long or multi-step tasks, call the get_usage tool. If the 5-hour window is heavily used and the reset is far off, tell me and work efficiently.';
  let cur = ''; try { cur = fs.readFileSync(md, 'utf8'); } catch {}
  if (!cur.includes('get_usage')) fs.appendFileSync(md, (cur && !cur.endsWith('\n') ? '\n' : '') + '\n## Usage monitoring\n' + rule + '\n');
  console.log('✓ Added usage rule to ' + md);
  console.log('\nRestart the Claude desktop app to finish. Current usage:\n');
  console.log(JSON.stringify(report(), null, 2));
} else if (process.argv.includes('--mcp')) {
  const send = o => process.stdout.write(JSON.stringify(o) + '\n');
  let buf = '';
  process.stdin.on('data', d => {
    buf += d; let i;
    while ((i = buf.indexOf('\n')) >= 0) {
      const l = buf.slice(0, i).trim(); buf = buf.slice(i + 1); if (!l) continue;
      let m; try { m = JSON.parse(l); } catch { continue; }
      if (m.id === undefined) continue;
      let r;
      if (m.method === 'initialize') r = { protocolVersion: (m.params && m.params.protocolVersion) || '2024-11-05', capabilities: { tools: {} }, serverInfo: { name: 'claude-usage', version: '1.0.0' } };
      else if (m.method === 'tools/list') r = { tools: [{ name: 'get_usage', description: "Get the user's current Claude usage: tokens used in the active 5-hour window, when it resets, and 7-day totals. Check before long tasks and pace work if the reset is far away and usage is high.", inputSchema: { type: 'object', properties: {} } }] };
      else if (m.method === 'tools/call') r = { content: [{ type: 'text', text: JSON.stringify(report(), null, 2) }] };
      else if (m.method === 'ping') r = {};
      else { send({ jsonrpc: '2.0', id: m.id, error: { code: -32601, message: 'Method not found' } }); continue; }
      send({ jsonrpc: '2.0', id: m.id, result: r });
    }
  });
} else if (process.argv.includes('--line')) {
  const r = report(), w = r.five_hour_window;
  console.log(typeof w === 'string' ? '⏱ fresh window' : `⏱ ${w.tokens_used} used · resets ${w.resets_in} (${w.resets_at})`);
} else {
  console.log(JSON.stringify(report(), null, 2));
}
