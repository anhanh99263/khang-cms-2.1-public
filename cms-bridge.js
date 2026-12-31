/* CMS 2.0 bridge: editing is active only inside admin.html iframe. */
(()=>{
 if(window.parent===window)return;
 const send=(type,data={})=>parent.postMessage({source:'khang-cms',type,...data},'*');
 let selected=null,arrange=false,dragged=null,originalBody='';
 const excluded=new Set(['HTML','BODY','HEAD','SCRIPT','STYLE','LINK','META','CANVAS']);
 const safe=el=>el&&el.nodeType===1&&!excluded.has(el.tagName)&&!el.closest('#snowCanvas,.santa-sleigh');
 const isDropZone=el=>!!(el&&el.matches('[data-cms-container],.cms-column'));
 const canNest=(zone,e)=>{if(!zone)return false;const r=zone.getBoundingClientRect(),x=(e.clientX-r.left)/Math.max(1,r.width),y=(e.clientY-r.top)/Math.max(1,r.height);return x>.2&&x<.8&&y>.2&&y<.8};
 const clearDrop=()=>{document.querySelectorAll('[data-cms-drop-hover]').forEach(x=>{x.removeAttribute('data-cms-drop-hover');x.style.outline='';x.style.outlineOffset='';});};
 const cssPath=el=>{if(el.id)return '#'+CSS.escape(el.id);let p=[];while(el&&el.nodeType===1&&el!==document.body){let s=el.tagName.toLowerCase();if(el.parentElement){const same=[...el.parentElement.children].filter(x=>x.tagName===el.tagName);if(same.length>1)s+=':nth-of-type('+(same.indexOf(el)+1)+')'}p.unshift(s);el=el.parentElement}return 'body > '+p.join(' > ')};
 const pathEl=p=>{try{return document.querySelector(p)}catch{return null}};
 const hex=v=>{const m=(v||'').match(/\d+/g);return m&&m.length>=3?'#'+m.slice(0,3).map(x=>(+x).toString(16).padStart(2,'0')).join(''):'#ffffff'};
 function describe(el){const c=getComputedStyle(el);return {tag:el.tagName.toLowerCase(),path:cssPath(el),html:el.innerHTML,href:el.getAttribute('href')||'',src:el.getAttribute('src')||'',alt:el.getAttribute('alt')||'',color:hex(c.color),background:c.backgroundColor==='rgba(0, 0, 0, 0)'?'':hex(c.backgroundColor),fontSize:el.style.fontSize||'',radius:el.style.borderRadius||'',padding:el.style.padding||'',width:el.style.width||'',align:el.style.textAlign||''}}
 function select(el){if(!safe(el))return;if(selected){selected.style.outline=selected.dataset.cmsOutline||'';selected.style.outlineOffset=''}selected=el;el.dataset.cmsOutline=el.style.outline||'';el.style.outline='2px solid #ff8b35';el.style.outlineOffset='2px';send('selected',{element:describe(el)})}
 function cleanClone(){const clone=document.documentElement.cloneNode(true);clone.querySelectorAll('[data-cms-outline]').forEach(x=>x.removeAttribute('data-cms-outline'));clone.querySelectorAll('[draggable]').forEach(x=>x.removeAttribute('draggable'));clone.querySelectorAll('[data-cms-drop-hover]').forEach(x=>x.removeAttribute('data-cms-drop-hover'));clone.querySelectorAll('*').forEach(x=>{x.style.outline='';x.style.outlineOffset='';x.style.opacity=''});return '<!doctype html>\n'+clone.outerHTML}
 function changed(){send('changed',{html:document.body.innerHTML})}
 function insertHTML(html){let target=selected&&safe(selected)?selected:null;if(target&&target!==document.body&&!['SECTION','MAIN','DIV','ARTICLE','NAV','ASIDE','UL','OL','LI'].includes(target.tagName)&&!isDropZone(target))target=target.parentElement; if(!target||target===document.body)target=document.querySelector('.content')||document.querySelector('main')||document.body;const t=document.createElement('template');t.innerHTML=html.trim();const node=t.content.firstElementChild;if(!node)return;target.appendChild(node);select(node);changed()}
 document.addEventListener('click',e=>{if(e.altKey)return;let el=e.target;while(el&&!safe(el))el=el.parentElement;if(!el)return;e.preventDefault();e.stopPropagation();select(el)},true);
 document.addEventListener('dragstart',e=>{if(!arrange){e.preventDefault();return}let el=e.target;while(el&&!safe(el))el=el.parentElement;if(!el||el===document.body){e.preventDefault();return}dragged=el;e.dataTransfer.effectAllowed='move';e.dataTransfer.setData('text/plain','khang-cms-widget');el.style.opacity='.45'},true);
 let hoveredDrop=null;
 document.addEventListener('dragend',()=>{if(dragged)dragged.style.opacity='';clearDrop();hoveredDrop=null;dragged=null},true);
 document.addEventListener('dragover',e=>{if(!arrange||!dragged)return;e.preventDefault();e.dataTransfer.dropEffect='move';let z=e.target.closest&&e.target.closest('[data-cms-container],.cms-column');if(z&&(z===dragged||dragged.contains(z)||!canNest(z,e)))z=null;if(z!==hoveredDrop){clearDrop();hoveredDrop=z;if(z){z.setAttribute('data-cms-drop-hover','1');z.style.outline='2px dashed #2878ee';z.style.outlineOffset='-4px';}}},true);
 document.addEventListener('dragleave',e=>{if(hoveredDrop&&!hoveredDrop.contains(e.relatedTarget)){clearDrop();hoveredDrop=null}},true);
 document.addEventListener('drop',e=>{if(!arrange||!dragged)return;e.preventDefault();e.stopPropagation();let zone=e.target.closest&&e.target.closest('[data-cms-container],.cms-column');if(zone&&(zone===dragged||dragged.contains(zone)||!canNest(zone,e)))zone=null;
   if(zone){zone.appendChild(dragged);}
   else {let target=e.target;while(target&&(!safe(target)||target===dragged||dragged.contains(target)))target=target.parentElement;if(target&&target.parentElement===dragged.parentElement){const r=target.getBoundingClientRect(),after=e.clientY>r.top+r.height/2;target.parentElement.insertBefore(dragged,after?target.nextSibling:target);}}
   dragged.style.opacity='';clearDrop();hoveredDrop=null;select(dragged);dragged=null;changed();},true);
 window.addEventListener('message',e=>{const m=e.data;if(!m||m.source!=='khang-cms-parent')return;
 if(m.type==='apply'){const el=pathEl(m.path);if(!el)return;const p=m.patch||{};if('html'in p)el.innerHTML=p.html;if('href'in p){if(p.href)el.setAttribute('href',p.href);else el.removeAttribute('href')}if('src'in p&&p.src)el.setAttribute('src',p.src);if('alt'in p)el.setAttribute('alt',p.alt);for(const [k,v] of Object.entries({color:p.color,backgroundColor:p.background,fontSize:p.fontSize,borderRadius:p.radius,padding:p.padding,width:p.width,textAlign:p.align}))if(v)el.style[k]=v;select(el);changed()}
 if(m.type==='resetStyle'){const el=pathEl(m.path);if(el){el.removeAttribute('style');select(el);changed()}}
 if(m.type==='toggleHidden'){const el=pathEl(m.path);if(el){el.hidden=!el.hidden;changed();select(el)}}
 if(m.type==='editText'){const el=pathEl(m.path);if(el){el.contentEditable='true';el.focus();el.addEventListener('blur',()=>{el.contentEditable='false';changed()},{once:true})}}
 if(m.type==='arrange'){arrange=!!m.enabled;document.querySelectorAll('body *').forEach(el=>{if(safe(el))el.draggable=arrange})}
 if(m.type==='addWidget')insertHTML(m.html);
 if(m.type==='addImage')insertHTML('<figure class="cms-widget" style="margin:16px 0"><img src="'+m.src+'" alt="'+String(m.alt||'').replace(/[&<>"']/g,'')+'" style="max-width:100%;height:auto;border-radius:12px"></figure>');
 if(m.type==='duplicate'){const el=pathEl(m.path);if(el&&el.parentElement){const c=el.cloneNode(true);c.removeAttribute('id');el.after(c);select(c);changed()}}
 if(m.type==='remove'){const el=pathEl(m.path);if(el&&el.parentElement&&!['HEADER','FOOTER','MAIN'].includes(el.tagName)){el.remove();selected=null;send('selected',{element:null});changed()}}
 if(m.type==='snapshot')send('snapshot',{html:document.body.innerHTML});
 if(m.type==='restoreHtml'){document.body.innerHTML=m.html;selected=null;send('snapshot',{html:document.body.innerHTML})}
 if(m.type==='getExport'){send('exported',{html:cleanClone()})}
 if(m.type==='getProject'){const p={version:2,html:document.body.innerHTML,title:document.title,updated:new Date().toISOString()};send('exported',{html:JSON.stringify(p,null,2),project:true})}
 if(m.type==='reset'){location.reload();}
 });
 send('ready');
})();