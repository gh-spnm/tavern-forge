"""Balance simulator: lets a bot play the owner for a few nights and prints each night's summary.

Usage:
    pip install playwright && playwright install chromium
    python tools/sim.py solo 3 1.5
    (scenario: solo | one | onesmith | three, number of nights, seconds of bot reaction delay)
"""
import asyncio, json, sys, pathlib
from playwright.async_api import async_playwright

GAME = (pathlib.Path(__file__).resolve().parent.parent / "index.html").as_uri()
SC = sys.argv[1] if len(sys.argv) > 1 else "solo"
NIGHTS = int(sys.argv[2]) if len(sys.argv) > 2 else 3
DELAY = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
STAFF = {"solo": [], "one": ["cook"], "onesmith": ["smith"], "three": ["cook", "svc", "smith"]}[SC]


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 390, "height": 844})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.clock.install()
        await pg.goto(GAME)
        ev = pg.evaluate

        async def run(ms):
            await pg.clock.run_for(ms)

        await run(500)
        await pg.click("button[data-a=tutSkip]")
        await run(200)
        await ev("__tf.endNight()")
        await run(200)
        await ev("""(()=>{const S=__tf.S;S.night=1;S.gold=160;S.rep=20;S.exp=0;S.level=1;S.lastSum=null;
          const want=%s;S.cands=[];
          want.forEach(d=>{const sk={svc:2,cook:2,smith:2,herb:2,clean:2};sk[d]=6;
            S.cands.push({g:'m',name:'T'+d,hair:'#333',trait:'none',sk,spec:d,energy:100,assign:'auto',cost:0})})})()""" % json.dumps(STAFF))
        await ev("document.querySelector('#modal').hidden=true")
        await pg.click("nav [data-m=staff]")
        await run(200)
        await pg.click("#mb [data-a=stab][data-k=cands]")
        await run(200)
        for _ in STAFF:
            await pg.click("#mb button[data-a=hire]:not([disabled])")
            await run(100)
        await ev("__tf.bot(%s)" % DELAY)
        for _ in range(NIGHTS):
            await ev("__tf.night()")
            t = 0
            while t < 400:
                await run(10000)
                t += 10
                if await ev("__tf.S.phase==='day'"):
                    break
            d = await ev("__tf.S.lastSum")
            keys = ["night", "income", "goal", "served", "angry", "stars", "wages", "rent", "forge"]
            print(SC, {k: d[k] for k in keys} | {"gold": await ev("__tf.S.gold"), "lv": await ev("__tf.S.level")})
        print("errors:", errs[:3] or "none")
        await b.close()


asyncio.run(main())
