// token_accounting.mjs — parser de usage de transcripts Claude Code (JSONL)
// Uso: node token_accounting.mjs <dir-de-transcripts> [--json]
//
// Lee cada *.jsonl, suma message.usage por sesión y reporta los 4 campos
// (input / output / cache_creation / cache_read) + un "efectivo input-equivalente"
// con los ratios estructurales publicados de Anthropic:
//   cache_write = 1.25x  ·  cache_read = 0.10x  ·  input fresco = 1.0x
// La conversión a USD es CONFIGURABLE del architect (no se hardcodea precio aquí).
//
// Reutilizable por: experimento 0.1 (token amortization) y la pieza HEALTH->ledger.
import { readFileSync, readdirSync, statSync } from 'fs';
import { join } from 'path';

const CW_WEIGHT = 1.25;   // cache_creation_input_tokens
const CR_WEIGHT = 0.10;   // cache_read_input_tokens

export function aggregate(dir) {
  const files = readdirSync(dir).filter(f => f.endsWith('.jsonl'));
  const rows = [];
  const grand = { in: 0, out: 0, cw: 0, cr: 0, msgs: 0 };
  for (const f of files) {
    const p = join(dir, f);
    const s = { in: 0, out: 0, cw: 0, cr: 0, msgs: 0 };
    for (const ln of readFileSync(p, 'utf8').split('\n')) {
      if (!ln.trim()) continue;
      let o; try { o = JSON.parse(ln); } catch { continue; }
      const u = o?.message?.usage;
      if (!u) continue;
      s.in += u.input_tokens || 0;
      s.out += u.output_tokens || 0;
      s.cw += u.cache_creation_input_tokens || 0;
      s.cr += u.cache_read_input_tokens || 0;
      s.msgs++;
    }
    if (s.msgs === 0) continue;
    s.effInputEq = s.in + s.cw * CW_WEIGHT + s.cr * CR_WEIGHT;
    rows.push({ session: f.slice(0, 8), date: statSync(p).mtime.toISOString().slice(0, 10), ...s });
    for (const k of ['in', 'out', 'cw', 'cr', 'msgs']) grand[k] += s[k];
  }
  grand.effInputEq = grand.in + grand.cw * CW_WEIGHT + grand.cr * CR_WEIGHT;
  rows.sort((a, b) => a.date.localeCompare(b.date));
  return { rows, grand };
}

if (import.meta.url === `file://${process.argv[1].replace(/\\/g, '/')}`) {
  const dir = process.argv[2];
  const asJson = process.argv.includes('--json');
  const { rows, grand } = aggregate(dir);
  if (asJson) { console.log(JSON.stringify({ rows, grand }, null, 2)); }
  else {
    const k = n => (n / 1000).toFixed(0) + 'k';
    console.log('session   date        input   output  cacheWr  cacheRd  msgs  effInputEq');
    for (const r of rows)
      console.log(`${r.session}  ${r.date}  ${k(r.in).padStart(6)} ${k(r.out).padStart(7)} ${k(r.cw).padStart(7)} ${k(r.cr).padStart(8)} ${String(r.msgs).padStart(5)}  ${k(r.effInputEq).padStart(7)}`);
    console.log('---');
    console.log(`TOTAL in=${k(grand.in)} out=${k(grand.out)} cacheWr=${k(grand.cw)} cacheRd=${k(grand.cr)} effInputEq=${k(grand.effInputEq)} (+output ${k(grand.out)} aparte)`);
  }
}
