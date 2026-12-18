"""One responsive surface for both original Options MarketFlow renderers.
No cloned panes, separate particle paths, or device-dependent contract universe.
"""
MOBILE_CSS = r'''<style id="of-responsive-reset-v1">
.of-terminal-scroll{display:contents}
@media(max-width:1400px),(max-height:820px),(any-pointer:coarse){
 html:has(.of-page),body:has(.of-page){width:100%;height:auto!important;min-height:100dvh!important;overflow-y:auto!important;overflow-x:hidden!important}
 body:has(.of-page){display:block!important;margin:0}
 body main.of-page{display:flex!important;flex-direction:column!important;gap:6px!important;width:100%!important;min-width:0!important;max-width:100%!important;height:auto!important;min-height:0!important;padding:6px!important;margin:0!important;box-sizing:border-box}
 .of-page .of-toolbar,.of-page .of-filters{display:flex!important;flex-wrap:wrap!important;align-items:center;gap:6px!important;min-height:0!important;height:auto!important;min-width:0;max-width:100%}
 .of-page .of-title,.of-page .of-status{white-space:normal!important;overflow-wrap:anywhere;max-width:100%}
 .of-page .of-filters label{display:flex!important;flex-direction:row!important;flex:0 1 auto!important;min-width:0!important;max-width:100%;flex-wrap:wrap;gap:4px!important}
 .of-page .of-filters select,.of-page .of-filters button,.of-page .of-filters input{min-width:0!important;max-width:100%;min-height:34px!important;font-size:12px!important}
 .of-page #of-symbol{width:min(290px,70vw)!important;max-width:100%}
 .of-page .of-kpis{display:grid!important;grid-template-columns:repeat(auto-fit,minmax(min(100%,132px),1fr))!important;gap:5px!important}
 .of-page .of-kpi{min-width:0;overflow-wrap:anywhere}.of-page .of-kpi:last-child{grid-column:auto!important}
 .of-page .of-terminal-scroll{display:block!important;position:relative;width:100%;max-width:100%;min-width:0;overflow-x:auto;overflow-y:hidden;overscroll-behavior-x:contain;overscroll-behavior-y:auto;scrollbar-width:thin;flex:none}
 .of-page>.of-terminal-scroll>.of-layout,.of-page.of-expanded-ladder>.of-terminal-scroll>.of-layout{display:grid!important;grid-template-columns:minmax(0,35fr) minmax(0,39fr) minmax(0,26fr)!important;grid-template-rows:minmax(0,1fr)!important;align-items:stretch!important;gap:5px!important;width:max(100%,1660px)!important;min-width:1660px!important;height:max(600px,calc(100dvh - 190px))!important;min-height:600px!important;max-height:none!important;overflow:hidden!important;box-sizing:border-box}
 .of-page:not(.of-hofce-terminal)>.of-terminal-scroll>.of-layout{grid-template-columns:minmax(0,42fr) minmax(0,34fr) minmax(0,24fr)!important}
 .of-page.of-expanded-ladder>.of-terminal-scroll>.of-layout{height:max(600px,var(--of-expanded-height,600px))!important}
 .of-page>.of-terminal-scroll>.of-layout>.of-panel{display:flex!important;flex-direction:column!important;grid-column:auto!important;grid-row:auto!important;align-self:stretch!important;min-width:0!important;min-height:0!important;width:auto!important;height:auto!important;max-height:none!important;overflow:hidden!important;padding:5px!important;box-sizing:border-box}
 .of-page .of-chart-inner{flex:1 1 0!important;height:auto!important;min-height:0!important;max-height:none!important;overflow:hidden!important}
 .of-page .of-chart-inner>svg{width:100%;height:100%!important;min-height:0!important;max-height:none!important;display:block}
 .of-page #of-rows{display:grid!important;flex:1 1 0!important;min-height:0!important;height:auto!important;overflow:hidden!important;align-content:stretch;gap:0}
 .of-page #of-rows>.of-row{display:grid!important;grid-template-columns:minmax(0,.8fr) minmax(0,1fr) minmax(0,1fr) minmax(0,1fr) minmax(0,1.35fr) minmax(0,1.25fr)!important;grid-template-rows:auto!important;grid-auto-rows:auto!important;grid-column:auto!important;grid-row:auto!important;min-width:0!important;width:100%!important;height:auto!important;min-height:0!important;max-height:none!important;align-items:center!important;gap:4px!important;padding:4px!important;font-size:10px!important;box-sizing:border-box;overflow:hidden!important}
 .of-page.of-hofce-terminal #of-rows>.of-row{grid-template-columns:minmax(0,.7fr) minmax(0,.92fr) minmax(0,.88fr) minmax(0,.94fr) minmax(0,1.17fr) minmax(0,1.03fr) minmax(0,1.3fr)!important}
 .of-page #of-rows>.of-row .direction-cell{grid-column:auto!important;grid-template-columns:repeat(2,minmax(0,1fr))!important}
 .of-page #of-rows>.of-row :is(strong,span,small){min-width:0;max-width:100%;white-space:normal!important;overflow-wrap:anywhere!important;line-height:1.15!important}
 .of-page #of-rows>.of-row small{font-size:9px!important}
 .of-page #of-rows>.of-row .spark-mini{max-width:34px!important;height:15px!important}
 .of-page #of-rows>.of-row .volume-price-cell{grid-template-columns:minmax(0,1.4fr) minmax(0,.7fr)!important}
 .of-page #of-rows>.of-row .buildup-evidence{flex-wrap:wrap!important}
 .of-page>.of-terminal-scroll>.of-layout>.of-leaders{overflow-y:auto!important;overflow-x:hidden!important;overscroll-behavior-y:auto!important;max-height:none!important}
 .of-page.of-expanded-ladder>.of-terminal-scroll>.of-layout>.of-leaders{align-self:start!important;max-height:max(600px,calc(100dvh - 190px))!important}
 .of-page .of-leaders>h2{position:sticky!important;top:0;z-index:4}
 .of-page .of-leaders .oi-history,.of-page .of-leaders .oi-plot,.of-page .of-leaders [data-module],.of-page .of-leaders>.of-panel{flex:none!important;min-width:0;max-width:100%;height:auto!important;min-height:0!important}
 .of-page .of-leaders .of-alert-feed{height:170px!important;min-height:80px!important;max-height:170px!important;overflow-y:auto!important;overscroll-behavior-y:auto!important}
 .of-page #of-details:not([hidden]){position:fixed!important;top:auto!important;left:8px!important;right:8px!important;bottom:8px!important;width:auto!important;max-width:720px!important;max-height:calc(100dvh - 16px)!important;margin:0 auto!important;z-index:90!important;overflow:auto!important;box-sizing:border-box}
 .of-page #chain-dialog{width:min(96vw,1400px)!important;max-width:96vw!important;max-height:88dvh!important;overflow:auto!important;box-sizing:border-box}
}

/* MacBook/small-laptop desktop viewport: preserve terminal design; avoid tablet's oversized canvas. */
@media (min-width:1101px) and (max-width:1400px) and (hover:hover) and (pointer:fine){
 html:has(.of-page),body:has(.of-page){width:100%;min-height:100dvh;height:auto!important;overflow-x:hidden!important;overflow-y:auto!important}
 body:has(.of-page){display:flex!important;flex-direction:column}
 body main.of-page{display:flex!important;flex-direction:column!important;gap:5px!important;width:100%!important;min-width:0!important;max-width:100%!important;height:auto!important;min-height:0!important;padding:5px!important;margin:0!important}
 .of-page .of-toolbar,.of-page .of-filters{display:flex!important;flex-wrap:wrap!important;align-items:center;gap:5px!important;min-width:0!important;max-width:100%!important;height:auto!important}
 .of-page .of-filters label{display:inline-flex!important;flex-direction:row!important;flex:0 1 auto!important;min-width:0!important;max-width:100%;gap:3px!important}
 .of-page .of-filters select,.of-page .of-filters button,.of-page .of-filters input{min-width:0!important;max-width:100%!important;min-height:29px!important;font-size:11px!important}
 .of-page #of-symbol{width:150px!important;max-width:20vw!important}
 .of-page .of-kpis{grid-template-columns:repeat(5,minmax(0,1fr))!important;gap:4px!important}
 .of-page .of-kpi{min-width:0!important;padding:5px!important;overflow-wrap:anywhere}
 .of-page .of-terminal-scroll{display:block!important;flex:1 1 auto!important;min-width:0!important;width:100%!important;max-width:100%!important;overflow-x:hidden!important;overflow-y:hidden!important}
 .of-page>.of-terminal-scroll>.of-layout,.of-page.of-expanded-ladder>.of-terminal-scroll>.of-layout{display:grid!important;grid-template-columns:minmax(0,42fr) minmax(0,34fr) minmax(0,24fr)!important;grid-template-rows:minmax(0,1fr)!important;gap:5px!important;width:100%!important;min-width:0!important;height:max(480px,calc(100dvh - 210px))!important;min-height:480px!important;max-height:none!important;overflow:hidden!important;box-sizing:border-box}
 .of-page.of-expanded-ladder>.of-terminal-scroll>.of-layout{height:max(480px,var(--of-expanded-height,480px))!important;overflow:visible!important}
 .of-page>.of-terminal-scroll>.of-layout>.of-panel{min-width:0!important;min-height:0!important;height:auto!important;max-height:none!important;padding:4px!important;overflow:hidden!important;box-sizing:border-box}
 .of-page #of-rows>.of-row{min-width:0!important;width:100%!important;min-height:38px!important;height:auto!important;max-height:none!important;gap:3px!important;padding:3px!important;font-size:9px!important;overflow:hidden!important}
 .of-page .of-leaders{min-height:0!important;max-height:none!important;overflow-y:auto!important;overscroll-behavior-y:contain}
 .of-page .of-alert-feed{max-height:140px!important;overflow-y:auto!important}
 .of-page #of-details:not([hidden]){max-width:min(720px,90vw)!important;max-height:calc(100dvh - 24px)!important}
}
</style>'''
MOBILE_JS = 'function watchMobileRoutes(){}'

