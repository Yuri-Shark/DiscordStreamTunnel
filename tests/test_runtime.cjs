const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),crypto=require('node:crypto');
const source=fs.readFileSync(path.join(__dirname,'..','source','runtime.template.js'),'utf8').replace('/*__CONFIG__*/null',JSON.stringify({relayPort:19884,nonce:'synthetic-test'}));
const calls=[],timers=[],listeners=new Set();
class WebSocket {constructor(url){this.url=url;calls.push(url);}}
const ctx=vm.createContext({WebSocket,URL,URLSearchParams,Proxy,Reflect,crypto,setTimeout:f=>timers.push(f)});ctx.window=ctx;
function socket(){return{url:'wss://test-sfu.discord.media:8443/',createWebSocket(){this.webSocket=new ctx.WebSocket(this.url+'?v=9');return this.webSocket;}};}
const voiceSocket=socket(),receiverSocket=socket(),senderSocket=socket();
const originalVoice=voiceSocket.createWebSocket;
const originalReceiver=receiverSocket.createWebSocket,originalSender=senderSocket.createWebSocket;
let reconnects=0;
const receiver={context:'stream',state:'RTC_CONNECTED',_socket:receiverSocket,isStreamSender:()=>false,reconnect(){reconnects++;receiverSocket.createWebSocket();}};
const sender={context:'stream',state:'RTC_CONNECTED',_socket:senderSocket,isStreamSender:()=>true,reconnect(){senderSocket.createWebSocket();}};
const voice={context:'default',state:'RTC_CONNECTED',_socket:voiceSocket,isStreamSender:()=>false};
const roots={receiver,sender,voice};
const store={getRTCConnections:()=>roots,addChangeListener:f=>listeners.add(f),removeChangeListener:f=>listeners.delete(f)};
ctx.Vencord={Webpack:{findStore:()=>store,Common:{FluxDispatcher:{dispatch(){}}}}};
vm.runInContext(source,ctx);
assert.equal(voiceSocket.createWebSocket,originalVoice);
receiverSocket.createWebSocket();
const first=new URL(calls.at(-1));
assert.equal(first.origin,'ws://127.0.0.1:19884');
assert.equal(first.searchParams.get('target'),'wss://test-sfu.discord.media:8443/?v=9');
receiverSocket.createWebSocket();
assert.equal(new URL(calls.at(-1)).searchParams.get('sid'),first.searchParams.get('sid'));
senderSocket.createWebSocket();
assert.equal(new URL(calls.at(-1)).origin,'ws://127.0.0.1:19884');
assert.notEqual(new URL(calls.at(-1)).searchParams.get('sid'),first.searchParams.get('sid'));
assert.equal(ctx.WebSocket,WebSocket);
voiceSocket.createWebSocket();assert.equal(calls.at(-1),'wss://test-sfu.discord.media:8443/?v=9');
receiverSocket.url='wss://untrusted.example/';receiverSocket.createWebSocket();assert.equal(calls.at(-1),'wss://untrusted.example/?v=9');
receiverSocket.url='wss://test-sfu.discord.media:8443/';
ctx.__discordProtonStreams.testarRecepcaoAtual();assert.equal(reconnects,1);
ctx.__discordProtonStreams.automatico(true);
while(timers.length)timers.shift()();
assert.equal(reconnects,1);
delete roots.sender;for(const listener of listeners)listener();assert.equal(senderSocket.createWebSocket,originalSender);
ctx.__discordProtonStreams.remover();
assert.equal(receiverSocket.createWebSocket,originalReceiver);assert.equal(listeners.size,0);assert.equal(ctx.WebSocket,WebSocket);
console.log('OK: stream-only routing, unchanged main voice, stable resume identity, receivers-only test, automatic renewal and cleanup.');
function updatedDiscordTest() {
  const created=[],changes=new Set();
  class NativeSocket {constructor(url){this.url=url;created.push(url);}}
  const compat=vm.createContext({WebSocket:NativeSocket,URL,URLSearchParams,Proxy,Reflect,crypto,setTimeout});compat.window=compat;
  let version=8;
  const control={url:'wss://test-sfu.discord.media:2053/',createWebSocket(){return new compat.WebSocket(this.url+'?v='+version);}};
  const root={context:'stream',state:'RTC_CONNECTED',_socket:control,isStreamSender:()=>false};
  const streamStore={constructor:{displayName:'StreamRTCConnectionStore'},getRTCConnections:()=>({root}),addChangeListener:f=>changes.add(f),removeChangeListener:f=>changes.delete(f)};
  const broken=new Proxy({},{get(){throw Error('UninitializedLazyExport');}});
  compat.Vencord={Webpack:{findStore(){throw TypeError('Reflect.get called on non-object');},cache:{broken:{exports:{broken}},stream:{exports:{store:streamStore}}}}};
  vm.runInContext(source,compat);
  for(version of [8,9,10]) {
    control.createWebSocket();
    assert.equal(new URL(created.at(-1)).origin,'ws://127.0.0.1:19884');
    assert.equal(new URL(new URL(created.at(-1)).searchParams.get('target')).searchParams.get('v'),String(version));
  }
  for(version of [7,11,'8&v=9','8&token=unexpected']) {
    control.createWebSocket();assert.equal(new URL(created.at(-1)).protocol,'wss:');
  }
  compat.__discordProtonStreams.remover();assert.equal(changes.size,0);
  console.log('OK: broken Vencord store lookup falls back to loaded exports; v8/9/10 allowed with query restrictions.');
}
updatedDiscordTest();
function channelScopedEndpointTest() {
  const created=[],listeners=new Set();
  class NativeSocket {constructor(url){this.url=url;created.push(url);}}
  const ctx=vm.createContext({WebSocket:NativeSocket,URL,URLSearchParams,Proxy,Reflect,crypto,setTimeout});ctx.window=ctx;
  const make=context=>({context,state:'RTC_CONNECTED',isStreamSender:()=>false,
    _socket:{url:'wss://snam.discord.media:443/1234567890123456789/',createWebSocket(){this.webSocket=new ctx.WebSocket(this.url+'?v=10');}}});
  const receiver=make('stream'),sender=make('stream'),voice=make('default');
  receiver.isStreamSender=()=>false;sender.isStreamSender=()=>true;
  const roots={receiver,sender,voice};
  ctx.Vencord={Webpack:{findStore:()=>({getRTCConnections:()=>roots,addChangeListener:f=>listeners.add(f),removeChangeListener:f=>listeners.delete(f)})}};
  vm.runInContext(source,ctx);
  for(const root of [receiver,sender]) {
    root._socket.createWebSocket();const url=new URL(created.at(-1));
    assert.equal(url.origin,'ws://127.0.0.1:19884','channel-scoped sender and receiver must use the tunnel');
    assert.equal(url.searchParams.get('target'),'wss://snam.discord.media:443/1234567890123456789/?v=10');
    const sid=url.searchParams.get('sid');root._socket.createWebSocket();
    assert.equal(new URL(created.at(-1)).searchParams.get('sid'),sid);
  }
  voice._socket.createWebSocket();assert.equal(created.at(-1),'wss://snam.discord.media:443/1234567890123456789/?v=10');
  for(const path of ['/channel/','/1234567890123456/','/123456789012345678901/',
    '/1234567890123456789','//1234567890123456789/','/1234567890123456789/extra/',
    '/%31'+'2'.repeat(18)+'/','/１２３４５６７８９０１２３４５６７８９/']) {
    receiver._socket.url='wss://snam.discord.media:443'+path;receiver._socket.createWebSocket();
    assert.equal(new URL(created.at(-1)).protocol,'wss:',`invalid path must not enter relay: ${path}`);
  }
  ctx.__discordProtonStreams.remover();assert.equal(listeners.size,0);
  console.log('OK: channel-scoped Discord media paths tunnel sender/receiver, preserve resume identity and keep voice direct.');
}
channelScopedEndpointTest();
function videoGuardRecoveryTest() {
  const changes=new Set(),delayed=[],overrides={'2026-08-video-guard':{variantId:1}},remembered=[];
  const stream={constructor:{displayName:'StreamRTCConnectionStore'},getRTCConnections:()=>({}),addChangeListener:f=>changes.add(f),removeChangeListener:f=>changes.delete(f)};
  const apex={constructor:{displayName:'ApexExperimentStore'},getState:()=>({clientOverrides:overrides}),persist(){}};
  const experiment={definition:{name:'2026-08-video-guard',defaultConfig:{videoEnabled:true}}};
  const exports={};Object.defineProperty(exports,'broken',{enumerable:true,get(){throw TypeError('Lazy export unavailable');}});exports.stream=stream;exports.experiment=experiment;
  const dispatcher={subscribe(){},dispatch(event){assert.equal(event.type,'APEX_EXPERIMENT_OVERRIDE_CREATE');overrides[event.experimentName]={variantId:event.variantId};}};
  const ctx=vm.createContext({URL,URLSearchParams,crypto,setTimeout:fn=>{delayed.push(fn);},DiscordProtonStreamsNative:{rememberVideoGuard:value=>remembered.push(value)},
    Vencord:{Webpack:{findStore(){throw TypeError('connectStores unavailable');},find(){throw TypeError('Lookup not ready');},cache:{main:{exports}}}}});ctx.window=ctx;
  vm.runInContext(source,ctx);
  assert.equal(ctx.__discordProtonStreams.status().videoGuard,'waiting','a missing Apex module must remain recoverable');
  ctx.Vencord.Webpack.cache.apex={exports:{apex,dispatcher}};
  delayed.shift()();
  assert.equal(ctx.__discordProtonStreams.status().videoGuard,'enabled');
  assert.deepEqual(remembered,[1]);assert.equal(overrides['2026-08-video-guard'].variantId,0);
  ctx.__discordProtonStreams.remover();assert.equal(changes.size,0);
  console.log('OK: video setup recovers from broken Vencord lookups, throwing exports and late Apex/dispatcher modules.');
}
videoGuardRecoveryTest();
async function lazyStartupTest(){
  let ready,starts=0,renewed=0;
  const delayed=[],created=[];
  class NativeSocket {constructor(url){this.url=url;created.push(url);}}
  const lazy=vm.createContext({WebSocket:NativeSocket,URL,URLSearchParams,Proxy,Reflect,crypto,setTimeout:f=>delayed.push(f),DiscordProtonStreamsNative:{ensureHelper(){starts++;return starts===1?new Promise(r=>{ready=r;}):Promise.resolve();}}});lazy.window=lazy;
  const control={url:'wss://test-sfu.discord.media:8443/',webSocket:{url:'wss://test-sfu.discord.media:8443/?v=9'},createWebSocket(){this.webSocket=new lazy.WebSocket(this.url+'?v=9');}};
  const root={context:'stream',state:'RTC_CONNECTED',_socket:control,isStreamSender:()=>false,reconnect(){renewed++;control.createWebSocket();}};
  const changes=new Set();
  lazy.Vencord={Webpack:{findStore:()=>({getRTCConnections:()=>({root}),addChangeListener:f=>changes.add(f),removeChangeListener:f=>changes.delete(f)})}};
  vm.runInContext(source,lazy);lazy.__discordProtonStreams.automatico(true);
  assert.equal(starts,1);assert.equal(renewed,0);assert.equal(delayed.length,0);
  ready();await new Promise(r=>setImmediate(r));
  while(delayed.length)delayed.shift()();
  await new Promise(r=>setImmediate(r));
  assert.equal(renewed,1);assert.equal(new URL(created.at(-1)).origin,'ws://127.0.0.1:19884');
  lazy.__discordProtonStreams.remover();
  console.log('OK: helper starts on demand; stream reconnect waits for readiness.');
}
lazyStartupTest().catch(error=>{console.error(error);process.exitCode=1;});
