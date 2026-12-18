"""Shared theme control for all standalone pages."""
BUTTON = """<div id="om-theme-toggle" class="om-theme-toggle" role="group" aria-label="Color theme"><button type="button" id="om-theme-light" aria-label="Light theme" title="Light theme" aria-pressed="false"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/></svg></button><button type="button" id="om-theme-dark" aria-label="Dark theme" title="Dark theme" aria-pressed="true"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.9 13.35A9 9 0 0 1 10.65 3.1 9 9 0 1 0 20.9 13.35Z"/></svg></button></div>"""
HEAD="""<style>
.om-topbar{box-sizing:border-box;display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 12px;background:var(--of-panel,var(--panel));border-bottom:1px solid var(--of-edge,var(--edge));flex:none}
.om-topbar nav{display:flex;align-items:center;justify-content:flex-end;flex-wrap:wrap;gap:6px;margin-left:auto}
.om-topbar nav a{color:var(--of-text,var(--text));text-decoration:none;margin:0;padding:8px;border:1px solid transparent;border-radius:5px}
.om-topbar nav a[aria-current=page]{border-color:var(--of-accent,var(--accent));color:var(--of-accent,var(--accent))}
.om-broker-status{font-size:11px;color:var(--of-muted,var(--muted))}
@media(max-width:600px){.om-topbar{flex-wrap:wrap}.om-topbar nav{width:100%}.om-topbar nav a{min-height:44px;display:inline-flex;align-items:center;font-size:12px}}
.om-topbar .om-theme-toggle{display:inline-flex;align-items:center;gap:2px;padding:3px;flex:none;border:1px solid #26303c;border-radius:999px;background:#171e28;vertical-align:middle}
.om-topbar .om-theme-toggle button{box-sizing:border-box;display:grid;place-items:center;width:28px;height:28px;min-height:0;padding:0;margin:0;border:0;border-radius:50%;background:transparent;color:#85919e;cursor:pointer;box-shadow:none;transition:background .16s,color .16s}
.om-topbar .om-theme-toggle button[aria-pressed=true]{background:#2a3440;color:#e7b85e;box-shadow:0 1px 3px #0003}
.om-topbar .om-theme-toggle button:hover{color:#e7b85e}
.om-topbar .om-theme-toggle button:focus-visible{outline:2px solid #08c6ff;outline-offset:2px}
html[data-om-theme=light] .om-topbar .om-theme-toggle{background:#edf0f3;border-color:#e3e7eb}
html[data-om-theme=light] .om-topbar .om-theme-toggle button{color:#89929e}
html[data-om-theme=light] .om-topbar .om-theme-toggle button[aria-pressed=true]{background:#fff;color:#a87921;box-shadow:0 1px 4px #2233441c}
@media(prefers-reduced-motion:reduce){.om-topbar .om-theme-toggle button{transition:none}}
html[data-om-theme=light]{color-scheme:light;--bg:#edf2f4;--panel:#fff;--edge:#c5d2da;--text:#172b38;--muted:#4c6573;--accent:#006e95;--cyan:#006e95;--green:#08774e;--red:#ad294b;--yellow:#895800;--purple:#6246aa}
html[data-om-theme=light] body>header,html[data-om-theme=light] .tile,html[data-om-theme=light] body>header~main input:not([type=checkbox]),html[data-om-theme=light] body>header~main select,html[data-om-theme=light] body>header~main textarea,html[data-om-theme=light] body>header~main button:not(.primary):not(.om-theme-toggle){background:var(--panel);color:var(--text)}
html[data-om-theme=light] .notice{background:#fff4d9;color:#694600}
html[data-om-theme=light] #result{color:#895800}
@media(max-width:720px){body>header{flex-wrap:wrap;gap:10px}.om-topbar .om-theme-toggle button{width:44px;height:44px}}
</style><script>
(()=>{const key='options-marketflow-theme';let mode='dark';try{if(localStorage.getItem(key)==='light')mode='light'}catch(e){}
function apply(){document.documentElement.dataset.omTheme=mode;for(const value of ['light','dark']){const button=document.getElementById('om-theme-'+value);if(button)button.setAttribute('aria-pressed',String(mode===value))}}
function choose(value){mode=value;try{localStorage.setItem(key,mode)}catch(e){}apply()}
apply();document.addEventListener('DOMContentLoaded',()=>{apply();for(const value of ['light','dark'])document.getElementById('om-theme-'+value).addEventListener('click',()=>choose(value))});window.addEventListener('storage',e=>{if(e.key===key){mode=e.newValue==='light'?'light':'dark';apply()}})
})();
</script>"""
def decorate(html):
    return html.replace('</head>',HEAD+'</head>',1).replace('<!--THEME_BUTTON-->',BUTTON,1)
