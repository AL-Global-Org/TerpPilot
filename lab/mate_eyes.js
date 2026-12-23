'use strict'
/* What the real body sees and where it would walk, on the game's own blocks but without a game.   node lab/mate_eyes.js FOLDER/node_modules */
const path=require('path'), {createRequire}=require('module'), r=createRequire(path.resolve(process.argv[2],'x.js'))
const {Vec3}=r('vec3'), R=r('prismarine-registry')('26.1.2'), Chunk=r('prismarine-chunk')(R), World=r('prismarine-world')(R), Block=r('prismarine-block')(R), Item=r('prismarine-item')(R), EE=require('events')
const {Real}=require('../addons/mate/body/real.js')
const id=n=>R.blocksByName[n].defaultState??R.blocksByName[n].minStateId, w=new World(null).sync
for(let cx=-4;cx<4;cx++)for(let cz=-4;cz<4;cz++){const c=new Chunk({minY:-64,worldHeight:384});for(let x=0;x<16;x++)for(let z=0;z<16;z++)for(let y=30;y<=64;y++)c.setBlockStateId(new Vec3(x,y,z),id(y===64?'grass_block':y>60?'dirt':'stone'));w.setColumn(cx,cz,c)}
const put=(x,y,z,n)=>w.setBlockStateId(new Vec3(x,y,z),id(n))
for(let y=65;y<70;y++)put(8,y,3,'oak_log'); for(let a=-2;a<=2;a++)for(let b=-2;b<=2;b++)if(a||b)for(const y of[68,69])put(8+a,y,3+b,'oak_leaves')
for(let y=65;y<68;y++)put(-4,y,0,'spruce_log')                     // a post without leaves: built
put(12,55,-6,'iron_ore');put(13,55,-6,'lava');put(20,50,4,'deepslate_iron_ore');put(3,65,0,'oak_planks');put(3,66,0,'oak_planks')
const b=Object.assign(new EE(),{_client:new EE(),registry:R,world:w,entities:{},players:{},username:'T',game:{minY:-64,height:384},health:20,food:20,oxygenLevel:20,time:{timeOfDay:1000,age:1000},entity:{position:new Vec3(.5,65,.5),metadata:[0],onGround:true,isInWater:false},inventory:{items:()=>b.bag||[],emptySlotCount:()=>30},clearControlStates(){},setControlState(){},look(){},blockAt(p){const c=Block.fromStateId(w.getBlockStateId(p),0);c.position=p;return c},
 findBlocks({matching,maxDistance,count}){const o=[],m=new Set(matching),q=b.entity.position.floored();for(let x=-maxDistance;x<=maxDistance;x++)for(let z=-maxDistance;z<=maxDistance;z++)for(let y=-20;y<=20;y++){const p=q.offset(x,y,z),s=w.getBlockStateId(p);if(s&&m.has(R.blocksByStateId[s].id))o.push(p)}return o.sort((a,c)=>a.distanceTo(q)-c.distanceTo(q)).slice(0,count)}})
w.on('blockUpdate',(o,n)=>b.emit('blockUpdate',o,n))          // as the library does
const me=new Real(b,Vec3), say=(n,ok,x)=>{if(!ok)process.exitCode=1;console.log(ok?'PASS':'FAIL',n,x===undefined?'':JSON.stringify(x).slice(0,230))}
let t=Date.now(); const s=me.look(); say('stands on grass, sees the sky, by day',s.sky&&!s.night&&s.ways.length===4&&s.me.y===65,[s.me,Date.now()-t+' ms'])
say('tree yes, post no',(q=>q&&q.x===8)(me.find('log')),me.find('log'))
const iron=me.find('iron_ore'); say('iron beside lava is left alone, the other is found',iron&&iron.x===20,iron)
t=Date.now(); const way=me.route({touch:iron}); say('a way to iron 15 deep',way&&way.length>10,way&&{steps:way.length,digs:way.filter(a=>a.do==='dig').length,part:way.part,ms:Date.now()-t})
if(way){let p=me.me,bad=[];for(const a of way.filter(a=>a.do==='step')){if(Math.abs(a.to.x-p.x)+Math.abs(a.to.z-p.z)!==1||a.to.y-p.y>1||p.y-a.to.y>3)bad.push([p,a.to]);p=a.to}say('only single steps, one up, three down',!bad.length,bad);say('no planks dug',!way.some(a=>a.do==='dig'&&a.at.x===3&&a.at.z===0&&a.at.y>64));say('never straight down',!way.some(a=>a.do==='dig'&&a.at.x===0&&a.at.z===0&&a.at.y<65))}
t=Date.now(); const deep=me.route({near:{x:30,y:65,z:25},within:3}); say('a walk of 35 without digging',deep&&!deep.some(a=>a.do==='dig'),{n:deep?.length,ms:Date.now()-t})
b.bag=[Object.assign(new Item(R.itemsByName.oak_log.id,3),{slot:36}),Object.assign(new Item(R.itemsByName.birch_planks.id,3),{slot:37}),Object.assign(new Item(R.itemsByName.iron_pickaxe.id,1),{slot:38})]; me.counted=-1
say('bag in plain names, iron pickaxe counts as a stone one',me.bag.log===3&&me.bag.planks===3&&me.tool()==='stone_pickaxe',[me.bag,me.left])
const f=me.fit(b.blockAt(new Vec3(20,50,4))); say('takes the pickaxe for ore, and as long as the game does',f.item?.name==='iron_pickaxe'&&f.takes===23,[f.item?.name,f.takes]); say('refuses planks',me.begin({do:'dig',at:{x:3,y:65,z:0}}).why==='it looks built'); say('report',me.report().blocks.length>1,me.report())
put(1,65,-1,'poppy'); say('a table stands on the ground, not in the air and not in a flower',me.fits({x:1,y:65,z:0})&&!me.fits({x:0,y:70,z:0})&&!me.fits({x:1,y:65,z:-1}))
me.heading=0; const on=me.further('log'), down=me.further('iron_ore'); say('none near: it goes on over the ground for wood, and deeper for ore',on[0].x===40&&on[0].y===65&&down[0].y===45,[on[0],down[0]])
put(-6,64,0,'water'); put(-6,63,0,'iron_ore'); put(-9,64,-9,'iron_ore'); me.seen={}; b.entity.position=new Vec3(-5.5,65,-.5); me.place(); say('dry ore a little further away before ore under water',(q=>q&&q.x===-9)(me.find('iron_ore')),me.find('iron_ore'))
const flat=(x,z)=>({do:'step',to:{x,y:65,z}}); for(let x=20;x<34;x++)for(let z=20;z<30;z++){put(x,64,z,'stone');for(const y of [65,66,67])put(x,y,z,'air')}
me.seen={}; b.entity.position=new Vec3(20.5,65,20.5); me.place(); const zig=[]; for(let i=1;i<5;i++){zig.push(flat(20+i,19+i),flat(20+i,20+i))}
say('steps over open ground become one straight run',me.run(zig)===7,me.run(zig))
put(23,64,23,'air'); put(23,63,23,'air'); me.seen={}; me.place(); say('but not over a hole',me.run(zig)<=4,me.run(zig)); put(23,64,23,'stone')
put(23,64,24,'lava'); me.seen={}; me.place(); say('and not beside lava',me.run(zig)<=4,me.run(zig)); put(23,64,24,'stone'); me.seen={}; me.place()
say('and not past somebody who bites',me.run(zig,[{x:23,y:65,z:23,r:2}])<=3,me.run(zig,[{x:23,y:65,z:23,r:2}]))
const on2=(x,y)=>({do:'step',to:{x,y,z:25}}), hill=[on2(21,65),on2(22,66),on2(23,66),on2(24,65),on2(25,65)]; put(22,65,25,'stone'); put(23,65,25,'stone'); for(const x of [21,22,23]) put(x,68,25,'air')
b.entity.position=new Vec3(20.5,65,25.5); me.seen={}; me.place(); say('it runs over a small hill without stopping',me.run(hill)===4,me.run(hill))
put(21,67,25,'stone'); me.seen={}; me.place(); say('but not where it would hit its head',me.run(hill)===0,me.run(hill)); put(21,67,25,'air')
put(25,64,25,'air'); put(25,63,25,'air'); me.seen={}; me.place(); say('and it does not run off an edge',me.run(hill)<=2,me.run(hill))
for(const y of [65,66,67]) put(30,y,25,'water'); put(30,68,25,'stone'); b.entity.position=new Vec3(30.5,65,25.5); me.seen={}; me.place()
say('under water it swims up while there is room',me.ways(me.me).some(w=>w.up),0); b.entity.position=new Vec3(30.5,66,25.5); me.place(); say('and not against the rock over its head',!me.ways(me.me).some(w=>w.up),0)
put(5,60,-5,'lava'); b.entity.position=new Vec3(.5,65,.5); me.place(); for(const [k,far] of [['iron_ore',48],['log',80],['water',20],['lava',12]]){
  const q=b.entity.position.floored(), slow=[]; for(let x=-64;x<64;x++)for(let z=-64;z<64;z++)for(let y=20;y<80;y++){const d=Math.hypot(x-q.x,y-q.y,z-q.z);if(d<=far&&R.blocksByStateId[w.getBlockStateId(new Vec3(x,y,z))]&&me.ids[k].includes(R.blocksByStateId[w.getBlockStateId(new Vec3(x,y,z))].id))slow.push(x+','+y+','+z)}
  const quick=me.near(k).map(p=>me.key(p)); say('remembers every '+k+' where it is',slow.length>0&&JSON.stringify(slow.sort())===JSON.stringify(quick.sort()),[slow.length,quick.length]) }
put(5,60,5,'iron_ore'); say('and sees a new one',me.near('iron_ore').some(p=>p.x===5&&p.y===60)); put(5,60,5,'stone'); say('and one that is gone',!me.near('iron_ore').some(p=>p.x===5&&p.y===60))
me.map.clear(); t=performance.now(); me.near('log'); const once=performance.now()-t; t=performance.now(); me.near('log'); say('the first look costs, the next ones do not',performance.now()-t<5,[+once.toFixed(1),+(performance.now()-t).toFixed(1)])
for(let x=-40;x<-20;x++)for(let z=-8;z<8;z++)for(let y=65;y<69;y++)put(x,y,z,'air'); for(let x=-33;x<-29;x++)for(let z=-3;z<4;z++){for(const y of [62,63,64])put(x,y,z,'air')}
const pit=(fast)=>{b.entity.position=new Vec3(-24.5,65,.5); me.place(); const t=performance.now(), w=me.route({near:{x:-38,y:65,z:0},within:1},[],fast), at=[{x:-25,y:65,z:0},...(w||[]).filter(a=>a.do==='step').map(a=>a.to)]; return {steps:at.length-1,ups:at.filter((c,i)=>i&&c.y!==at[i-1].y).length,ms:Math.round(performance.now()-t)}}
const slow=pit(false), quick=pit(true); say('running after him it goes round a pit instead of through it',quick.steps>0&&quick.ups===0,[slow,quick])
b.entity.position=new Vec3(20.5,65,-20.5); me.place(); t=performance.now(); const far40=me.route({near:{x:-20,y:65,z:20},within:3},[],true); say('and still thinks quickly over 60 blocks',far40&&performance.now()-t<250,{steps:far40?.length,part:far40?.part,ms:Math.round(performance.now()-t)})
for(let x=-52;x<-45;x++)for(let z=-25;z<-18;z++){for(const y of [70,71])put(x,y,z,'oak_leaves')} for(let y=65;y<71;y++)put(-49,y,-22,'oak_log')
b.entity.position=new Vec3(-48.5,72,-20.5); me.seen={}; me.place(); const out=me.route({near:{x:-30,y:65,z:-10},within:2}); say('out of a treetop through its leaves',out&&!out.part&&out.some(a=>a.do==='step')&&out.filter(a=>a.do==='dig').length<=3,{part:out?.part,digs:out?.filter(a=>a.do==='dig').map(a=>me.key(a.at)),low:out?.filter(a=>a.do==='step').map(a=>a.to.y).join(' ')})
{ const m=me.me, keep=me.all; me.all=()=>[{x:m.x+1,y:m.y-15,z:m.z}]; me.is=()=>true; const deep=me.find('dirt'), ore=me.find('stone'); me.all=()=>[{x:m.x+1,y:m.y-15,z:m.z},{x:m.x+20,y:m.y-1,z:m.z}]; const far=me.find('dirt'); me.all=keep; delete me.is
say('dirt deep in the rock is not looked at, stone is',!deep&&ore&&far?.x===m.x+20,{deep,far}) }
put(-49,71,-26,'oak_leaves'); say('under its feet it digs leaves over firm ground, and nothing else',me.leafy({x:-46,y:70,z:-19})&&!me.leafy({x:-46,y:64,z:-19}),[me.leafy({x:-46,y:70,z:-19}),me.leafy({x:-46,y:64,z:-19})])
process.exit()
