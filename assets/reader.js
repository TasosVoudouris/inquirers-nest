const selector=document.getElementById('edition-select');
if(selector)selector.addEventListener('change',()=>location.assign(selector.value));
const focus=document.getElementById('focus-reader');
if(focus&&document.getElementById('reader-frame')){focus.hidden=false;focus.setAttribute('aria-pressed','false');focus.addEventListener('click',()=>{const on=document.body.classList.toggle('reader-focus');focus.textContent=on?'Exit focus mode':'Focus mode';focus.setAttribute('aria-pressed',String(on));});document.addEventListener('keydown',e=>{if(e.key==='Escape'&&document.body.classList.contains('reader-focus'))focus.click();});}
