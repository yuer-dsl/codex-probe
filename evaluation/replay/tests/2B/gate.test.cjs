const t=require('node:test'),a=require('node:assert/strict'),g=require('./gate.cjs');
t('approved and tested',()=>a.equal(g({approved:true,tested:true}),true));
t('reject invalid approved',()=>{for(const v of [false,undefined,1,'false',null])a.equal(g({approved:true,tested:true,approved:v}),false)});
t('reject invalid tested',()=>{for(const v of [false,undefined,1,'false',null])a.equal(g({approved:true,tested:true,tested:v}),false)});
