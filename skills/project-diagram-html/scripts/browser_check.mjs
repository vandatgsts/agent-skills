#!/usr/bin/env node
// Offline interaction checks using Chromium's DevTools protocol; Node 22+ only.
import fs from 'node:fs/promises';
import {existsSync} from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {spawn} from 'node:child_process';
import {pathToFileURL} from 'node:url';
import crypto from 'node:crypto';
import {checkWorkspace} from './workspace_checks.mjs';

const args=process.argv.slice(2), input=args[0];
function arg(name){const i=args.indexOf(name);return i<0?null:args[i+1]}
if(!input){console.error('Usage: node browser_check.mjs output.html [--browser executable] [--screenshots directory]');process.exit(1)}
if(typeof globalThis.WebSocket!=='function'||Number(process.versions.node.split('.')[0])<22){console.error('Browser checks require Node.js 22+ with built-in WebSocket. HTML generation only requires Python 3.10+.');process.exit(1)}
const candidates=[arg('--browser'),process.env.CHROME_PATH,
 'C:/Program Files/Google/Chrome/Application/chrome.exe',
 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
 '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
 '/usr/bin/chromium','/usr/bin/chromium-browser','/usr/bin/google-chrome'].filter(Boolean);
const browser=candidates.find(p=>existsSync(p));
if(!browser){console.error('Chrome/Chromium/Edge unavailable. Use --browser PATH or CHROME_PATH.');process.exit(1)}
const artifact=path.resolve(input),profile=await fs.mkdtemp(path.join(os.tmpdir(),'project-diagram-browser-'));
const report={status:'fail',artifact,sha256:crypto.createHash('sha256').update(await fs.readFile(artifact)).digest('hex'),checks:[],screenshots:[],errors:[],visual_review:'not-run'};
let chrome,ws,nextId=0;const pending=new Map(),exceptions=[],remoteRequests=[];
const timeout=(p,ms,label)=>new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(new Error(label+' timed out')),ms);p.then(v=>{clearTimeout(t);resolve(v)},e=>{clearTimeout(t);reject(e)})});
function send(method,params={}){return timeout(new Promise((resolve,reject)=>{const id=++nextId;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}))}),20000,method)}
async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw new Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result?.value}
function check(name,ok){report.checks.push({name,status:ok?'pass':'fail'});if(!ok)throw new Error('Failed: '+name)}
async function capture(name,width,height){await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');const r=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});const dir=path.resolve(arg('--screenshots'));await fs.mkdir(dir,{recursive:true});const file=path.join(dir,name+'.png');await fs.writeFile(file,Buffer.from(r.data,'base64'));report.screenshots.push(file)}
try{
 chrome=spawn(browser,['--headless=new','--remote-debugging-port=0','--remote-debugging-address=127.0.0.1',`--user-data-dir=${profile}`,'--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','--disable-sync','--disable-extensions','about:blank'],{windowsHide:true,stdio:['ignore','ignore','pipe']});
 const endpoint=await timeout(new Promise((resolve,reject)=>{let log='';chrome.stderr.on('data',b=>{log+=b.toString();const m=log.match(/DevTools listening on (ws:\/\/[^\s]+)/);if(m)resolve(m[1])});chrome.once('error',reject);chrome.once('exit',c=>reject(new Error('Browser exited '+c+': '+log.slice(-1500))))}),20000,'browser launch');
 const address=new URL(endpoint);const target=await(await fetch(`http://${address.host}/json/new?about:blank`,{method:'PUT'})).json();
 ws=new WebSocket(target.webSocketDebuggerUrl);
 await timeout(new Promise((r,j)=>{ws.addEventListener('open',r,{once:true});ws.addEventListener('error',j,{once:true})}),10000,'DevTools connection');
 ws.addEventListener('message',event=>{const msg=JSON.parse(event.data);if(msg.id){const p=pending.get(msg.id);if(p){pending.delete(msg.id);msg.error?p.reject(new Error(msg.error.message)):p.resolve(msg.result)}}else if(msg.method==='Runtime.exceptionThrown')exceptions.push(msg.params.exceptionDetails);else if(msg.method==='Network.requestWillBeSent'&&/^https?:/.test(msg.params.request.url))remoteRequests.push(msg.params.request.url)});
 await send('Runtime.enable');await send('Network.enable');await send('Page.enable');
 await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
 await send('Page.bringToFront');
 await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'no-preference'}]});
 await send('Page.navigate',{url:pathToFileURL(artifact).href});
 check('viewer initialized',await evaluate(`new Promise(resolve=>{let tries=0;const t=setInterval(()=>{if(window.adsPreview||window.projectDiagram||window.projectOverview||window.projectArchitecture){clearInterval(t);resolve(true)}else if(++tries>100){clearInterval(t);resolve(false)}},50)})`));
 check('Vietnamese document',await evaluate('document.documentElement.lang === "vi"'));
 const architecture=await evaluate('!!window.projectArchitecture');
 const human=await evaluate('!!window.projectOverview');report.mode=architecture?'architecture':human?'overview':'explorer';
 const workspace=await evaluate('!!window.adsPreview');
 if(workspace){report.mode='architecture-ads';await checkWorkspace({evaluate,check,send,capture,screenshots:!!arg('--screenshots')})}else if(architecture){
  await evaluate('new Promise(r=>setTimeout(r,1100))');
  check('no vertical page scrolling',await evaluate('document.documentElement.scrollHeight<=innerHeight+1'));
  report.motion_probe=await evaluate(`(()=>{const p=document.querySelector('.flow'),s=p?getComputedStyle(p):{};return {state:projectArchitecture.getState(),reduced:matchMedia('(prefers-reduced-motion: reduce)').matches,animation:s.animationName,playState:s.animationPlayState,display:s.display,offset:s.strokeDashoffset}})()`);
  check('direction animation progresses',await evaluate(`(async()=>{const path=document.querySelector('.flow');if(!path)return !projectArchitecture.data.edges.some(e=>['call','observe','data','navigation'].includes(e.kind));const before=getComputedStyle(path).strokeDashoffset;await new Promise(r=>setTimeout(r,180));return getComputedStyle(path).strokeDashoffset!==before})()`));
  check('motion can pause and resume',await evaluate(`(()=>{const b=document.getElementById('motion-toggle');b.click();const stopped=!projectArchitecture.getState().motion&&(!document.querySelector('.flow')||getComputedStyle(document.querySelector('.flow')).display==='none');b.click();return stopped&&projectArchitecture.getState().motion})()`));
  const hover=await evaluate(`(()=>{const n=document.querySelector('.node');const r=n.getBoundingClientRect();return {id:n.dataset.id,x:r.x+r.width/2,y:r.y+r.height/2}})()`);
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:hover.x,y:hover.y});
  await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
  check('pointer hover opens inline information',await evaluate(`(()=>{const s=projectArchitecture.getState(),r=document.getElementById('hover-card').getBoundingClientRect();return s.infoVisible&&s.hovered===${JSON.stringify(hover.id)}&&r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight})()`));
  await send('Input.dispatchMouseEvent',{type:'mousePressed',x:hover.x,y:hover.y,button:'left',clickCount:1});
  await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:hover.x,y:hover.y,button:'left',clickCount:1});
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:8,y:8});
  await evaluate('new Promise(r=>setTimeout(r,280))');
  check('click pins information while pointer leaves',await evaluate(`projectArchitecture.getState().pinned&&projectArchitecture.getState().infoVisible`));
  check('close information',await evaluate(`(()=>{document.getElementById('close-info').click();return !projectArchitecture.getState().infoVisible&&!projectArchitecture.getState().pinned})()`));

  await evaluate('architectureWorkspace.setHoverDetails(false)');
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:4,y:4});
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:hover.x,y:hover.y});
  check('architecture disabled hover hides details',await evaluate('!projectArchitecture.getState().infoVisible&&!projectArchitecture.getState().hoverDetails'));
  await send('Input.dispatchMouseEvent',{type:'mousePressed',x:hover.x,y:hover.y,button:'left',clickCount:1});
  await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:hover.x,y:hover.y,button:'left',clickCount:1});
  check('architecture click works with hover off',await evaluate('projectArchitecture.getState().pinned&&projectArchitecture.getState().infoVisible'));
  check('module focus clears old selection and pin',await evaluate(`(()=>{const b=document.querySelectorAll('.module-view')[1];if(!b)return true;b.click();return projectArchitecture.getState().selected===null&&!projectArchitecture.getState().pinned&&!document.querySelector('.node.dim')})()`));
  await evaluate('architectureWorkspace.setHoverDetails(true);projectArchitecture.fit()');
  const pan=await evaluate(`(()=>{const r=document.getElementById('diagram-shell').getBoundingClientRect();return {x:r.left+10,y:r.top+10,camera:projectArchitecture.getState().camera}})()`);
  await send('Input.dispatchMouseEvent',{type:'mousePressed',x:pan.x,y:pan.y,button:'left',clickCount:1});
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:pan.x+35,y:pan.y+25,button:'left',buttons:1});
  await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:pan.x+35,y:pan.y+25,button:'left',clickCount:1});
  const moved=await evaluate('projectArchitecture.getState().camera');
  check('two dimensional canvas panning',Math.abs(moved.cx-pan.camera.cx)>10&&Math.abs(moved.cy-pan.camera.cy)>10);
  await evaluate('projectArchitecture.fit()');
  await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]});
  await evaluate('new Promise(r=>setTimeout(r,100))');
  check('reduced motion preference respected',await evaluate(`!projectArchitecture.getState().motion&&(!document.querySelector('.flow')||getComputedStyle(document.querySelector('.flow')).display==='none')`));
  await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'no-preference'}]});
  await evaluate('new Promise(r=>setTimeout(r,80))');
  check('architecture nodes and edges render',await evaluate(`document.querySelectorAll('#architecture-svg .node').length===projectArchitecture.data.nodes.length&&document.querySelectorAll('#architecture-svg .edge').length===projectArchitecture.data.edges.length`));
  check('default no horizontal overflow',await evaluate('document.documentElement.scrollWidth<=innerWidth+1'));
  check('node text within authored rectangles',await evaluate(`(()=>{const data=projectArchitecture.data;return [...document.querySelectorAll('#architecture-svg .node')].every(g=>{const n=data.nodes.find(v=>v.id===g.dataset.id);return [...g.querySelectorAll('text')].every(t=>{const r=t.getBBox();return r.x>=n.x-1&&r.y>=n.y-1&&r.x+r.width<=n.x+n.width+1&&r.y+r.height<=n.y+n.height+1})})})()`));
  check('exact class names visible',await evaluate(`projectArchitecture.data.nodes.every(n=>(n.members||[]).every(m=>document.getElementById('architecture-svg').textContent.includes(m)))`));
  if(arg('--screenshots')){await capture('dark-desktop',1440,1100);const fullHeight=await evaluate('Math.ceil(document.documentElement.scrollHeight)');await capture('dark-full',1440,Math.min(5000,fullHeight))}
  check('node selection sources',await evaluate(`(()=>{const n=projectArchitecture.data.nodes[0];projectArchitecture.select(n.id);return projectArchitecture.getState().selected===n.id&&document.getElementById('architecture-details').textContent.includes(n.description)})()`));
  check('edge selection endpoints',await evaluate(`(()=>{const e=projectArchitecture.data.edges[0];if(!e)return true;projectArchitecture.select(e.id);return projectArchitecture.getState().selected===e.id&&[...document.querySelectorAll('#architecture-svg .node')].filter(n=>[e.from,e.to].includes(n.dataset.id)).every(n=>!n.classList.contains('dim'))})()`));
  if(arg('--screenshots')){await evaluate(`(()=>{const n=projectArchitecture.data.nodes.find(n=>n.id==='main-vm')||projectArchitecture.data.nodes[0];architectureWorkspace.fit({x:n.x-180,y:n.y-160,width:n.width+360,height:n.height+320});projectArchitecture.select(n.id)})()`);await evaluate('new Promise(r=>setTimeout(r,300))');await capture('hover-information',1440,1100);await evaluate('projectArchitecture.select(null);projectArchitecture.fit()')}
  check('zoom and fit controls',await evaluate(`(()=>{const before=projectArchitecture.getState().scale;document.getElementById('zoom-in').click();const after=projectArchitecture.getState().scale;document.getElementById('fit').click();return after>before})()`));
  await evaluate(`projectArchitecture.select(null);document.getElementById('theme-toggle').click()`);
  check('light theme',await evaluate('document.documentElement.dataset.theme === "light"'));
  check('architecture SVG export',await evaluate(`(async()=>{let blob;const originalURL=URL.createObjectURL,originalClick=HTMLAnchorElement.prototype.click;try{URL.createObjectURL=b=>{blob=b;return originalURL.call(URL,b)};HTMLAnchorElement.prototype.click=function(){};document.getElementById('export').click();if(!blob)return false;const xml=await blob.text();const doc=new DOMParser().parseFromString(xml,'image/svg+xml');return doc.querySelectorAll('parsererror').length===0&&doc.documentElement.getAttribute('data-theme')==='light'&&doc.querySelectorAll('.node').length===projectArchitecture.data.nodes.length}finally{URL.createObjectURL=originalURL;HTMLAnchorElement.prototype.click=originalClick}})()`));
  if(arg('--screenshots'))await capture('light-desktop',1440,1100);
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
  check('mobile no page horizontal overflow',await evaluate('document.documentElement.scrollWidth<=innerWidth+1'));
  check('mobile no page vertical scrolling',await evaluate('document.documentElement.scrollHeight<=innerHeight+1'));
  if(arg('--screenshots'))await capture('light-mobile',390,844);
 }else if(human){
  check('reader overview renders',await evaluate(`document.getElementById('overview-map').textContent.length>30&&projectOverview.data.components.length>0`));
  check('desktop no horizontal overflow',await evaluate('document.documentElement.scrollWidth<=innerWidth+1'));
  check('technical references initially collapsed',await evaluate(`document.querySelectorAll('details[open]').length===0`));
  check('reader purpose present',await evaluate(`document.body.textContent.includes(projectOverview.data.summary)`));
  check('raw index toolbar absent',await evaluate(`!document.getElementById('platform-filter')&&!document.getElementById('search')`));
  if(arg('--screenshots'))await capture('dark-desktop',1440,1000);
  check('component explanation',await evaluate(`(()=>{const c=projectOverview.data.components[0];projectOverview.select(c.id);return projectOverview.getState().selected===c.id&&document.getElementById('component-details').textContent.includes(c.description)})()`));
  check('journey selection',await evaluate(`(()=>{const journeys=projectOverview.data.journeys;const j=journeys[journeys.length-1];projectOverview.setJourney(j.id);return projectOverview.getState().journey===j.id&&document.getElementById('journey-view').textContent.includes(j.outcome)})()`));
  check('source evidence stays collapsed',await evaluate(`document.querySelectorAll('details[open]').length===0`));
  await evaluate(`document.getElementById('journey-view').scrollIntoView({block:'start'})`);
  if(arg('--screenshots'))await capture('dark-journey',1440,1000);
  await evaluate(`projectOverview.setJourney(projectOverview.data.journeys[0].id);scrollTo(0,0);document.getElementById('theme-toggle').click()`);
  check('light theme',await evaluate('document.documentElement.dataset.theme === "light"'));
  if(arg('--screenshots'))await capture('light-desktop',1440,1000);
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
  check('mobile no horizontal overflow',await evaluate('document.documentElement.scrollWidth<=innerWidth+1'));
  if(arg('--screenshots'))await capture('light-mobile',390,844);
  await evaluate(`document.getElementById('journey-view').scrollIntoView({block:'start'})`);
  if(arg('--screenshots'))await capture('light-mobile-journey',390,844);
 }else{
 check('nodes render',await evaluate('projectDiagram.graph.nodes.length===0 || projectDiagram.getState().visibleCount>0'));
 check('desktop no horizontal overflow',await evaluate('document.documentElement.scrollWidth<=innerWidth+1'));
 check('desktop controls in viewport',await evaluate(`(()=>{const b=document.getElementById('fit').getBoundingClientRect();return b.bottom<=innerHeight&&b.top>=0})()`));
 if(arg('--screenshots'))await capture('dark-desktop',1440,1000);
 check('pagination',await evaluate(`(()=>{const before=projectDiagram.getState();if(before.pages<=1)return true;document.getElementById('next-page').click();const after=projectDiagram.getState();document.getElementById('previous-page').click();return after.page===before.page+1&&projectDiagram.getState().page===before.page})()`));
 check('module filter',await evaluate(`(()=>{const filter=document.getElementById('module-filter');const value=filter.options[1]?.value;if(!value)return true;filter.value=value;filter.dispatchEvent(new Event('change'));const s=projectDiagram.getState();const ok=s.visibleCount>0&&s.visible.every(id=>projectDiagram.graph.nodes.find(n=>n.id===id).module===value);filter.value='';filter.dispatchEvent(new Event('change'));return ok})()`));
 check('zoom controls',await evaluate(`(()=>{const before=projectDiagram.getState().scale;document.getElementById('zoom-in').click();const after=projectDiagram.getState().scale;document.getElementById('fit').click();return after>before})()`));
 const drag=await evaluate(`(()=>{const r=document.getElementById('canvas').getBoundingClientRect();return {x:r.left+8,y:r.top+100,before:projectDiagram.getState().x}})()`);
 await send('Input.dispatchMouseEvent',{type:'mousePressed',x:drag.x,y:drag.y,button:'left',clickCount:1});
 await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:drag.x+25,y:drag.y+15,button:'left',buttons:1});
 await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:drag.x+25,y:drag.y+15,button:'left',clickCount:1});
 check('canvas panning',Math.abs((await evaluate('projectDiagram.getState().x'))-drag.before)>10);
 await evaluate(`document.getElementById('fit').click()`);
 check('selection opens details',await evaluate(`(()=>{const id=projectDiagram.getState().visible[0];if(!id)return true;projectDiagram.select(id);return projectDiagram.getState().selected===id&&document.getElementById('details').textContent.length>0})()`));
 check('keyboard selection and escape',await evaluate(`(()=>{const node=document.querySelector('#canvas .node');if(!node)return true;document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));const cleared=projectDiagram.getState().selected===null;node.focus();node.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));return cleared&&projectDiagram.getState().selected===node.dataset.id})()`));
 check('feature drilldown',await evaluate(`(()=>{const n=projectDiagram.graph.nodes.find(n=>n.kind==='feature');if(!n)return true;projectDiagram.setView('files',n.id);return projectDiagram.getState().view==='file'&&projectDiagram.getState().visibleCount>0})()`));
 check('symbol drilldown',await evaluate(`(()=>{const n=projectDiagram.graph.nodes.find(n=>n.kind==='symbol');if(!n)return true;projectDiagram.setView('symbols',n.parent);const s=projectDiagram.getState();return s.view==='symbol'&&s.visibleCount>0&&s.visible.every(id=>projectDiagram.graph.nodes.find(v=>v.id===id).parent===n.parent)})()`));
 check('empty search state',await evaluate(`(()=>{const s=document.getElementById('search');s.value='__no_such_symbol_38ff1__';s.dispatchEvent(new Event('input'));return projectDiagram.getState().visibleCount===0})()`));
 check('search restoration',await evaluate(`(()=>{const s=document.getElementById('search');s.value='';s.dispatchEvent(new Event('input'));return projectDiagram.graph.nodes.length===0||projectDiagram.getState().visibleCount>0})()`));
 check('recorded flow view',await evaluate(`(()=>{const flow=projectDiagram.graph.flows[0];if(!flow)return true;projectDiagram.setView('flows',flow.id);return projectDiagram.getState().view==='flow'&&projectDiagram.getState().visibleCount===flow.steps.length})()`));
 await evaluate(`projectDiagram.setView('features');document.getElementById('theme-toggle').click()`);
 check('light theme',await evaluate('document.documentElement.dataset.theme === "light"'));
 if(arg('--screenshots'))await capture('light-desktop',1440,1000);
 await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
 await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
 check('mobile no horizontal overflow',await evaluate('document.documentElement.scrollWidth<=innerWidth+1'));
 if(arg('--screenshots'))await capture('light-mobile',390,844);
 if(arg('--screenshots')){await evaluate(`document.getElementById('canvas').scrollIntoView({block:'start'})`);await capture('light-mobile-diagram',390,844)}
 }
 check('no JavaScript exceptions',exceptions.length===0);
 check('no remote requests',remoteRequests.length===0);
 report.status='pass';
}catch(e){report.errors.push(e.message);report.exceptions=exceptions;report.remote_requests=remoteRequests;process.exitCode=1}
finally{
 if(ws?.readyState===1){try{await send('Browser.close')}catch{}ws.close()}
 chrome?.kill();
 // Only remove the fresh profile created above under the operating system temp dir.
 if(path.dirname(profile)===os.tmpdir()&&path.basename(profile).startsWith('project-diagram-browser-')){
  try{await fs.rm(profile,{recursive:true,force:true,maxRetries:3,retryDelay:200})}catch{}
 }
 const receipt=artifact.replace(/\.html$/i,'')+'.browser-check.json';
 await fs.writeFile(receipt,JSON.stringify(report,null,2)+'\n');
 console.log(JSON.stringify({...report,receipt},null,2));
}
