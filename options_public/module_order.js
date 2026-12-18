const MODULE_ORDER_KEY='one-market-of-module-order';
function normalizeModuleOrder(saved,defaults){return [...new Set([...(Array.isArray(saved)?saved.filter(k=>defaults.includes(k)):[]),...defaults])]}
function moveModule(order,key,to){let from=order.indexOf(key);if(from<0||!Number.isInteger(to))return order.slice();let next=order.slice();next.splice(from,1);next.splice(Math.max(0,Math.min(to,next.length)),0,key);return next}
function readModuleOrder(defaults){try{return normalizeModuleOrder(JSON.parse(localStorage.getItem(MODULE_ORDER_KEY)),defaults)}catch{return defaults.slice()}}
function saveModuleOrder(order){try{localStorage.setItem(MODULE_ORDER_KEY,JSON.stringify(order));return true}catch{return false}}
