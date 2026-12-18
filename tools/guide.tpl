<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">
<title>Codex Probe by Yuer | Measurement guide</title>
<style>
:root{--ink:#152f2d;--green:#00624d;--muted:#506763;--rule:#d8e2dd;--bg:#f5f7f4}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}
header{background:var(--ink);color:white}
nav,main,footer{max-width:1200px;margin:auto;padding:0 30px}
nav,.row{display:flex;align-items:center;gap:12px;justify-content:space-between;flex-wrap:wrap}
nav{padding-block:18px}
header b{font-size:21px;letter-spacing:-.7px}
small,.code{font:600 12px/1.5 ui-monospace,monospace;letter-spacing:.07em;text-transform:uppercase}
header b span{font-weight:400;font-size:16px;color:#b8dfce;letter-spacing:0;white-space:nowrap}
header small{color:#b8dfce}
h1,h2,h3,p{margin:0}
h1{letter-spacing:-.04em;font-size:clamp(30px,4vw,46px);line-height:1.15}
h2{font-size:clamp(26px,3vw,34px);line-height:1.2;letter-spacing:-.03em;margin:10px 0}
h3,summary{font-size:16px;font-weight:650}
p{color:var(--muted);margin-top:6px}
.intro{padding:32px 0 25px}
.layout{display:grid;grid-template-columns:minmax(240px,31%) minmax(0,1fr);gap:24px}
button,input,textarea,select{font:inherit;border:1px solid #bdcdc6;color:var(--ink);background:white;min-width:0;border-radius:8px;padding:10px 14px}
button,summary{cursor:pointer}
button{font-size:14px;font-weight:600}
button:hover{background:#edf5ef}
.primary{background:var(--green);color:white;border-color:var(--green)}
.primary:hover{background:#004c3c}
input,select,textarea{display:block;width:100%}
input:focus,button:focus-visible,textarea:focus,select:focus-visible,summary:focus-visible{outline:3px solid #c58526;outline-offset:2px}
#count{font-size:12px;color:var(--muted);padding:12px 0}
#items{overflow-y:auto;max-height:620px;scrollbar-width:thin}
#items button{display:flex;text-align:left;gap:12px;width:100%;border:0;border-radius:6px;align-items:baseline;padding:11px 10px;background:transparent}
#items button:hover{background:#eaf1ed}
#items [aria-pressed=true]{background:#d5ebe0;color:#005644}
.code,article small{color:var(--green)}
article,dialog{border:1px solid var(--rule);border-radius:15px;padding:clamp(18px,3vw,34px);background:white;min-width:0}
.question{font-size:18px}
.method{background:#f1f7f4;border-left:3px solid var(--green);margin:22px 0;padding:16px 20px}
.method p{color:var(--ink)}
details{padding:14px 0;border-top:1px solid var(--rule)}
pre{color:#d6f2e3;background:#163630;font:14px/1.55 ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere;padding:16px;border-radius:10px}
dl{display:grid;grid-template-columns:min-content auto;gap:6px 16px;font-size:14px}
dt{color:var(--green);font-family:monospace}
dd{margin:0}
article .row{margin-top:12px;justify-content:flex-start}
footer{color:var(--muted);padding-block:25px;font-size:13px}
dialog{width:min(650px,94vw);max-height:91vh;overflow:auto;color:inherit}
dialog::backdrop{background:#102d29aa}
label{display:block;font-size:14px;font-weight:600}
label input,label textarea,label select{margin:4px 0 12px;font-weight:400}
textarea{resize:vertical}
form p{margin-bottom:18px}
#empty{padding:14px 0}
@media(max-width:690px){nav,main,footer{padding-inline:16px}.layout{grid-template-columns:minmax(0,1fr);gap:12px}#items{max-height:176px}.intro{padding:22px 0}header small{display:none}article{padding:18px}.row button{flex:1}dl{display:block}dd{margin:0 0 10px}}
@media print{aside,button,dialog{display:none}.layout{display:block}article{border:none}}
</style>
</head>
<body>
<header><nav><b>Codex Probe <span>by Yuer</span></b><small>Field guide &nbsp; / &nbsp; 1.0</small><button id="new">Report a case</button></nav></header>
<main>
<div class="intro"><h1>What did you observe?</h1><p>Find a measure for your workflow. Review the rule, check the example, then test your own cases.</p>
<details><summary>Is it my workflow or the model?</summary>
<p>Start with one task where you had to step in. In your project, try this request.</p>
<pre>$codex-probe I cannot tell if the problem is my workflow or the model. Check one recent task and try a small change.</pre>
<p>Keep the acceptance check fixed. Report what improved and what broke. A failed change leaves the cause open. Use the offline example to see the comparison without sending a prompt.</p>
<pre>python3 probe.py diagnose --example</pre>
</details></div>
<div class="layout">
<aside><input id="search" placeholder="Search first response, P08, votes..." aria-label="Search metrics" type="search"><div id="count" role="status"></div><div id="items"></div></aside>
<article id="card" aria-live="polite">
<small id="number"></small><h2 id="title"></h2><p class="question" id="question"></p>
<section class="method"><h3>How to measure</h3><p id="method"></p></section>
<h3 id="scene"></h3><p id="example"></p><pre id="numbers"></pre>
<details><summary>Fields to record</summary><dl id="fields"></dl></details>
<details><summary>View sample data</summary><pre id="source"></pre></details>
<div class="row"><button id="download">Save sample JSON</button><button class="primary" id="report">Add a case</button></div>
</article>
<article id="empty" hidden><h2>No matching measure</h2><p>Describe one case where the expected and actual decisions differ. You can propose a new measure without writing code.</p><button id="suggest">Propose a measure</button></article>
</div>
</main>
<footer>Created by Yuer &nbsp; / &nbsp; <a href="mailto:lipxtk@gmail.com" style="color:inherit">lipxtk@gmail.com</a> &nbsp; / &nbsp; Independent project &nbsp; / &nbsp; Offline guide. All examples are synthetic. Files stay on this device.</footer>
<dialog id="dialog"><form id="form">
<div class="row"><h2>Report a case</h2><button type="button" id="close">Close</button></div>
<p>Use fictitious details. Omit customer data, private links, credentials and raw conversations. This form saves local files only.</p>
<label>Metric<select name="metric" id="metric"></select></label>
<label>Case ID<input name="id" placeholder="purchase-limit" pattern="[a-zA-Z0-9][a-zA-Z0-9._\-]{0,79}" required></label>
<div id="inputs"></div>
<div class="row"><button type="button" id="fill">Use a sample</button><button value="md">Save issue draft</button><button class="primary" value="json">Save JSON</button></div>
</form></dialog>
<script>
"use strict";
const db=@@METRICS@@;
const sample=@@REPORT@@;
const by=id=>document.getElementById(id);
const form=by("form");
const labels={title:"Short title",scene:"Business scenario",setup:"Conditions",input:"Minimal input",expected:"Expected decision",observed:"First response or missing status",control:"Comparison",evidence:"Evidence or open question"};
const json=x=>JSON.stringify(x,null,2);
const node=(name,text)=>{const el=document.createElement(name);el.textContent=text;return el};
function download(name,body,mime="application/json"){
 const link=node("a","");
 link.href=URL.createObjectURL(new Blob([body+"\n"],{type:mime+";charset=utf-8"}));
 link.download=name;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(link.href),4000)
}
function show(m){
 for(const b of by("items").children)b.setAttribute("aria-pressed",String(b.dataset.id===m.id));
 by("number").textContent=m.id+"  /  Measurement guide";
 for(const k of ["question","method"])by(k).textContent=m[k];
 by("title").textContent=m.name;
 by("scene").textContent="Synthetic example - "+m.example.scene;
 by("example").textContent=m.example.rule;
 by("numbers").textContent=json(m.result);
 by("source").textContent=json(m.example);
 by("fields").replaceChildren();
 for(const [k,v] of Object.entries(m.fields))by("fields").append(node("dt",k),node("dd",v));
 by("download").onclick=()=>download(m.id+".json",json(m.example));
 by("report").onclick=()=>compose(m.id)
}
function search(){
 const q=by("search").value.trim().toLowerCase();
 const terms=q.split(/[^a-z0-9]+/).filter(Boolean);
 const visible=db.filter(m=>!q||terms.length&&terms.every(t=>[m.id,m.name,m.question,...m.tags].join(" ").toLowerCase().includes(t)));
 by("count").textContent=visible.length+" of "+db.length+" metrics";
 by("card").hidden=!visible.length;by("empty").hidden=!!visible.length;
 by("items").replaceChildren();
 for(const m of visible){
  const b=node("button","");b.append(node("span",m.id),node("span",m.name));b.firstChild.className="code";b.dataset.id=m.id;b.onclick=()=>show(m);by("items").append(b)
 }
 if(visible.length)show(visible[0])
}
by("metric").add(new Option("NEW - Propose a measure","NEW"));
for(const m of db)by("metric").add(new Option(m.id+" - "+m.name,m.id));
for(const [key,name] of Object.entries(labels)){
 const l=node("label",name),el=document.createElement(["title","scene","setup"].includes(key)?"input":"textarea");
 el.name=key;el.required=true;el.maxLength=50000;l.append(el);by("inputs").append(l)
}
function compose(id){by("metric").value=id;by("dialog").showModal()}
by("close").onclick=()=>by("dialog").close();
by("fill").onclick=()=>{for(const [k,v] of Object.entries(sample))if(form.elements.namedItem(k))form.elements.namedItem(k).value=v};
form.onsubmit=e=>{
 e.preventDefault();
 const d={version:"1.0",kind:"report",...Object.fromEntries(new FormData(form))};
 for(const key of Object.keys(labels))if(!d[key].trim()){form.elements.namedItem(key).focus();return}
 if(e.submitter?.value==="md"){
  const body=["# "+d.metric+" / "+d.id,"","Local draft, unpublished. Check for sensitive data before sharing."];
  for(const [key,label] of Object.entries(labels))body.push("","## "+label,"",...d[key].split("\n").map(l=>"    "+l));
  download(d.id+".md",body.join("\n"),"text/markdown")
 }else download(d.id+".json",json(d))
};
by("search").oninput=search;by("new").onclick=by("suggest").onclick=()=>compose("NEW");search();
</script>
</body>
</html>
