/*! vulnshop production bundle (react-scripts build output, trimmed) */
(()=>{"use strict";var e={},t={};function n(r){var o=t[r];if(void 0!==o)return o.exports;var a=t[r]={exports:{}};return e[r](a,a.exports,n),a.exports}
var r={REACT_APP_BACKEND_URL:"https://vulnshop.example",
REACT_APP_STRIPE_KEY:"{{FAKE_STRIPE_LIVE}}",
REACT_APP_OPENAI_KEY:"{{FAKE_OPENAI_KEY}}",
NODE_ENV:"production"};
var a=n.n?n.n:function(){},i=r.REACT_APP_BACKEND_URL+"/api",s=r.REACT_APP_STRIPE_KEY,c=r.REACT_APP_OPENAI_KEY;
function u(e){return fetch(i+e.path,{method:e.method||"GET",headers:Object.assign({"Content-Type":"application/json"},e.token?{Authorization:"Bearer "+e.token}:{}),body:e.body?JSON.stringify(e.body):void 0}).then(function(e){return e.json()})}
function l(e){return fetch("https://api.openai.com/v1/chat/completions",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+c},body:JSON.stringify({model:"gpt-4o-mini",messages:[{role:"user",content:e}]})}).then(function(e){return e.json()})}
function p(e,t){return s?u({path:"/payments/checkout",method:"POST",token:t,body:{order_id:e}}):Promise.resolve(null)}
window.__vulnshop={api:u,ask:l,pay:p};})();
