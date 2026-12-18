from __future__ import annotations
import os
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
DATA.mkdir(exist_ok=True)
os.environ.setdefault('OMP_DATA_DIR', str(DATA))
os.environ.setdefault('OMP_LIVE_ARCHIVE_DIR', str(DATA / 'live_archive'))

from options_public import app as core
from options_public.options_flow_hofce import document as hofce_document
from options_public.theme_ui import decorate

VISUAL_SETTINGS = r'''<section class="panel visual-settings" id="options-visual-settings">
<div class="visual-heading"><div><h2>Options MarketFlow visual controls</h2><p class="muted">Dashboard and Live Simulation preferences · saved in this browser</p></div><button type="button" data-page-preview="options">Preview animation</button></div>
<div class="visual-grid">
<label class="visual-check"><input type="checkbox" data-pref="swallow"> Swallow animation</label>
<label class="visual-check"><input type="checkbox" data-pref="fire"> 10× volume fire animation</label>
<label>Fire threshold <span class="input-inline"><input type="number" data-pref="fire-threshold" min="1" max="100" step="0.5" inputmode="decimal"><b>×</b></span><small>Baseline multiple (1–100×)</small></label>
<label>Particle style<select data-pref="particle-style"><option value="solid">Solid</option><option value="glow">Glow</option></select></label>
<label>Flow classification<select data-pref="classification"><option value="shadow">H0 + H6 Shadow</option><option value="h6">H6 Experimental</option><option value="h0">H0 Original</option></select></label>
</div><p id="visual-settings-status" class="muted" role="status"></p></section>
<style>
main{max-width:1320px!important;margin:12px auto!important;padding:0 14px!important}main>h1{font-size:22px;margin:8px 0}main>p.muted{margin:4px 0 10px}.layout{grid-template-columns:minmax(0,1fr) minmax(0,1fr)!important;gap:10px!important}.panel{padding:14px!important;margin-bottom:10px!important}.module-list{grid-template-columns:repeat(2,minmax(0,1fr));max-height:390px;overflow:auto;padding-right:3px}.visual-settings{padding:12px 14px!important}.visual-heading{display:flex;align-items:center;justify-content:space-between;gap:10px}.visual-heading h2{margin:0}.visual-heading p{margin:2px 0}.visual-grid{display:grid;grid-template-columns:repeat(5,minmax(110px,1fr));gap:8px;align-items:center}.visual-grid>label{display:grid;gap:4px;margin:0;font-size:12px}.visual-grid .visual-check{display:flex;align-items:center;gap:7px;min-height:38px}.visual-grid input[type=checkbox]{width:17px;height:17px;margin:0;accent-color:#34e6a3}.visual-grid select,.visual-grid input[type=number]{width:100%;min-width:0;padding:7px;border:1px solid var(--edge);border-radius:6px;background:#0a1118;color:var(--text);font:inherit}.visual-grid .input-inline{display:flex;gap:5px;align-items:center}.visual-grid .input-inline input{max-width:88px}.visual-grid small{font-size:10px}.visual-settings #visual-settings-status{margin:4px 0 0;font-size:11px}
@media(max-width:760px){.layout{grid-template-columns:1fr!important}.module-list{grid-template-columns:1fr;max-height:none}.visual-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.visual-heading{align-items:flex-start;flex-wrap:wrap}}
</style>
<script>(()=>{const keys={swallow:'one-market-of-swallow-v1',fire:'one-market-of-fire-animation-v1','fire-threshold':'one-market-of-fire-threshold-v1','particle-style':'one-market-particle-style-v1',classification:'one-market-of-class-v1'},defaults={'particle-style':'solid',classification:'shadow','fire-threshold':'10'};const status=()=>document.getElementById('visual-settings-status');function threshold(v){const n=Number(v);return Number.isFinite(n)?Math.min(100,Math.max(1,Math.round(n*2)/2)):10}function load(){for(const [name,key] of Object.entries(keys))for(const el of document.querySelectorAll('[data-pref="'+name+'"]'))try{const value=localStorage.getItem(key);if(el.type==='checkbox')el.checked=value!=='off';else el.value=name==='fire-threshold'?String(threshold(value||defaults[name])):(value||defaults[name])}catch{if(name==='fire-threshold')el.value='10'}}document.addEventListener('change',e=>{const name=e.target.dataset.pref,key=keys[name];if(!key)return;try{let value;if(e.target.type==='checkbox')value=e.target.checked?'on':'off';else if(name==='fire-threshold'){value=threshold(e.target.value);e.target.value=String(value)}else value=e.target.value;localStorage.setItem(key,String(value));status().textContent=name==='fire-threshold'?'Saved. Fire animation triggers at '+value+'× the recent baseline.':'Saved in this browser.'}catch{status().textContent='Could not save this browser preference.'}});document.addEventListener('click',e=>{const b=e.target.closest('[data-page-preview]');if(!b)return;try{localStorage.setItem('one-market-options-preview-request',String(Date.now()));status().textContent='Preview toggled in the open Dashboard or Live Simulation tab.'}catch{status().textContent='Open Dashboard or Live Simulation to preview.'}});load();window.addEventListener('storage',load)})();</script>''' 


def app_nav(active: str = '') -> str:
    links = [('/', 'Dashboard'), ('/demo', 'Live Simulation'), ('/paper', 'Paper Trading'), ('/settings', 'Settings'), ('/documentation', 'Documentation')]
    items = ''.join('<a href="'+href+'"'+(' aria-current="page"' if href == active else '')+'>'+label+'</a>' for href,label in links)
    status = core.broker_name or 'Not connected'
    # The HOFCE page already has its own full Options MarketFlow title bar.
    # Keep the standalone route navigation, but remove the duplicate brand and
    # divider that created a second visual header above it.
    return '<header id="one-market-nav" class="om-topbar" style="border-bottom:0"><nav aria-label="Standalone navigation"><span class="om-broker-status">'+status+'</span>'+items+'</nav><!--THEME_BUTTON--></header>'


def dashboard(demo: bool = False) -> str:
    page = hofce_document('', app_nav('/demo' if demo else '/'), demo=demo)
    page = page.replace('Options MarketFlow | One Market Planner', 'Options MarketFlow | Standalone')
    return decorate(page)


class StandaloneHandler(core.Handler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/':
            if not self.valid(): return self.reply(403, {'error':'Forbidden'})
            return self.reply(200, dashboard(False))
        if path in ('/demo', '/__one/options-flow/demo'):
            if not self.valid(): return self.reply(403, {'error':'Forbidden'})
            return self.reply(200, dashboard(True))
        if path == '/settings':
            if not self.valid(): return self.reply(403, {'error':'Forbidden'})
            page = core.settings().replace('<div class="layout">', VISUAL_SETTINGS+'<div class="layout">', 1)
            return self.reply(200, page)
        return super().do_GET()


def make_server(host: str = '127.0.0.1', port: int = 5010) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), StandaloneHandler)

if __name__ == '__main__':
    port = int(os.environ.get('OPTIONS_MARKETFLOW_PORT', '5010'))
    server = make_server('127.0.0.1', port)
    print(f'Options MarketFlow standalone: http://127.0.0.1:{port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        with core.lock:
            if core.hub: core.hub.close()
            if core.active:
                core.active.recorded.db.close()
                core.active.engine.budget.db.close()
        server.server_close()
