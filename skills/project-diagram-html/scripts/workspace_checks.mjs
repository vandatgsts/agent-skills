export async function checkWorkspace({evaluate,check,send,capture,screenshots}) {
 check('architecture workspace default',await evaluate('adsPreview.getState().view==="architecture"'));
 await evaluate('new Promise(r=>setTimeout(r,600))');
 if(screenshots)await capture('architecture-initial',1440,1000);
 await evaluate(`adsPreview.setView('ads');new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))`);
 check('complete screen and key graph',await evaluate(`(()=>{const d=adsPreview.data,s=adsPreview.getState();const screens=new Set(d.placements.flatMap(p=>p.screens)),keys=new Set(d.placements.map(p=>p.key)),pairs=new Set(d.placements.flatMap(p=>p.screens.map(v=>v+'|'+p.key)));return s.screenCount===screens.size&&s.keyCount===keys.size&&s.edgeCount===pairs.size&&document.querySelectorAll('#world .node').length===screens.size+keys.size})()`));
 check('selection from key to all screens',await evaluate(`(()=>{const p=adsPreview.data.placements[0];adsPreview.selectKey(p.key);const expected=new Set(adsPreview.data.placements.filter(v=>v.key===p.key).flatMap(v=>v.screens).map(s=>'screen:'+s));return adsPreview.getState().neighbors.length===expected.size&&adsPreview.getState().neighbors.every(v=>expected.has(v))})()`));
 check('selection from screen to all keys',await evaluate(`(()=>{const screen=adsPreview.data.placements[0].screens[0];adsPreview.selectScreen(screen);const expected=new Set(adsPreview.data.placements.filter(p=>p.screens.includes(screen)).map(p=>'key:'+p.key));return adsPreview.getState().neighbors.length===expected.size&&adsPreview.getState().neighbors.every(v=>expected.has(v))})()`));
 if(screenshots)await capture('ads-selected',1440,1000);
 await evaluate('adsPreview.clearSelection();adsPreview.setHoverDetails(false)');
 const hover=await evaluate(`(()=>{const n=document.querySelector('#world .node'),r=n.getBoundingClientRect();return {id:n.dataset.id,x:r.x+r.width/2,y:r.y+r.height/2}})()`);
 await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:3,y:3});
 await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:hover.x,y:hover.y});
 check('disabled hover does not open details',await evaluate('!adsPreview.getState().infoVisible&&!adsPreview.getState().hoverDetails'));
 await send('Input.dispatchMouseEvent',{type:'mousePressed',x:hover.x,y:hover.y,button:'left',clickCount:1});
 await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:hover.x,y:hover.y,button:'left',clickCount:1});
 check('click still opens and pins with hover off',await evaluate('adsPreview.getState().infoVisible&&adsPreview.getState().pinned'));
 if(screenshots)await capture('ads-hover-off-click',1440,1000);
 await evaluate('adsPreview.clearSelection();adsPreview.setHoverDetails(true)');
 await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:3,y:3});
 await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:hover.x,y:hover.y});
 check('hover can be enabled again',await evaluate('adsPreview.getState().infoVisible&&adsPreview.getState().hoverDetails'));
 await evaluate('adsPreview.clearSelection()');
 for(let i=0;i<2;i++){
  await evaluate(`adsPreview.setView('architecture');new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))`);
  check('architecture visible after switch '+i,await evaluate('!document.getElementById("architecture-frame").hidden&&getComputedStyle(document.getElementById("canvas")).display==="none"'));
  await evaluate(`adsPreview.setView('ads');new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))`);
  check('Ads visible without extra click '+i,await evaluate('document.getElementById("architecture-frame").hidden&&!document.getElementById("canvas").hasAttribute("hidden")&&document.querySelectorAll("#world .node").length===adsPreview.getState().visibleCount'));
 }
 check('desktop no page scrolling',await evaluate('document.documentElement.scrollHeight<=innerHeight+1&&document.documentElement.scrollWidth<=innerWidth+1'));
 if(screenshots)await capture('ads-all',1440,1000);
 await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
 await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
 check('mobile no page scrolling',await evaluate('document.documentElement.scrollHeight<=innerHeight+1&&document.documentElement.scrollWidth<=innerWidth+1'));
 if(screenshots)await capture('ads-mobile',390,844);
}
