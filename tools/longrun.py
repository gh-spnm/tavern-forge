"""Long autoplay run with invariant checks (stuck customers/staff, NaN, negative stock, ghost slots, nights that never end).
Usage: python tools/longrun.py NIGHTS [START_NIGHT]   e.g. python tools/longrun.py 10   or   python tools/longrun.py 10 12 (starts with a full 7-floor tower)
Lines starting with !! are problems."""
import asyncio,json,sys,time,pathlib
GAME=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
from playwright.async_api import async_playwright
NIGHTS=int(sys.argv[1]) if len(sys.argv)>1 else 21
START=int(sys.argv[2]) if len(sys.argv)>2 else 1
CHECK="""(()=>{const T=window.__tf,S=T.S,V=[];const now=performance.now();window.__ck=window.__ck||{c:{},a:{}};const ck=window.__ck;
 if(!isFinite(S.gold))V.push('gold NaN');for(const k in S.inv){if(!(S.inv[k]>=0)||S.inv[k]%1)V.push('inv '+k+'='+S.inv[k])}
 if(!(S.rep>=0&&S.rep<=100))V.push('rep '+S.rep);
 T.customers.forEach(c=>{if(!isFinite(c.x)||!isFinite(c.y))V.push('cust NaN '+c.kind+c.st);const key=c.id+':'+c.st;if(!ck.c[c.id]||ck.c[c.id].k!==key)ck.c[c.id]={k:key,t:T.S.night*1000+0,since:window.__gt};else if(c.st!=='sleep'&&window.__gt-ck.c[c.id].since>160)V.push('stuck cust '+c.kind+' '+c.st+' f'+c.floor+' '+Math.round(window.__gt-ck.c[c.id].since)+'s')});
 T.agents.forEach(a=>{if(!isFinite(a.x)||!isFinite(a.y))V.push('agent NaN');const key=a.id+':'+(a.task?a.task.i+':'+(a.task.keys||[]).join(','):'idle')+':'+(a.riding?'r':'');if(!ck.a[a.id]||ck.a[a.id].k!==key)ck.a[a.id]={k:key,since:window.__gt};else if(a.task&&window.__gt-ck.a[a.id].since>70&&!(a.task.steps[a.task.i]||{}).rest)V.push('stuck agent '+(a.ref?a.ref.name+'/'+a.ref.duty:'owner')+' step'+a.task.i+' '+(a.task.keys||[]).join(','))});
 const W=T.W;[...W.fq,...W.aq,...W.dummies,...W.tubs,...W.seats].forEach(q=>{if(q.c&&!T.customers.includes(q.c))V.push('ghost slot '+q.id)});
 W.tables.forEach(t=>{if(t.cust&&!T.customers.includes(t.cust))V.push('ghost table '+t.id)});
 W.beds.forEach(b=>{if(b.guest&&!T.customers.includes(b.guest))V.push('ghost bed '+b.id)});
 S.floors.forEach(f=>{if(f.type==='alch'&&!(f.stock>=0&&f.stock<=4+2*f.lvl))V.push('stock '+f.stock);if(f.type==='bath'&&!(f.heat>=0&&f.heat<=100))V.push('heat '+f.heat)});
 return V})()"""
DAY="""(()=>{const T=window.__tf,S=T.S,log=[];const click=(sel)=>{const b=document.querySelector(sel);if(b&&!b.disabled){b.click();return true}return false};
 const open=m=>{document.querySelector('#modal').hidden=true;document.querySelector('nav [data-m='+m+']')?.click()};
 // build next room
 open('build');click('#mb [data-a=btab][data-k=new]');for(const k of ['inn','alch','train','bath','stage']){if(click('#mb [data-a=build][data-k='+k+']')){log.push('build '+k);break}}
 // upgrade floors (cheap ones)
 click('#mb [data-a=btab][data-k=up]');for(let f=0;f<S.floors.length;f++){if(S.gold>900&&click('#mb [data-a=upF][data-k="'+f+'"]'))log.push('upF '+f)}
 // hire up to 6
 open('staff');click('#mb [data-a=stab][data-k=cands]');if(S.staff.length<6&&S.gold>300&&click('#mb button[data-a=hire]:not([disabled])'))log.push('hire');
 // equipment: buy cheapest if rich
 if(S.gold>600){open('decor');const bs=[...document.querySelectorAll('#mb [data-a=ef]')];for(const b of bs){b.click();const e=document.querySelector('#mb [data-a=eq]:not([disabled])');if(e&&S.gold>600){e.click();log.push('eq')}}}
 // owner room
 if(S.gold>1500){document.querySelector('#modal').hidden=true;window.__tf_openHome&&0}
 // branch
 open('branch');if(click('#mb [data-a=bropen]:not([disabled])'))log.push('branch!');if(click('#mb [data-a=brup]:not([disabled])'))log.push('brup');
 open('events');
 document.querySelector('#modal').hidden=true;return log})()"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch()
    pg=await b.new_page(viewport={'width':390,'height':844})
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m: errs.append('console:'+m.text) if m.type=='error' and 'fonts' not in m.text and 'ERR_' not in m.text else None)
    await pg.clock.install()
    await pg.goto(GAME)
    ev=pg.evaluate
    async def run(ms): await pg.clock.run_for(ms)
    await run(500);await pg.click('button[data-a=tutSkip]');await run(200)
    if START>1:
      await ev("__tf.endNight()")
      await ev(f"(()=>{{const S=__tf.S;S.night={START};S.gold=6000;S.level=10;S.rep=70;S.exp=0}})()")
      for k in ['inn','alch','train','bath','stage']:
        await ev(f"__tf.open('build');document.querySelector('#mb [data-a=build][data-k={k}]')?.click()")
      await ev("""(()=>{const S=__tf.S;S.cands=[];['cook','svc','smith','herb','clean','svc'].forEach((d,i)=>{const sk={svc:2,cook:2,smith:2,herb:2,clean:2};sk[d]=6;S.cands.push({g:i%2?'m':'f',name:'L'+i,hair:'#333',trait:'none',sk,spec:d,energy:100,assign:'auto',cost:0})})})()""")
      await ev("__tf.open('staff');document.querySelector('#mb [data-a=stab][data-k=cands]').click()")
      for i in range(6): await ev("document.querySelector('#mb button[data-a=hire]:not([disabled])')?.click()")
      await ev("document.querySelector('#modal').hidden=true;__tf.night()")
    await ev("window.__gt=0;__tf.bot(1.4)")
    allv={}
    t0=time.time()
    for n in range(NIGHTS):
      if n>0 or START>1 and False:
        lg=await ev(DAY);await ev("__tf.night()")
      else: lg=[]
      gt=0;V=set()
      while True:
        await run(5000);gt+=5;await ev(f"window.__gt=(window.__gt||0)+5")
        for v in await ev(CHECK): V.add(v)
        if await ev("__tf.S.phase==='day'"):break
        if gt>420:V.add('NIGHT TOO LONG phase='+await ev("__tf.S.phase")+' cust='+await ev("JSON.stringify(__tf.customers.map(c=>c.kind+':'+c.st))")+' MG='+str(await ev("!!__tf.MG")));break
      d=await ev("__tf.S.lastSum")
      info={k:d[k] for k in ['night','income','goal','served','angry','stars']} if d else None
      print(f"N{n+1} {gt}s",info,'gold',await ev("__tf.S.gold"),'lv',await ev("__tf.S.level"),'rep',await ev("Math.round(__tf.S.rep)"),'fl',await ev("__tf.S.floors.length"),'staff',await ev("__tf.S.staff.length"),'day:',lg,flush=True)
      if d: print('   fest',d.get('fest'),'mis',d.get('mis'),'br',d.get('brInc'),'inv',await ev("JSON.stringify(__tf.S.inv)"),flush=True)
      for v in V: print('   !!',v,flush=True)
      if errs: print('   ERRS',errs[:5],flush=True);errs.clear()
    await pg.screenshot(path='/tmp/rt/long_end.png')
    print('done',round(time.time()-t0),'s')
    await b.close()
asyncio.run(main())
