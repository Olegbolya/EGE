'use strict';
(async()=>{
  const doc=new URLSearchParams(location.search).get('doc');
  const status=document.getElementById('status');
  if(!['terms','privacy','consent'].includes(doc)){status.textContent='Документ не найден.';return;}
  try{const r=await fetch('/api/beta/legal/'+doc,{cache:'no-store'});const d=await r.json();if(!r.ok)throw Error(d.detail||'Документ недоступен.');status.textContent='Версия: '+d.version;document.getElementById('document').textContent=d.text;}
  catch(e){status.textContent=e.message;}
})();
