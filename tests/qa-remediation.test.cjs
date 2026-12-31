const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.resolve(__dirname,'..');
const rooms = ['archives','a-thousand-pikes','council','vault','tol-manor','cracked-hammer','street'];
const src = room => fs.readFileSync(path.join(root,'rooms',room,'js/main.js'),'utf8');
for (const room of rooms) {
  const s=src(room);
  test(room+' does not rotate camera during Rift return or completion',()=>{
    const a=s.indexOf('bolt=B.mode==="look"');
    const b=s.indexOf('});',a);
    assert.ok(a>0 && b>a);
    const start=s.lastIndexOf('e=>{',a);
    const code=s.slice(start,b+1);
    const ptsName=code.match(/const p=(\w+)\.get/)[1];
    let camera=0,drag=0;
    const p={x:0,y:0};
    const ctx={B:{mode:'back',down:false},[ptsName]:new Map([[1,p]]),lastX:0,lastY:0,S3:{climb:false},innerWidth:1000,touch:false,busy:false,rig:{drag(){camera++}},drag(){drag++}};
    const move=vm.runInNewContext(code,ctx);
    const ev={pointerId:1,pointerType:'mouse',clientX:20,clientY:4};
    move(ev);ctx.B.mode='over';move({...ev,clientX:50});assert.equal(camera,0);
    ctx.B.mode='';move({...ev,clientX:70});assert.equal(camera,1);
    ctx.B.mode='turn';move({...ev,clientX:90});assert.equal(drag,1);
  });
  if (!s.includes('function slam(){')) continue;
  test(room+' preserves obstruction feedback and still reports a real short drag',()=>{
    const a=s.indexOf('function pulling(dt,o)'), b=s.indexOf('was=m}',a)+6;
    assert.ok(a>=0 && b>a);
    const hints=[];
    const ctx={was:'',age:0,wrong:false,strain:0,prog:0,peeks:0,who:null,told:'',shown:0,el:null,innerWidth:1000,arrow:()=>({style:{}}),HALL:{no(){}},buzz(){}};
    const f=vm.runInNewContext('('+s.slice(a,b)+')',ctx);
    const B={mode:'turn',from:0,want:.46,blocked:false};
    const o={B,p:.54,ONE:0,touch:false,turns:0,key:'',hint:(...args)=>hints.push(args)};
    f(.1,o); B.blocked=true;B.mode='back';f(.1,o);
    assert.equal(hints.some(x=>x[0]==='short'),false);
    B.mode='turn';B.blocked=false;f(.1,o);B.mode='back';f(.1,o);
    assert.equal(hints.at(-1)[0],'short');
  });
  test(room+' blocked landing cannot commit; valid turn can commit',()=>{
    const a=s.indexOf('function slam(){'), b=s.indexOf('function drag(',a);
    const code=s.slice(a,b);
    // Extract the actual room-specific world constant and sound variable names.
    const one=code.match(/B.from===(ONE\d*)/)[1];
    const tag=code.match(/hint\(`no\$\{(\w+)\}/)[1];
    const buzz=code.match(/(buzz\d*)\(\[40/)[1];
    let committed=0,backs=0;
    const hints=[];
    const B={mode:'turn',from:0,want:.1,land:{no:'Obstruction'}};
    const ctx={B,[one]:0,[tag]:'x',[buzz]:()=>{},HALL:{no(){}},SFX:{stamp(){}},me:{},hint:(...a)=>hints.push(a),progress:()=>.54,back:()=>{B.mode='back';backs++},commit:()=>committed++};
    vm.runInNewContext(code+';endTurn()',ctx);
    assert.equal(committed,0);assert.equal(backs,1);assert.equal(B.blocked,true);assert.equal(hints[0][1],'Obstruction');
    B.mode='turn';B.blocked=false;B.land={};vm.runInNewContext(code+';endTurn()',ctx);
    assert.equal(committed,1);assert.equal(B.blocked,false);
    B.mode='turn';B.want=.8;vm.runInNewContext(code+';endTurn()',ctx);
    assert.equal(committed,1);assert.equal(backs,2);
  });
}
test('hammer task and hints match the pour puzzle',()=>{
  const s=src('cracked-hammer');
  assert.ok(s.includes('t:"Ask about the hammer"'));
  assert.ok(!s.includes('t:"Take the hammer"'));
  assert.ok(s.includes('S3.told?"Take the ladle by the pool, then stand over the crack."'));
  assert.ok(s.includes('Fill the ladle, stand over the crack, and pour as Leba’s weight comes down.'));
});
test('robe guidance names world and building without altering gate condition',()=>{
  for(const file of ['js/game.js',...rooms.map(r=>'rooms/'+r+'/js/main.js'),'rooms/the-ending/js/main.js']){
    const s=fs.readFileSync(path.join(root,file),'utf8');
    assert.match(s,/out:\["hall","square"\],in:\["archives","class"\],rule:s=>s.w===ONE\d*\?solved\(s,"chair"\)\?"":"Magicians only\. Your robe is in World 2/);
  }
  assert.ok(src('archives').includes('On the Templu’s third floor, hold at the loose pike'));
});
test('world indicator changes with committed world and is hidden before Rift discovery',()=>{
  const s=fs.readFileSync(path.join(root,'js/game.js'),'utf8');
  const a=s.indexOf('var updateWorldLabel='),b=s.indexOf('var updateRiftWarn=',a);
  const label={hidden:true,textContent:''};
  const ctx={now:{place:'manor',w:0},here2:{},TWO:1,$:()=>label};
  vm.runInNewContext(s.slice(a,b)+'updateWorldLabel()',ctx);
  assert.equal(label.textContent,'World 1');assert.equal(label.hidden,false);
  ctx.now.w=1;vm.runInNewContext('updateWorldLabel()',ctx);
  assert.equal(label.textContent,'World 2');
  ctx.now.place='rock';vm.runInNewContext('updateWorldLabel()',ctx);assert.equal(label.hidden,true);
  ctx.here2=null;vm.runInNewContext('updateWorldLabel()',ctx);assert.equal(label.hidden,true);
});
test('pour recorder remains bounded through 2000 samples; archived runs are bounded',()=>{
 const s=src('cracked-hammer'),a=s.indexOf('if(run&&S3.w===ONE5&&(runT-=dt)<=0)'),b=s.indexOf('}function stuck()',a);
 assert.ok(a>=0 && b>a);
 const code=s.slice(a,b);
 const ctx={run:[],S3:{w:0,ladle:true},ONE5:0,runT:0,dt:.11,me:{p:{x:-7.95,z:-1.93},yaw:.12,cat:{upright:true}}};
 for(let i=0;i<2000;i++) vm.runInNewContext(code,ctx);
 assert.equal(ctx.run.length,600);
 const dir=path.join(root,'playtests/archive-2026-12-29/door3-saves');
 let checked=0;
 for(const n of fs.readdirSync(dir).filter(n=>n.endsWith('.json'))){
  let s=JSON.parse(fs.readFileSync(path.join(dir,n),'utf8'));
  if(s['nyandor-game'])s=JSON.parse(s['nyandor-game']);
  for(const state of [s.now,s.mark])if(Array.isArray(state?.run)){assert.ok(state.run.length<=600);checked++}
 }
 assert.ok(checked>0);
});
test('Acolyte hint persists and specifies actual World 1 drag direction',()=>{
 const s=src('street'),a=s.indexOf('function ask(){if(busy||B.mode||S3.over||!me)'),b=s.indexOf('hintButton(ask)',a);
 let hint='';
 const ctx={busy:false,B:{mode:null},S3:{over:false,w:0,may:true},me:{},ONE5:0,touch:false,SFX:{page(){}},up:()=>true,brief:t=>{hint=t},whereNext:()=>'Go to the Templu'};
 vm.runInNewContext(s.slice(a,b)+';ask()',ctx);assert.match(hint,/right to left/);
 ctx.S3.may=false;vm.runInNewContext('ask()',ctx);assert.equal(hint,'Go to the Templu');
});
test('Manor honey hint remains in kitchen; wrong-world fallback gives direction',()=>{
 const s=src('tol-manor');
 assert.ok(s.includes('Hide it somewhere here in the kitchen'));
 const a=s.indexOf('function ask(){if(busy||B.mode)return;if(S3.part==="morning")'),b=s.indexOf('function goal(',a);
 let hint='';
 const ctx={busy:false,B:{mode:null},S3:{part:5,w:1,q:''},SFX:{page(){}},HINTS:{},asked:{q:'',n:0},TWO5:Number(s.match(/var TWO5=(\d)/)[1]),ONE7:Number(s.match(/var ONE7=(\d)/)[1]),hint:(k,t)=>{hint=t},whereNext:()=>''};
 vm.runInNewContext(s.slice(a,b)+';ask()',ctx);assert.match(hint,/World 1/);
 ctx.S3.part=6;ctx.S3.w=0;vm.runInNewContext('ask()',ctx);assert.match(hint,/World 2/);
});
test('post-pages map objective is distinct from pre-pages objective',()=>{
 const s=fs.readFileSync(path.join(root,'js/game.js'),'utf8'),a=s.indexOf('five:s=>'),b=s.indexOf(',brine:',a);
 const f=vm.runInNewContext('('+s.slice(a+5,b)+')');
 const save={place:'manor',rooms:{manor:{leaves:false}}};
 assert.match(f(save).join(' '),/Sol’s pages are in there/);
 save.rooms.manor.leaves=true;
 assert.match(f(save).join(' '),/You have Sol’s pages/);
 save.rooms.manor={night:true,tuna:true,salt:true};assert.match(f(save).join(' '),/packed the tuna and salt. Return to the kitchen/);
 save.rooms.manor.supper=true;assert.match(f(save).join(' '),/laughter from the dining room/);
 assert.ok(src('tol-manor').includes('S3.leaves=true;if(J)remember({leaves:true})'));
});
test('loose pike takes precedence over Syrass after the lesson, not before it',()=>{
 const s=src('archives'),a=s.indexOf('function offers(){'),b=s.indexOf('var KEY="nyandor-archives"',a);
 const S4={w:1,area:'f3',piked:false,taught:false};
 const ctx={S4,ONE4:0,busy:false,B:{mode:null},W:{on:false},J:true,ways2:()=>null,sights:()=>null,isOpen:()=>false,at:()=>true,by:()=>true,SPOT:{pike:{}},A:{syrass:{}},lesson:()=>{},piked:()=>{}};
 const f=vm.runInNewContext('('+s.slice(a,b)+')',ctx);
 assert.equal(f().t,'Syrass');S4.taught=true;assert.equal(f().t,'Give it your weight');assert.equal(f().hold,true);
});
test('Manor emergency position recovery runs before physics can clamp away an invalid coordinate',()=>{
 const s=src('tol-manor'),a=s.indexOf('if(!roof.out&&!busy&&(me.p.y<-4.1'),b=s.indexOf('me.update(dt,w',a);
 assert.ok(a>0&&b>a);
 for(const p of [{x:21,y:-5,z:3.1},{x:0,y:0,z:NaN},{x:9,y:0,z:3.1}]){
  let resets=0;const ctx={roof:{out:false},busy:false,me:{p,place(){resets++}},rig:{snap(){}},PI8:Math.PI};
  vm.runInNewContext(s.slice(a,b),ctx);assert.equal(resets,p.x===9?0:1);
 }
});

test('quest interactions precede authored Hort conversation; gardener provides a Rift action',()=>{
 const manor=src('tol-manor'),street=src('street');
 assert.match(manor,/honeyOffers\(\)\|\|foodOffers\(\)/);
 assert.match(manor,/function hortOffer\(\).*?chat\("manor hort",a\)/);
 assert.match(street,/id:"garden-observe",t:"Look at the gardener"/);
 assert.match(street,/body\.rifting #ask/);
});
test('guard warning has a reaction window, directional SFX and extended visible cone',()=>{
 const s=src('archives');
 assert.match(s,/S4\.ksee>\.12&&S4\.ksee<1\.55/);
 assert.match(s,/S4\.ksee>1\.65/);
 assert.match(s,/createStereoPanner/);
 assert.match(s,/X\.kcone\.scale\.set\(S4\.kup\?2\.65:1,1,S4\.kup\?10\.5\/6\.2:1\)/);
});
test('bedroom door stays clear of the walking aisle and map uses shrinkable columns',()=>{
 const s=src('tol-manor'),css=fs.readFileSync(path.join(root,'style.css'),'utf8');
 assert.match(s,/g\.position\.set\(-3\.93,y,-4\.67\);g\.rotation\.y=PI3/);
 assert.match(s,/this\.cameraBoxes\|\|\[\]/);
 assert.match(css,/max-width:760px.*?grid-template-columns:minmax\(0,1fr\)/);
});
