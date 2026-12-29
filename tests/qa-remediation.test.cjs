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
