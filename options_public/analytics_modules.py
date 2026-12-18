"""Shared dashboard module catalogue and embedded browser assets."""
from pathlib import Path
MODULES = [
 ('walls','Open interest summary'),('oi-change','OI change intelligence'),
 ('alerts','Abnormal volume alerts'),('pressure','Market pressure intelligence'),
 ('pulse','Market pulse'),('heatmap','Multi-timeframe OI heatmap'),
 ('radar','Contract activity radar'),('momentum','Premium momentum & liquidity'),
 ('position','OI positioning map'),('straddle','ATM straddle & IV skew'),
 ('watchlist','Contract watchlist'),('replay','Recorded market replay'),('demo','Interactive learning demo'),('health','Data health'),('exposure','Greek exposure proxies'),('migration','OI wall migration'),('rvol','Relative volume'),('volatility','Volatility context'),('pulse-pro','Market pulse pro'),('custom-alerts','Multi-condition alerts')]
def cards():
 return ''.join(f'<section class="oi-plot advanced-card" data-module="{key}"><h3>{title}</h3><div id="module-{key}"></div></section>' for key,title in MODULES[4:])
def order_script():
 return Path(__file__).with_name("module_order.js").read_text(encoding="utf-8")
def script():
 return order_script()+"\n"+Path(__file__).with_name('analytics_modules.js').read_text(encoding='utf-8')
