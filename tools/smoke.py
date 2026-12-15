#!/usr/bin/env python3
"""Quick check of the app in a headless browser: every page opens without a script error, and the main flows work.

    python3 tools/smoke.py            # about 20 seconds; no AI is asked (answers are made up)
    python3 tools/smoke.py --local    # also one real check with Local AI (Ollama must be running; ~30 s more)
    python3 tools/smoke.py --shots    # also save screenshots in /tmp/vocab500-shots

Needs a Chromium-based browser (Brave, Chrome, Chromium) and the websocket-client package (pip install websocket-client).
It serves this folder on 127.0.0.1 with a fresh browser profile, so nothing of yours is touched.
"""
import base64, functools, http.server, json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL, SHOTS = '--local' in sys.argv, '--shots' in sys.argv
SHOT_DIR = '/tmp/vocab500-shots'
try:
    import websocket
except ImportError:
    sys.exit('Needs websocket-client: pip install websocket-client')


def browser():
    for b in ('brave', 'brave-browser', 'google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser'):
        if shutil.which(b):
            return b
    sys.exit('No Chromium-based browser found')


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, s.server_address[1]


class Page:
    def __init__(self, port):
        for _ in range(40):
            try:
                tabs = json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json'))
                break
            except Exception:
                time.sleep(.25)
        else:
            sys.exit('The browser did not start')
        self.ws = websocket.create_connection([t for t in tabs if t['type'] == 'page'][0]['webSocketDebuggerUrl'])
        self.i, self.errors = 0, []

    def send(self, method, **params):
        self.i += 1
        self.ws.send(json.dumps({'id': self.i, 'method': method, 'params': params}))
        while True:
            r = json.loads(self.ws.recv())
            if r.get('method') == 'Runtime.exceptionThrown':
                d = r['params']['exceptionDetails']
                self.errors.append(d.get('exception', {}).get('description') or d.get('text'))
            if r.get('id') == self.i:
                return r

    def js(self, expr):
        r = self.send('Runtime.evaluate', expression=expr, returnByValue=True, awaitPromise=True)['result']
        if 'exceptionDetails' in r:
            raise RuntimeError(r['exceptionDetails'].get('exception', {}).get('description', 'script error'))
        return r.get('result', {}).get('value')

    def size(self, w, h=900):
        self.send('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=1, mobile=w < 600)

    def shot(self, name):
        if not SHOTS:
            return
        os.makedirs(SHOT_DIR, exist_ok=True)
        d = self.send('Page.captureScreenshot', format='png', captureBeyondViewport=True)['result']['data']
        open(os.path.join(SHOT_DIR, name), 'wb').write(base64.b64decode(d))


results = []


def check(name, ok, detail=''):
    results.append(ok)
    print(('  ok    ' if ok else '  FAIL  ') + name + (f'  ({detail})' if detail and not ok else ''))


def wait_for(p, expr, secs):
    end = time.time() + secs
    while time.time() < end:
        if p.js(expr):
            return True
        time.sleep(.5)
    return False


def main():
    srv, port = serve()
    prof = tempfile.mkdtemp(prefix='vocab500-smoke-')
    dbg = 9300 + os.getpid() % 500
    proc = subprocess.Popen([browser(), '--headless=new', f'--remote-debugging-port={dbg}', f'--user-data-dir={prof}',
                             '--no-first-run', '--hide-scrollbars', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        p = Page(dbg)
        p.send('Runtime.enable')
        p.size(1100)
        url = f'http://127.0.0.1:{port}/index.html'
        p.send('Page.navigate', url=url)
        time.sleep(2)
        ai = {'prov': 'local', 'keys': {'or': 'x'}, 'models': {'local': 'qwen3:4b', 'or': 'a:free'}}
        p.js(f"localStorage.setItem('vocab500-welcome','1');localStorage.setItem('vocab500-ai',{json.dumps(json.dumps(ai))})")
        p.send('Page.reload')
        time.sleep(2.5)

        print('Pages')
        for h in ['', 'learn', 'quiz', 'write', 'sent', 'diff', 'words', 'w/2', 'progress', 'settings']:
            before = len(p.errors)
            p.js(f"location.hash='#/{h}'")
            time.sleep(.4)
            text = p.js("document.querySelector('#main').innerText.trim().length")
            check(f'#/{h or "today"} opens', text > 40 and len(p.errors) == before, p.errors[-1] if len(p.errors) > before else f'{text} chars')
        p.shot('settings.png')

        print('Settings')
        p.js("AIM.list=['qwen3:4b','gemma3:4b'];render()")
        p.js("document.querySelector('[data-act=aimodel][data-v=\"gemma3:4b\"]').click()")
        check('a model is chosen with its button', p.js("AI.model") == 'gemma3:4b')
        p.js("AI.model='qwen3:4b';saveAI();AIM.list=null;render()")
        check('no automatic backup setting', not p.js("document.body.innerText.includes('Backup')"))

        print('Quiz')
        p.js("location.hash='#/quiz'")
        time.sleep(.3)
        p.js("startQuiz(makeQuiz([1,2,3,4,5,6,7,8,9,10],5,true,true),{});render()")
        check('quiz starts', p.js("!!document.querySelector('.opts')"))
        p.js("QZ.items[0].n=3;QZ.wrong=[3];QZ.right=4;QZ.i=QZ.items.length;render()")
        check('quiz end offers sentence practice', p.js("!!document.querySelector('[data-act=qsent][data-w=miss]')"))
        p.shot('quiz-end.png')
        p.js("document.querySelector('[data-act=qsent][data-w=miss]').click()")
        p.js("document.querySelector('[data-act=aiprov][data-v=\"\"]').click()")
        p.js("document.querySelector('[data-act=sgo]').click()")
        check('sentence test starts with the missed word', p.js("ST&&ST.ns.length==1"))

        print('Sentence check (made-up AI answers)')
        n = p.js("VWL.indexOf('benevolent')+1")
        p.js(f"AI.prov='local';startSent([{n}]);ST.text='His benevolent act will help the poor.';"
             "ST.res={grammar:[],has:true,ai:'…',busy:'local',ops:[]};render()")
        check('waiting box with countdown ring', p.js("!!document.querySelector('#aiwait .wring')"))
        check('waiting box shows a word, no sentences', p.js("!!document.querySelector('#aiword .ww')&&!document.querySelector('#aiword .ex')"))
        p.shot('waiting.png')
        p.js("ST.res.ai='';ST.res.aj={v:'correct',fb:'Good.',better:'His benevolent actions will help the poor.',"
             "ex:['Her benevolent gift will feed the orphans.','His benevolent act will help the poor people.','The benevolent king built schools.'],flags:[],by:'local'};render()")
        shown = p.js("[...document.querySelectorAll('.aiex .ex')].map(e=>e.innerText.replace(/^[☆★]/,'').trim())")
        check('AI sentences: at most 2, near-copies dropped', len(shown) == 2 and not any('poor people' in x for x in shown), shown)
        check('AI part comes before the word/grammar box', p.js(
            "(()=>{const a=document.querySelector('.aipart'),b=document.querySelector('.aipart ~ .why');return !!(a&&b)})()"))
        check('a named button for every AI', p.js("[...document.querySelectorAll('.aibar button')].map(b=>b.innerText).join('|')").count('Local AI') == 1
              and 'Ask OpenRouter' in p.js("document.querySelector('.aibar').innerText"))
        check('last sentence is folded away', p.js("ST.res=null;S.sent=[{id:'t1',n:%d,t:'x',d:today(),ok:0}];render();document.querySelector('details.slast')?.open===false" % n))
        p.js("ST.res={grammar:[],has:true,ai:'',ops:[],aj:{v:'correct',fb:'',better:'',ex:['Her benevolent gift will feed the orphans.'],flags:[],by:'local'}};render()")
        p.js("document.querySelector('[data-act=sexsave]').click()")
        p.js("document.querySelector('[data-act=smark][data-ok=\"1\"]').click()")
        check('a kept AI sentence is saved with the sentence', p.js("(S.sent.find(e=>e.t.startsWith('His'))||{}).sv?.length==1"))
        check('the AI agreement is counted', p.js("Object.values(AIS.agree||{}).some(x=>x.n>=1)"))

        print('Paragraph')
        p.js("ST=null;S.para=[];PG={step:'pick',ns:[],topic:'',text:'',res:null};location.hash='#/para'")
        time.sleep(.4)
        p.js("document.querySelector('[data-act=rd][data-k=para]').click()")
        p.js("document.querySelector('[data-act=prand]').click()")
        check('words are ticked (5 at random)', p.js("PG.ns.length") >= 2)
        p.js("PG.ns=[2,3];render();document.querySelector('[data-act=pgo]').click()")
        p.js("const t=document.getElementById('ptext');t.value='The storm abated at night.';t.dispatchEvent(new Event('input',{bubbles:true}))")
        check('word chips turn green as words are used', p.js("document.querySelectorAll('#pchips .pchip.on').length") == 1)
        v = p.js("[...document.querySelectorAll('.pchoose [data-act=pprov]')].map(b=>b.dataset.v).join(',')")
        check('any AI that is set up can be chosen', v == 'or,local,', v)
        p.js("document.querySelector('.pchoose [data-act=pprov][data-v=or]').click()")
        check('choosing OpenRouter makes it check the paragraph', p.js("AI.prov=='or'&&document.querySelector('.actions .keys').innerText.includes('OpenRouter')"))
        p.js("AI.prov='local';saveAI();render()")
        p.js("window.GQ='';find=(w,q)=>{GQ=q};document.querySelector('.pchoose [data-act=pgoogle]').click()")
        q = p.js("GQ")
        check('Google Search sends the paragraph and its words', 'abate' in q and 'storm abated' in q, q[:80])
        p.js("PG.res={grammar:[],ans:{local:{st:'…'}},order:['local']};render()")
        check('paragraph waiting box', p.js("(document.querySelector('#aiwait .wt')||{}).innerText||''").endswith('paragraph'))
        p.js("PG.res.ans.local={a:{sc:7,words:[{n:2,used:true,ok:true,note:'Right.'},{n:3,used:false,ok:false,note:''}],fb:'Good.',better:'The storm abated at night, and the king had to abdicate.',lost:[],flows:true,gok:true,by:'local',via:''}};render()")
        check('paragraph result: score, each word, correction', p.js("!!document.querySelector('.pscore')&&document.querySelectorAll('.pwl li').length==2&&!!document.querySelector('.pbetter mark')"))
        check('missing word is named', 'abdicate' in p.js("document.querySelector('.aipart ~ .why .verdict').innerText"))
        p.js("document.querySelector('[data-act=psave]').click()")
        check('paragraph is saved and listed', p.js("S.para.length==1&&!!document.querySelector('.wsents .pscore')"))
        p.shot('paragraph.png')

        print('Phone')
        p.size(360, 760)
        p.js("ST=null;location.hash='#/settings';render()")
        time.sleep(.4)
        labels = p.js("[...document.querySelectorAll('#nav .ni')].map(a=>{const s=a.querySelector('.ns');return s&&getComputedStyle(s).display!='none'&&s.scrollWidth<=s.clientWidth+1})")
        check('bottom bar labels fit on one line', labels and all(labels), labels)
        p.shot('phone.png')
        p.size(1100)

        if LOCAL:
            print('Local AI (real check)')
            p.js(f"location.hash='#/write';startSent([{n}]);ST.text='His benevolent act will help the poor.';render();checkSent()")
            done = wait_for(p, "!!(ST.res&&(ST.res.aj||ST.res.ai&&ST.res.ai!='…'))", 120)
            aj = p.js("JSON.stringify(ST.res.aj||ST.res.ai)")
            check('Local AI answered with a verdict', done and p.js("!!ST.res.aj"), aj)

        print('Script errors')
        check('none in the page', not p.errors, '; '.join(p.errors[:3]))
    finally:
        proc.terminate()
        srv.shutdown()
        shutil.rmtree(prof, ignore_errors=True)
    bad = results.count(False)
    print(f'\n{len(results) - bad}/{len(results)} passed' + (f'; screenshots in {SHOT_DIR}' if SHOTS else ''))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
