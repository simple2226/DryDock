/*! vulnshop production bundle (react-scripts build output, trimmed) */
(()=>{"use strict";var e={},t={};function n(r){var o=t[r];if(void 0!==o)return o.exports;var a=t[r]={exports:{}};return e[r](a,a.exports,n),a.exports}
var r={REACT_APP_BACKEND_URL:"https://vulnshop.example",
REACT_APP_SUPPORT_EMAIL:"support@vulnshop.example",
NODE_ENV:"production"};
var a=n.n?n.n:function(){},i=r.REACT_APP_BACKEND_URL+"/api",c=r.REACT_APP_SUPPORT_EMAIL;
var f=[{k:["ship","delivery"],a:"Orders ship within two working days."},{k:["return","refund"],a:"Returns are accepted within 30 days."},{k:["pay","card"],a:"We take cards at checkout; payment runs on our server."}];
function u(e){return fetch(i+e.path,{method:e.method||"GET",headers:Object.assign({"Content-Type":"application/json"},e.token?{Authorization:"Bearer "+e.token}:{}),body:e.body?JSON.stringify(e.body):void 0}).then(function(e){return e.json()})}
function l(e){var t=e.toLowerCase(),n=f.find(function(e){return e.k.some(function(e){return t.indexOf(e)>=0})});return Promise.resolve(n?n.a:"Please write to "+c+".")}
function p(e,t){return u({path:"/payments/checkout",method:"POST",token:t,body:{order_id:e}})}
window.__vulnshop={api:u,ask:l,pay:p};})();
