/* Sem bibliotecas, sem requisições, sem armazenamento: funciona offline. */
(() => {
  'use strict';
  const themes = {
    'ifsp': ['IFSP Campinas', 'Engenharia Elétrica', 'Sua próxima conquista\ncomeça aqui.', 'Conhecimento que transforma. Um dia de cada vez.', 'CÂMPUS CAMPINAS · IFSP', 'circuit'],
    'natal': ['Natal', 'Uma pausa para celebrar', 'Que venha uma\nnova temporada.', 'Entre uma entrega e outra, um pouco de magia.', 'DEZEMBRO · BOAS FESTAS', 'snow'],
    'rdr2': ['Red Dead Redemption 2', 'O espírito de Arthur Morgan', 'Mais um dia.\nMais uma missão.', 'Siga em frente. Sua história ainda está sendo escrita.', 'THE HEARTLANDS · 1899', 'dust'],
    'dark-souls': ['Dark Souls', 'A chama não se apaga', 'Não desista,\nescolhido.', 'Cada tentativa te leva um pouco mais longe.', 'BONFIRE · RESTORED', 'embers'],
    'elden-ring': ['Elden Ring', 'Sob a luz da Térvore', 'Trace seu\npróprio destino.', 'A graça aponta o caminho. O próximo passo é seu.', 'THE LANDS BETWEEN', 'gold'],
    'phantom-blade': ['Phantom Blade', 'Entre tinta e aço', 'Disciplina.\nPrecisão. Silêncio.', 'Domine a arte de fazer uma coisa de cada vez.', 'WUXIA · JADE & INK', 'rain'],
    'ghost-of-tsushima': ['Ghost of Tsushima', 'O caminho do vento', 'Encontre seu\nequilíbrio.', 'A beleza está no caminho, não apenas na chegada.', 'TSUSHIMA · JAPÃO', 'leaves'],
    'm3-competition': ['M3 Competition', 'Driven by ambition', 'Foco no próximo\nnível.', 'Precisão em cada detalhe. Performance em cada entrega.', 'M3 COMPETITION · G80', 'speed']
  };
  const root=document.documentElement, select=document.querySelector('[data-theme-select]'), toggle=document.querySelector('[data-effects-toggle]'), scene=document.querySelector('.scene'), canvas=document.querySelector('[data-theme-canvas]');
  if (!scene || !canvas) return;
  const ctx=canvas.getContext('2d'); if (!ctx) return;
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
  let theme='ifsp', frame=0, particles=[], width=1, height=1, previous=0;
  const enabled=()=>root.dataset.effects!=='off' && !reduced.matches && !document.hidden;
  function resize() { const r=scene.getBoundingClientRect(); width=r.width;height=r.height;const dpr=Math.min(window.devicePixelRatio||1,2);canvas.width=width*dpr;canvas.height=height*dpr;ctx.setTransform(dpr,0,0,dpr,0,0); particles=Array.from({length:width<500?24:48},()=>({x:Math.random()*width,y:Math.random()*height,s:1+Math.random()*3,v:.4+Math.random()*1.3,phase:Math.random()*6.28})); }
  function draw(now) {
    if (!enabled()) { frame=0; ctx.clearRect(0,0,width,height);return; }
    const delta=Math.min((now-previous)/16.67,2)||1;previous=now;
    ctx.clearRect(0,0,width,height);ctx.fillStyle=getComputedStyle(canvas).color;ctx.strokeStyle=ctx.fillStyle;
    const type=themes[theme][5];
    for(const p of particles) {
      ctx.globalAlpha=.25+(p.s/4)*.5;
      if(type==='rain'||type==='speed') { p.x+=(type==='speed'?-9:1.5)*p.v*delta;p.y+=(type==='rain'?7:0)*p.v*delta;ctx.lineWidth=type==='rain'?.7:1.2;ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(p.x+(type==='speed'?40:4),p.y+(type==='rain'?17:0));ctx.stroke(); }
      else if(type==='circuit') { p.x+=p.v*2*delta; const y=Math.floor(p.y/32)*32;ctx.fillRect(p.x,y,14+p.s*3,1);ctx.fillRect(p.x+14+p.s*3,y,2,3); }
      else if(type==='leaves') { p.x+=p.v*delta;p.y+=.7*p.v*delta;ctx.save();ctx.translate(p.x+Math.sin(now/1200+p.phase)*12,p.y);ctx.rotate(now/2200+p.phase);ctx.beginPath();ctx.ellipse(0,0,p.s*1.7,p.s*.65,0,0,Math.PI*2);ctx.fill();ctx.restore(); }
      else { p.y+=(type==='snow'?1:-.6)*p.v*delta;p.x+=Math.sin(now/1800+p.phase)*.25*delta;ctx.beginPath();if(type==='gold'){ctx.moveTo(p.x,p.y-3);ctx.lineTo(p.x+2,p.y);ctx.lineTo(p.x,p.y+3);ctx.lineTo(p.x-2,p.y);ctx.closePath();}else if(type==='embers'||type==='dust'){ctx.rect(p.x,p.y,p.s,p.s*.6);}else{ctx.arc(p.x,p.y,p.s*.65,0,Math.PI*2);}ctx.fill(); }
      if(p.x>width+50)p.x=-50;if(p.x<-50)p.x=width+50;if(p.y>height+20)p.y=-20;if(p.y<-20)p.y=height+20;
    }
    ctx.globalAlpha=1;frame=requestAnimationFrame(draw);
  }
  function start(){ if(frame)cancelAnimationFrame(frame); frame=0;previous=performance.now();if(enabled())frame=requestAnimationFrame(draw);else ctx.clearRect(0,0,width,height); }
  function setTheme(value) {
    if(!Object.hasOwn(themes,value))return;theme=value;root.dataset.theme=value;
    const t=themes[value];for(const [selector,text] of [['[data-scene-tag]',t[1]],['[data-scene-title]',t[2]],['[data-scene-description]',t[3]],['[data-scene-foot]',t[4]]]){const el=document.querySelector(selector);if(el)el.textContent=text;}
    if(select)select.value=value;
    const logo=document.querySelector('[data-ifsp-logo]');if(logo)logo.src=(value==='ifsp'||value==='ghost-of-tsushima')?'./temas/assets/ifsp-light.png':'./temas/assets/ifsp-dark.png';
    scene.classList.remove('theme-enter');void scene.offsetWidth;scene.classList.add('theme-enter');resize();start();
    document.dispatchEvent(new CustomEvent('academic-theme-change',{detail:{theme:value,effect:t[5]}}));
  }
  select?.addEventListener('change',e=>setTheme(e.target.value));
  toggle?.addEventListener('change',e=>{root.dataset.effects=e.target.checked?'on':'off';start();});
  scene.addEventListener('pointermove',e=>{if(!enabled()||e.pointerType==='touch')return;const r=scene.getBoundingClientRect();scene.style.setProperty('--scene-x',`${(e.clientX-r.left-r.width/2)*.012}px`);scene.style.setProperty('--scene-y',`${(e.clientY-r.top-r.height/2)*.016}px`);});
  scene.addEventListener('pointerleave',()=>{scene.style.setProperty('--scene-x','0px');scene.style.setProperty('--scene-y','0px');});
  new ResizeObserver(()=>{resize();start();}).observe(scene);document.addEventListener('visibilitychange',start);reduced.addEventListener('change',start);
  window.AcademicThemes={setTheme,available:Object.keys(themes)};
  setTheme(root.dataset.theme||'ifsp');
})();
