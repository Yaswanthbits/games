import asyncio, json, os
from playwright.async_api import async_playwright

URL = 'file:///home/claude/pack-breaker/index.html'
OUT = '/home/claude/tests/pshots'
os.makedirs(OUT, exist_ok=True)

async def new_page(browser, w, h, errors, mobile=False):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1, has_touch=mobile, is_mobile=mobile)
    page = await ctx.new_page()
    await page.route('**/fonts.g*/**', lambda r: r.abort())
    page.on('pageerror', lambda e: errors.append('PAGEERROR ' + str(e)))
    page.on('console', lambda m: errors.append(f'CONSOLE {m.type}: {m.text}') if m.type in ('error', 'warning') and 'Failed to load resource' not in m.text else None)
    await page.goto(URL, wait_until='domcontentloaded')
    await page.wait_for_timeout(500)
    return ctx, page

STATE = '''() => { const G = packBreaker.G, S = packBreaker.S;
  return {state: G.state, level: G.level, spearsLeft: G.spearsLeft, crits: G.crits, body: G.body, legs: G.legs, thrown: G.thrown,
    pack: G.pack.map(a => ({role: a.role, hp: Math.round(a.hp), alive: a.alive, flee: a.flee, x: Math.round(a.x), mode: a.mode, hob: a.hob})),
    tokens: S.tokens, sLevel: S.level, tier: S.tier, wall: S.wall.length} }'''

async def state(page): return await page.evaluate(STATE)

async def freeze(page):
    await page.evaluate('() => { const G = packBreaker.G; G.cfg.specials = false; for (const a of G.pack) { a.speed = 0; a.flicker = false; } }')

SHOOT = '''([who, label]) => { const pb = packBreaker, G = pb.G;
  const a = who === 'leader' ? G.pack.find(b => b.leader && b.alive) : G.order[0]; if (!a) return null;
  const w = a.wps.find(x => x.label === label) || a.wps[0]; const pos = pb.l2w(a, w.x, w.y);
  const sol = pb.solve(pos.x, pos.y, w.label, a) || pb.solve(pos.x, pos.y);
  G.hunter.reload = 0; pb.throwAt(sol.deg, sol.p); return {label: w.label, sol}; }'''

async def shoot(page, who='front', label='Heart', wait=1700):
    r = await page.evaluate(SHOOT, [who, label]); await page.wait_for_timeout(wait); return r

async def setlevel(page, lvl, tier=None):
    t = f'Math.min(3, Math.floor(({lvl}-1)/5))' if tier is None else str(tier)
    await page.evaluate(f'() => {{ const S = packBreaker.S; S.tokens = S.maxTokens; S.level = {lvl}; S.tier = {t}; packBreaker.toTitle(); }}')
    await page.wait_for_timeout(250)

async def start(page):
    await page.click('#bStart'); await page.wait_for_timeout(3200)

async def leave(page):
    await page.evaluate("() => { document.getElementById('bPause').click(); document.getElementById('bQuit').click(); document.getElementById('bLeave').click(); }")
    await page.wait_for_timeout(250)

async def main():
    errors = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        ctx, page = await new_page(browser, 1280, 720, errors)
        await page.evaluate('() => localStorage.clear()'); await page.reload(wait_until='domcontentloaded'); await page.wait_for_timeout(600)
        await page.screenshot(path=f'{OUT}/01_title.png')

        # hunt 1: single goat
        await start(page); s = await state(page); print('h1', s); assert s['state'] == 'play' and s['tokens'] == 4
        await page.mouse.move(700, 400); await page.mouse.down(); await page.mouse.move(560, 520, steps=8); await page.wait_for_timeout(120)
        await page.screenshot(path=f'{OUT}/02_aim.png'); await page.mouse.up(); await page.wait_for_timeout(1500)
        await freeze(page)
        for k in range(8):
            s = await state(page)
            if s['state'] != 'play': break
            await shoot(page, 'front', 'Heart' if k % 2 == 0 else 'Spine')
            if k == 0: await page.screenshot(path=f'{OUT}/03_hit.png')
        await page.wait_for_timeout(2300); s = await state(page); print('h1 end', s)
        await page.screenshot(path=f'{OUT}/04_win.png')
        assert s['state'] == 'won' and s['tokens'] == 5 and s['wall'] == 1 and s['sLevel'] == 2, s

        # hunt 2: pack of adult + young; also a leg shot
        await page.click('#bNext'); await page.wait_for_timeout(3200); await freeze(page)
        s = await state(page); print('h2', s); assert len(s['pack']) == 2
        await page.screenshot(path=f'{OUT}/05_pack2.png')
        legres = await page.evaluate('''() => { const pb = packBreaker, G = pb.G, h = G.hunter; let found = null;
            for (let d = -14; d <= 20 && !found; d += 1) for (let p = 0.3; p <= 1.0001 && !found; p += 0.02) {
              h.aimA = d*Math.PI/180; h.aimP = p; const g = pb.held(), v = 320 + 1030*p;
              let x = h.x + g.tip[0], y = h.y + g.tip[1], vx = v*Math.cos(h.aimA), vy = -v*Math.sin(h.aimA);
              for (let t = 0; t < 3; t += 1/240) { vy += 1500/240; x += vx/240; y += vy/240; const hit = pb.hitAny(x, y, vx, vy);
                if (hit) { if (hit.leg) found = {deg: d, p}; break; } if (y > 600) break; } }
            if (found) { h.reload = 0; pb.throwAt(found.deg, found.p); } return found; }''')
        await page.wait_for_timeout(1500); s = await state(page); print('after leg shot', legres, s['legs'], s['body'], [b['hob'] for b in s['pack']])
        for k in range(14):
            s = await state(page)
            if s['state'] != 'play': break
            await shoot(page, 'front', 'Heart' if k % 2 == 0 else 'Spine', 1500)
        await page.wait_for_timeout(2300); s = await state(page); print('h2 end', s); assert s['state'] == 'won', s

        # leader hunt (5): kill the leader by lobbing onto its spine; escorts should flee
        await setlevel(page, 5); await page.screenshot(path=f'{OUT}/06_title_leader.png')
        await start(page); await freeze(page); s = await state(page); print('h5', s)
        await page.screenshot(path=f'{OUT}/07_leader_hunt.png')
        for k in range(12):
            s = await state(page)
            if s['state'] != 'play': break
            r = await shoot(page, 'leader', 'Spine' if k % 2 == 0 else 'Lungs', 1500)
            if k == 0: print('leader shot', r)
        await page.wait_for_timeout(300); await page.screenshot(path=f'{OUT}/08_pack_breaks.png')
        await page.wait_for_timeout(2200); s = await state(page); print('h5 end', s)
        await page.screenshot(path=f'{OUT}/09_leader_win.png')
        assert s['state'] == 'won' and s['tier'] == 1, s

        # lose: front beast reaches the camp
        await page.click('#bNext'); await page.wait_for_timeout(3200)
        await page.evaluate('() => { const a = packBreaker.G.order[0]; a.x = 250 - a.sp.front*a.s; }')
        await page.wait_for_timeout(1600); await page.screenshot(path=f'{OUT}/10_attack.png')
        await page.wait_for_timeout(1800); s = await state(page); print('lose', s); await page.screenshot(path=f'{OUT}/11_lose.png')
        assert s['state'] == 'lost', s

        # out of spears -> pack charges
        await page.click('#bRetry'); await page.wait_for_timeout(3200)
        await page.evaluate('() => { packBreaker.G.spearsLeft = 1; packBreaker.throwAt(8, 0.12); }')
        await page.wait_for_timeout(4000); s = await state(page); print('spears out', s['state']); assert s['state'] == 'lost'

        # tokens empty / rekindle
        await page.click('#bMenuL'); await page.wait_for_timeout(200)
        await page.evaluate('() => { packBreaker.S.tokens = 0; packBreaker.S.regenAt = Date.now() - 5*60000; }')
        await page.wait_for_timeout(300); print('start disabled:', await page.evaluate("() => document.getElementById('bStart').disabled"))
        await page.evaluate('() => { packBreaker.S.regenAt = Date.now() - 31*60000; }'); await page.wait_for_timeout(300)
        s = await state(page); print('after 31 min tokens', s['tokens']); assert s['tokens'] == 1

        # species & leader views
        for lvl, name in [(2, 'goat_pack'), (4, 'goat_3'), (7, 'tiger_pack'), (10, 'tiger_leader'), (11, 'mammoth'), (12, 'mammoth_pack'), (15, 'mammoth_leader')]:
            await setlevel(page, lvl); await start(page); await freeze(page)
            s = await state(page); print(name, 'spears', s['spearsLeft'], [(b['role'], b['hp']) for b in s['pack']])
            await page.screenshot(path=f'{OUT}/12_{name}.png')
            if name == 'mammoth':
                await page.evaluate("() => { const a = packBreaker.G.order[0]; a.mode = 'tele'; a.mt = 0; }")
                await page.wait_for_timeout(1200); await page.screenshot(path=f'{OUT}/13_mammoth_rear.png')
            await leave(page)
        await setlevel(page, 16); await page.screenshot(path=f'{OUT}/14_title_wall.png')
        await ctx.close()

        for (w, h, tag, mob) in [(844, 390, 'phone_land', True), (700, 820, 'pane', False)]:
            ctx, page = await new_page(browser, w, h, errors, mob)
            await page.evaluate("() => { localStorage.clear(); }"); await page.reload(wait_until='domcontentloaded'); await page.wait_for_timeout(600)
            await page.screenshot(path=f'{OUT}/20_{tag}_title.png')
            await page.evaluate("() => { const S = packBreaker.S; S.level = 5; packBreaker.toTitle(); document.getElementById('bStart').click(); }")
            await page.wait_for_timeout(3300); await page.screenshot(path=f'{OUT}/21_{tag}_play.png')
            await ctx.close()
        await browser.close()
    print('ERRORS:', json.dumps(errors, indent=1))

asyncio.run(main())
