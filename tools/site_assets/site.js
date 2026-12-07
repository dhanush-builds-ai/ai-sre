(function(){
 var d=document,b=d.body,$=function(s,r){return[].slice.call((r||d).querySelectorAll(s))};
 var t=d.querySelector('.theme');if(t)t.onclick=function(){var n=d.documentElement.dataset.theme==='dark'?'light':'dark';d.documentElement.dataset.theme=n;try{localStorage.setItem('sre-theme',n)}catch(e){}};
 var m=d.querySelector('.navbtn');if(m)m.onclick=function(){b.classList.toggle('nav')};
 $('.side a').forEach(function(a){a.addEventListener('click',function(){b.classList.remove('nav')})});
 // console preview: scale the 1440px-wide iframe to its frame
 var fr=d.querySelector('.frame iframe');function fit(){if(fr)fr.style.transform='scale('+fr.parentNode.clientWidth/1440+')'}fit();addEventListener('resize',fit);
 // wide tables scroll inside a wrapper
 $('main table').forEach(function(x){if(!x.closest('.tw,.fig')){var w=d.createElement('div');w.className='tw';x.parentNode.insertBefore(w,x);w.appendChild(x)}});
 // click a diagram to enlarge
 var lb=d.querySelector('.lb');
 $('.fig svg').forEach(function(s){s.addEventListener('click',function(){lb.innerHTML='';var c=s.cloneNode(true);c.removeAttribute('style');lb.appendChild(c);lb.hidden=false})});
 if(lb){lb.onclick=function(){lb.hidden=true};d.addEventListener('keydown',function(e){if(e.key==='Escape')lb.hidden=true})}
 // highlight current section in the sidebar
 var links=$('.toc a');if(links.length&&'IntersectionObserver'in window){
  var map={};links.forEach(function(a){map[a.getAttribute('href').slice(1)]=a});
  var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){links.forEach(function(a){a.classList.remove('on')});map[e.target.id].classList.add('on');map[e.target.id].scrollIntoView({block:'nearest'})}})},{rootMargin:'-60px 0px -75% 0px'});
  Object.keys(map).forEach(function(i){var h=d.getElementById(i);if(h)io.observe(h)})}
})();
