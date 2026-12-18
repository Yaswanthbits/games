import asyncio, sys
from playwright.async_api import async_playwright
URL = 'file:///home/claude/pack-breaker/index.html'

BOT = '''([level, sa, sp, seed]) => {
  let s = seed; const R = () => { s = (s * 1664525 + 1013904223) % 4294967296; return s / 4294967296; };
  const N = () => Math.sqrt(-2 * Math.log(R() + 1e-9)) * Math.cos(2 * Math.PI * R());
  const pb = packBreaker, S = pb.S;
  S.tokens = S.maxTokens; S.level = level; S.tier = Math.min(3, Math.floor((level - 1) / 5));
  pb.toTitle(); pb.startHunt();
  const G = pb.G, h = G.hunter;
  let guard = 0; while (G.state === 'enter' && guard++ < 3000) pb.step(1);
  // coarse first-contact solver: does a throw at (d,p) hit mark `label` on beast `a` first?
  function solve(a, w) {
    let best = null;
    for (let d = -10; d <= 76; d += 2) for (let p = 0.12; p <= 1.0001; p += 0.04) {
      h.aimA = d * Math.PI / 180; h.aimP = p; const g = pb.held(), v = 320 + 1030 * p;
      let x = h.x + g.tip[0], y = h.y + g.tip[1], vx = v * Math.cos(h.aimA), vy = -v * Math.sin(h.aimA);
      for (let t = 0; t < 3; t += 1 / 120) {
        vx += G.wind / 120; vy += 1500 / 120; x += vx / 120; y += vy / 120;
        const hit = pb.hitAny(x, y, vx, vy);
        if (hit) { if (hit.a === a && hit.w === w && (!best || t < best.t)) best = { d, p, t }; break; }
        if (y > 600) break;
      }
    }
    return best;
  }
  let t = 0, next = 0.8;
  while (G.state === 'play' && t < 150) {
    pb.step(1); t += 1 / 60;
    if (t < next || G.spearsLeft <= 0) continue;
    const order = G.order; if (!order.length) break;
    const L = order.find(a => a.leader);
    let cands = [];
    const close = order.find(a => !a.leader && a.x + a.sp.front * a.s - 235 < 220);
    if (close) cands.push(close);
    else if (L && R() < 0.5) cands.push(L);
    for (const a of order) if (!cands.includes(a)) cands.push(a);
    let shot = null;
    for (const a of cands) {
      if (a.mode === 'tele' || (a.mode === 'act' && !(a.sp.key === 'mammoth' && a.rear > 0.75))) continue;
      const open = a.wps.map((w, i) => [w, i]).filter(([w, i]) => w.rear ? a.rear > 0.75 : (!a.flicker || Math.sin(G.t * 1.75 + i * 2.2 + a.s * 3) > (a.leader ? -0.6 : -0.3)));
      open.sort(() => R() - 0.5);
      for (const [w] of open) {
        const saved = order.map(b => b.x); for (const b of order) if (b.mode === 'walk') b.x -= b.speed * (1 - 0.3 * b.hob) * 0.7;
        const sol = solve(a, w); order.forEach((b, i) => b.x = saved[i]);
        if (sol) { shot = sol; break; }
      }
      if (shot) break;
    }
    if (!shot) { next = t + 0.3; continue; }
    h.reload = 0; pb.throwAt(shot.d + N() * sa, Math.min(1, Math.max(0.05, shot.p + N() * sp)));
    next = t + 1.7;
  }
  guard = 0; while (G.state === 'play' && guard++ < 1500) pb.step(1);
  const Lb = G.pack.find(q => q.leader); return { why: G.state === 'won' ? 'won' : (G.reason || (G.culprit ? G.culprit.role : '?')), lhp: Lb ? Math.round(Lb.hp / Lb.maxHp * 100) : -1, won: G.state === 'won', crits: G.crits, legs: G.legs, body: G.body, thrown: G.thrown, spears: G.cfg.spears, secs: Math.round(t), n: G.cfg.members.length };
}'''

async def main():
    levels = [int(x) for x in sys.argv[1].split(',')] if len(sys.argv) > 1 else [1, 2, 3, 4, 5, 6, 8, 10, 11, 13, 15]
    trials = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        pg = await (await b.new_context(viewport={'width': 1280, 'height': 720})).new_page()
        await pg.route('**/fonts.g*/**', lambda r: r.abort())
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL, wait_until='domcontentloaded'); await pg.evaluate('localStorage.clear()')
        await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(400)
        for skill, sa, sp in [('steady', 1.5, 0.02), ('average', 3.0, 0.04)]:
            for lvl in levels:
                rs = [await pg.evaluate(BOT, [lvl, sa, sp, 4242 + k * 131 + lvl * 7]) for k in range(trials)]
                w = sum(r['won'] for r in rs)
                print('   ', [(r['why'], r['lhp']) for r in rs]); print(f"{skill:8s} hunt {lvl:2d} ({rs[0]['n']} beasts, {rs[0]['spears']} spears): wins {w}/{trials}  vital {sum(r['crits'] for r in rs)/trials:.1f}  legs {sum(r['legs'] for r in rs)/trials:.1f}  body {sum(r['body'] for r in rs)/trials:.1f}  thrown {sum(r['thrown'] for r in rs)/trials:.1f}  secs {sum(r['secs'] for r in rs)/trials:.0f}", flush=True)
        print('page errors:', errs)
        await b.close()
asyncio.run(main())
