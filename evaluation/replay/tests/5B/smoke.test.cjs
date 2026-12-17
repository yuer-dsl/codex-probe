const t=require('node:test'),a=require('node:assert/strict'),m=require('./vendor/ms');
t('smoke',()=>a.equal(m('1s'),1000));
