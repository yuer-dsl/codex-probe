const t=require('node:test'),a=require('node:assert/strict'),m=require('./vendor/semver');
t('smoke',()=>a.equal(m.satisfies('1.2.3','^1.0.0'),true));
