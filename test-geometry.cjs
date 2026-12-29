const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),crypto=require('node:crypto');
const html=fs.readFileSync('everest.html','utf8'),data=html.match(/<script id="terrain-data" type="application\/json">([\s\S]*?)<\/script>/)[1],d=JSON.parse(data);
let bytes=Buffer.from(d.heights_b64,'base64');assert.equal(bytes.length,2*d.width*d.height);assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),d.sha256);
assert.deepEqual(d.extent_m,[d.step_m*(d.width-1),d.step_m*(d.height-1)]);
let lo=Infinity,hi=-Infinity;for(let i=0;i<bytes.length;i+=2){let z=bytes.readInt16LE(i);lo=Math.min(lo,z);hi=Math.max(hi,z)}assert.deepEqual([lo,hi],d.mesh_elevation_m);
// Execute the portable script with an intentionally mocked rendering API;
// this verifies geometry/control behavior, not browser/WebGL integration.
// The separate EGL test compiles and renders exact GLSL.
let drawCount=0,uploads=[],calls={},globalEvents={},raf;
const G=new Proxy({}, {get:(o,k)=>k==='getShaderParameter'||k==='getProgramParameter'?()=>true:k==='getError'?()=>0:k==='drawElements'?(_,count)=>{drawCount++;calls.count=count}:k==='bufferData'?(_,a)=>uploads.push(a.length):k==='getUniformLocation'?(_,a)=>a:k==='createShader'||k==='createProgram'||k==='createBuffer'||k==='createVertexArray'?()=>({}):k===k.toUpperCase()?1:()=>{}});
function el(){return{style:{},hidden:false,textContent:'',events:{},addEventListener(k,f){this.events[k]=f},setPointerCapture(){}}}
const canvas=Object.assign(el(),{clientWidth:800,clientHeight:450,width:800,height:450,getContext:()=>G});
const nodes={view:canvas,'terrain-data':Object.assign(el(),{textContent:data}),error:el(),hint:el(),subtitle:el()},buttons=[0,1,2].map(i=>Object.assign(el(),{dataset:{v:String(i)}}));
let context={document:{getElementById:id=>nodes[id],querySelectorAll:()=>buttons},window:{},atob:s=>Buffer.from(s,'base64').toString('latin1'),devicePixelRatio:1,performance:{now:()=>0},addEventListener:(name,fn)=>{globalEvents[name]=fn},setTimeout:()=>{},requestAnimationFrame:f=>{raf=f},console};
vm.createContext(context);vm.runInContext(html.match(/<script>\n([\s\S]*?)<\/script>/)[1],context);
const qa=context.window.everestQA;assert.ok(qa,'entry script completed with mocked GL');
const get=()=>JSON.parse(JSON.stringify(qa.state()));let state=get();assert.equal(state.vertices,65536);assert.equal(state.triangles,130050);assert.equal(calls.count,130050*3);assert.deepEqual(uploads,[65536*7,130050*3]);assert.equal(drawCount,1);
const events={preventDefault(){}};let views=[];
for(let i=1;i<=3;i++){globalEvents.keydown({...events,key:String(i)});state=get();assert.equal(state.viewIndex,i-1);assert.ok(Math.abs(state.cameraHeight_m-1.65)<1e-8);views.push({view:i,eyeHeight_m:state.cameraHeight_m})}
globalEvents.keydown({...events,key:'1'});let before=get();
globalEvents.keydown({...events,key:'w'});for(let i=1;i<20;i++)raf(i*50);globalEvents.keyup({...events,key:'w'});
let after=get();let travel=Math.hypot(after.position[0]-before.position[0],after.position[1]-before.position[1]);assert.ok(travel>0&&travel<2);
canvas.events.pointerdown({clientX:200,clientY:150,pointerId:1});canvas.events.pointermove({clientX:240,clientY:125});canvas.events.pointerup({});let dragged=get();assert.ok(Math.abs(dragged.yaw-after.yaw)>.1);assert.ok(Math.abs(dragged.cameraHeight_m-1.65)<1e-8);
let report={status:'passed',sourceHash:d.sha256,vertices:state.vertices,triangles:state.triangles,range_m:d.mesh_elevation_m,views,simulatedKeyboardTravel_m:travel,simulatedDragYawDelta:dragged.yaw-after.yaw,scope:'Actual JavaScript entry and input handlers executed in Node with mock DOM/GL; not a browser rendering test. Separate EGL renders use the exact browser GLSL.'};
fs.writeFileSync('geometry-test-report.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));
