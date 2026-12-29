(function(){
  // Mobile menu
  var header=document.querySelector('header'),toggle=header.querySelector('.menu-toggle');
  function menu(on){toggle.setAttribute('aria-expanded',on?'true':'false')}
  function isOpen(){return toggle.getAttribute('aria-expanded')==='true'}
  toggle.addEventListener('click',function(){menu(!isOpen())});
  document.addEventListener('click',function(e){if(isOpen()&&!header.contains(e.target))menu(false)});

  // Enlarged view
  var lb=document.getElementById('lb'),im=lb.querySelector('img'),cap=lb.querySelector('.cap'),x=lb.querySelector('.close'),last=null;
  function close(){if(lb.hidden)return;lb.classList.remove('on');lb.hidden=true;document.body.style.overflow='';if(last)last.focus()}
  document.querySelectorAll('[data-view]').forEach(function(b){b.addEventListener('click',function(){
    last=b;im.src=b.dataset.view;im.alt=b.dataset.alt;cap.textContent=b.dataset.cap;lb.hidden=false;lb.classList.add('on');document.body.style.overflow='hidden';x.focus()})});
  lb.addEventListener('click',close);
  lb.addEventListener('keydown',function(e){if(e.key==='Tab'){e.preventDefault();x.focus()}});
  document.addEventListener('keydown',function(e){if(e.key!=='Escape')return;if(isOpen()){menu(false);toggle.focus()}close()});

  // Inquiry form: preselect the work, send, then show the thank-you page
  var f=document.querySelector('form[name="inquiry"]');
  if(f){
    var pick=function(){var o=f.querySelector('option[data-slug="'+location.hash.slice(1).replace(/[^a-z0-9-]/g,'')+'"]');if(o)o.selected=true};
    pick();addEventListener('hashchange',pick);
    var b=f.querySelector('.btn'),err=document.getElementById('form-error');
    var say={n:'Please enter your name.',e:'Please enter a valid email address.',m:'Please add a short message.'};
    f.noValidate=true;
    var check=function(id){var i=document.getElementById(id),ok=i.checkValidity()&&!!i.value.trim();
      if(ok)i.removeAttribute('aria-invalid');else i.setAttribute('aria-invalid','true');
      document.getElementById(id+'-e').textContent=ok?'':say[id];return ok};
    ['n','e','m'].forEach(function(id){document.getElementById(id).addEventListener('input',function(){if(this.hasAttribute('aria-invalid'))check(id)})});
    f.addEventListener('submit',function(e){
      e.preventDefault();err.hidden=true;
      var bad=['n','e','m'].filter(function(id){return !check(id)});
      if(bad.length){document.getElementById(bad[0]).focus();return}
      b.disabled=true;b.textContent='Sending';
      fetch(f.action,{method:'POST',body:new FormData(f),headers:{'Accept':'application/json'}})
        .then(function(r){if(!r.ok)throw new Error(r.status);try{sessionStorage.setItem('csi-sent','1')}catch(x){}location.href=f.dataset.next})
        .catch(function(){b.disabled=false;b.textContent='Send inquiry';err.hidden=false});
    });
  }

  // Thank-you page: the confirmation shows only after a submission that succeeded
  var sent=document.getElementById('sent');
  if(sent){var ok=false;try{ok=sessionStorage.getItem('csi-sent')==='1';sessionStorage.removeItem('csi-sent')}catch(x){}
    if(ok){sent.hidden=false;document.getElementById('unsent').hidden=true}}

  // Gentle reveal (content stays visible without scripts)
  if('IntersectionObserver' in window&&!matchMedia('(prefers-reduced-motion: reduce)').matches){
    var io=new IntersectionObserver(function(es){es.forEach(function(q){if(q.isIntersecting){q.target.classList.add('in');io.unobserve(q.target)}})},{threshold:.05});
    document.documentElement.classList.add('has-reveal');
    document.querySelectorAll('.fade').forEach(function(el){io.observe(el)});
  }
})();
