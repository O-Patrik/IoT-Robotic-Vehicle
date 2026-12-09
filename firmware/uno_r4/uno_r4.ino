#include <WiFiS3.h>
#include <ArduinoBLE.h>
const char* SSID="Bitmi-Control";
const char* PASS="Bitmi2026";
const char* SERVICE="FFE0";
const char* CHARACTERISTIC="FFE1";
WiFiServer server(80);
BLEDevice robot;
BLECharacteristic uart;
int ackValue=-1, missionStep=0, missionCount=0; bool missionActive=false; String telemetry=""; int robotState=-1, robotDistance=-1, batteryMv=-1; unsigned long lastTelemetry=0;
void receiveTelemetry(BLEDevice device, BLECharacteristic characteristic){
 byte data[32]; int n=characteristic.readValue(data,sizeof(data));
 for(int i=0;i<n;i++){char ch=data[i];if(ch=='\n'){int a,b,m=-1,p=0,q=0;if(sscanf(telemetry.c_str(),"A,%d",&a)==1){ackValue=a;}else if(sscanf(telemetry.c_str(),"T,%d,%d,%d,%d,%d",&a,&b,&m,&p,&q)==5 && a>=0 && a<=4){robotState=a;missionStep=p;missionCount=q;robotDistance=b;batteryMv=m;lastTelemetry=millis();}telemetry="";}else if(ch!='\r'){if(telemetry.length()<30)telemetry+=ch;else telemetry="";}}
}

const char PAGE[]=R"HTML(<!doctype html><html lang="ro"><meta name="viewport" content="width=device-width,initial-scale=1"><meta charset="utf-8"><title>Bitmi Studio</title><style>
*{box-sizing:border-box}body{background:#0b1220;color:#e5edf9;font:16px system-ui;max-width:760px;margin:auto;padding:20px}h1{font-size:30px;margin-bottom:4px}small{color:#9aaec8}section{background:#152238;border:1px solid #293b54;padding:20px;border-radius:20px;margin:16px 0}h2{margin-top:0;font-size:19px}button,select,input[type=number]{font:inherit;border:1px solid #39536e;border-radius:12px;padding:12px;background:#223852;color:white}button{cursor:pointer;transition:transform .12s,background .12s;touch-action:none}button:active,button.pressed{transform:scale(.94);background:#0d9488;box-shadow:0 0 18px #2dd4bf66}button:disabled{opacity:.4}#stop{background:#a8273c;width:100%;margin-top:14px}#run{background:#087e72}input[type=range]{width:100%;accent-color:#2dd4bf;height:28px;cursor:pointer}label{display:block;margin-top:16px}output{float:right;color:#5eead4;font-weight:bold}.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}.metric{background:#0b1728;padding:14px;border-radius:12px}.metric strong{display:block;font-size:20px;margin-top:5px}.tools{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}li{padding:10px;border-bottom:1px solid #30435a}li button{float:right;padding:3px 10px}#notice{color:#fbbf24}select,input[type=number]{max-width:100%} input[type=text]{font:inherit;border:1px solid #39536e;border-radius:12px;padding:12px;background:#223852;color:white;width:100%}.preset{background:#0b1728;border:1px solid #30435a;border-radius:12px;padding:12px;margin-top:10px}.preset small{display:block;margin-top:5px}.preset button{padding:8px 12px}.preset strong{overflow-wrap:anywhere}#presetName{margin-top:12px}</style><h1>BITMI / STUDIO</h1><small>Robot control • Manual & Mission</small><section><h2>Telemetrie live</h2><div class="grid"><div class="metric">Bluetooth<strong id="ble">...</strong></div><div class="metric">Distanta<strong id="dist">...</strong></div><div class="metric">Stare robot<strong id="state">...</strong></div><div class="metric">Acumulatori<strong id="battery">—</strong></div><div class="metric">Misiune<strong id="mission">Inactiva</strong></div></div><p id="notice"></p><button id="stop">STOP GENERAL</button></section><section id="manual"><h2>Control manual</h2><div class="grid"><button id="f">↑ Inainte</button><button id="b">↓ Inapoi</button></div><label>Rotatie <output id="rval">0</output></label><input id="r" type="range" min="-100" max="100" value="0"><h2>Brat robotic</h2><div id="servos"></div><button id="home">HOME · 0 / 0 / 100</button></section><section><h2>Editor traseu</h2><small>Distante si unghiuri estimate prin calibrare. <label>Secunde / metru <input id="linearCal" type="number" min="0.1" max="30" step="0.1" value="7.5"></label><label>Secunde / 90° <input id="turnCal" type="number" min="0.1" max="30" step="0.1" value="1.0"></label></small><div class="tools"><select id="kind"><option value="1">Inainte</option><option value="2">Inapoi</option><option value="3">Rotire stanga</option><option value="4">Rotire dreapta</option><option value="5">Inainte (secunde)</option><option value="6">Inapoi (secunde)</option><option value="9">Gheara D9</option><option value="10">Inaltime D10</option><option value="11">Directie D11</option><option value="0">Pauza</option></select><input id="amount" type="number" min="0" max="400" value="100"><span id="unit">cm</span><button id="add">+ Adauga</button></div><ol id="steps"></ol><div class="tools"><button id="save">Salveaza</button><button id="load">Incarca</button><button id="clear">Sterge</button><button id="run">▶ Executa</button></div></section><section id="library"><h2>Biblioteca de misiuni · Industrial Transport</h2><small>Salveaza traseul din editor sub un nume propriu, inclusiv calibrarea. Incarcarea nu porneste robotul.</small><input id="presetName" type="text" maxlength="60" placeholder="Ex: Depozit A - Statie B"><div class="tools"><button id="presetSave">+ Salveaza misiune</button></div><div id="presets"></div><p id="presetNotice" role="status"></p></section><script>
const $=id=>document.getElementById(id);let chain=Promise.resolve(),active=0,speed=200,timer=null,runId=0,running=false,steps=[],tele={state:-1,connected:false},polling=false,driving=false;
function request(path){let job=chain.then(async()=>{let ac=new AbortController(),t=setTimeout(()=>ac.abort(),1800);try{let r=await fetch(path,{cache:'no-store',signal:ac.signal});if(!r.ok)throw Error(await r.text());return await r.text()}finally{clearTimeout(t)}});chain=job.catch(()=>{});return job;}
function send(c){return request('/cmd?c='+encodeURIComponent(c));}function warn(e){$('notice').textContent=String(e)}
async function poll(){if(polling||driving)return;polling=true;try{tele=JSON.parse(await request('/status'));$('ble').textContent=tele.connected?'Conectat':'Offline';$('battery').textContent=tele.battery>0?(tele.battery/1000).toFixed(2)+' V':'Nemontat / indisponibil';$('dist').textContent=tele.distance>0?tele.distance+' cm':'—';$('state').textContent=({'0':'Oprit','1':'Deplasare comandata','2':'Obstacol','3':'Timeout','4':'Finalizat','-1':'Necunoscut'})[tele.state];if(running&&$('mission').textContent!=='Incarcare'&&tele.state===4){lock(false);$('mission').textContent='Finalizat'}else if(running&&tele.step>0){$('mission').textContent=tele.step+' / '+tele.count}if(running&&$('mission').textContent!=='Incarcare'&&(!tele.connected||tele.state<0||tele.state===2||tele.state===3))abortMission('Oprit: telemetrie / obstacol');}catch(e){tele={state:-1,connected:false};$('state').textContent='Offline';if(running)abortMission('Conexiune pierduta');}finally{polling=false;}}setInterval(poll,1000);poll();
async function tick(){if(!active||driving)return;driving=true;try{await send('D,'+active+','+speed)}catch(e){warn(e);halt()}finally{driving=false;}}
function halt(){active=0;clearInterval(timer);timer=null;$('r').value=0;$('rval').value=0;document.querySelectorAll('.pressed').forEach(x=>x.classList.remove('pressed'));send('DRIVE_STOP').catch(warn)}function start(d,v){if(running){runId++;lock(false);$('mission').textContent='Manual';}active=d;speed=v;if(!timer)timer=setInterval(tick,250);tick()}
for(let [id,d] of [['f',1],['b',2]]){let b=$(id);b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);b.classList.add('pressed');start(d,200)};b.onpointerup=b.onpointercancel=b.onlostpointercapture=()=>{if(active)halt()}}
$('r').oninput=()=>{let v=+$('r').value;$('rval').value=v;if(Math.abs(v)<10){if(active)halt()}else start(v<0?3:4,Math.round(150+Math.abs(v)/2))};$('r').onpointerup=$('r').onpointercancel=()=>{if(active)halt()};
for(let [p,name,v] of [[9,'Gheara',0],[10,'Inaltime',0],[11,'Directie',100]]){$('servos').insertAdjacentHTML('beforeend',`<label>${name} D${p}<output id="v${p}">${v}°</output></label><input id="s${p}" type="range" min="0" max="180" value="${v}">`);$('s'+p).oninput=()=>$('v'+p).value=$('s'+p).value+'°';$('s'+p).onchange=()=>{if(running){runId++;lock(false)}if(active)halt();send('S,'+p+','+$('s'+p).value).catch(warn)}}
function lock(v){running=v;document.querySelectorAll('#add,#save,#load,#clear,#run,#steps button,#presetSave,#presets button,#presetName').forEach(e=>e.disabled=v)}function abortMission(msg){runId++;lock(false);active=0;clearInterval(timer);timer=null;$('mission').textContent=msg;send('STOP').catch(warn)}$('stop').onclick=()=>{abortMission('Oprita');$('r').value=0;$('rval').value=0;document.querySelectorAll('.pressed').forEach(x=>x.classList.remove('pressed'))};$('home').onclick=()=>{if(running){runId++;lock(false)}halt();send('HOME').catch(warn);for(let [p,v] of [[9,0],[10,0],[11,100]]){$('s'+p).value=v;$('v'+p).value=v+'°'}};window.onblur=()=>{if(running)abortMission('Oprita');else if(active)halt()};document.addEventListener('visibilitychange',()=>{if(document.hidden){if(running)abortMission('Oprita');else if(active)halt()}});
function unit(k){return k===1||k===2?'cm':k===3||k===4||k>=9?'°':'s'}function limit(k){return k===1||k===2?400:k===3||k===4?360:k>=9?180:30} $('kind').onchange=()=>{let k=+$('kind').value;$('unit').textContent=unit(k);$('amount').max=limit(k);$('amount').min=k>=9?0:0.1;$('amount').step=k>=9||k<=4&&k>0?1:0.1;$('amount').value=k<=2&&k>0?100:k===3||k===4||k>=9?90:2};$('kind').onchange();function draw(){$('steps').replaceChildren();steps.forEach(([k,v],i)=>{let li=document.createElement('li');li.textContent=$('kind').querySelector('option[value="'+k+'"]').textContent+' · '+v+(' '+unit(k));let b=document.createElement('button');b.textContent='×';b.onclick=()=>{steps.splice(i,1);draw()};li.append(b);$('steps').append(li)})}function validStep(k,v){return [0,1,2,3,4,5,6,9,10,11].includes(k)&&Number.isFinite(v)&&v>=(k>=9?0:0.1)&&v<=limit(k)&&(k>=9?Number.isInteger(v):true)}$('add').onclick=()=>{let k=+$('kind').value,v=+$('amount').value;if(validStep(k,v)&&steps.length<50){steps.push([k,v]);draw()}else warn('Valoare invalida sau limita 50 pasi')};$('save').onclick=()=>{try{localStorage.setItem('bitmi-route-v4',JSON.stringify(steps));$('notice').textContent='Traseu salvat'}catch(e){warn(e)}};$('load').onclick=()=>{try{let a=JSON.parse(localStorage.getItem('bitmi-route-v4')||'[]');if(!Array.isArray(a)||a.length>50||!a.every(x=>Array.isArray(x)&&validStep(...x)))throw Error('Traseu invalid');steps=a;draw()}catch(e){warn(e)}};$('clear').onclick=()=>{steps=[];draw()};const sleep=ms=>new Promise(r=>setTimeout(r,ms));
$('run').onclick=async()=>{if(running||!steps.length||!tele.connected){warn('Conecteaza robotul si adauga pasi');return}halt();let id=++runId;lock(true);$('mission').textContent='Incarcare';try{let lc=+$('linearCal').value,tc=+$('turnCal').value;if(!(lc>=.1&&lc<=30&&tc>=.1&&tc<=30))throw Error('Calibrare invalida');await send('B,'+steps.length);for(let i=0;i<steps.length;i++){if(id!==runId)return;let [k,v]=steps[i],d=k===5||k===6?k-4:k;let t=k>=9?v:Math.round(1000*(k===1||k===2?v/100*lc:k===3||k===4?v/90*tc:v));await send('P,'+i+','+d+','+t)}if(id!==runId)return;await send('GO');$('mission').textContent='Pornita';tele.state=0}catch(e){if(id===runId)abortMission('Eroare: '+e.message)}};
let keeping=false;setInterval(async()=>{if(!running||keeping||$('mission').textContent==='Incarcare')return;keeping=true;try{await send('K')}catch(e){if(running)abortMission('Conexiune pierduta')}finally{keeping=false}},300);

const presetKey='bitmi-industrial-missions-v7';
function presetNotice(t){$('presetNotice').textContent=t}
function validPreset(p){return p&&typeof p.name==='string'&&p.name.trim().length>0&&p.name.length<=60&&Array.isArray(p.steps)&&p.steps.length>0&&p.steps.length<=50&&p.steps.every(x=>Array.isArray(x)&&x.length===2&&validStep(...x))&&Number.isFinite(p.lc)&&p.lc>=.1&&p.lc<=30&&Number.isFinite(p.tc)&&p.tc>=.1&&p.tc<=30}
function readPresets(){let a=JSON.parse(localStorage.getItem(presetKey)||'[]');if(!Array.isArray(a)||a.length>50||!a.every(validPreset))throw Error('Biblioteca invalida');return a}
function storePresets(a){localStorage.setItem(presetKey,JSON.stringify(a));drawPresets()}
function drawPresets(){let host=$('presets');host.replaceChildren();try{let a=readPresets();if(!a.length){host.textContent='Nicio misiune salvata.';return}a.forEach((p,i)=>{let card=document.createElement('div');card.className='preset';let title=document.createElement('strong');title.textContent=p.name;let info=document.createElement('small');info.textContent=p.steps.length+' pasi · '+p.lc+' s/m · '+p.tc+' s/90°';let tools=document.createElement('div');tools.className='tools';let load=document.createElement('button');load.textContent='Incarca in editor';load.disabled=running;load.onclick=()=>{if(running)return;steps=p.steps.map(x=>x.slice());$('linearCal').value=p.lc;$('turnCal').value=p.tc;$('presetName').value=p.name;draw();presetNotice('Misiune incarcata. Apasa Executa in editor pentru pornire.')};let del=document.createElement('button');del.textContent='Sterge';del.disabled=running;del.onclick=()=>{if(running)return;if(!confirm('Stergi misiunea '+p.name+'?'))return;try{let current=readPresets();let j=current.findIndex(x=>x.name===p.name);if(j>=0){current.splice(j,1);storePresets(current);presetNotice('Misiune stearsa')}}catch(e){presetNotice(e.message)}};tools.append(load,del);card.append(title,info,tools);host.append(card)})}catch(e){presetNotice(e.message)}}
$('presetSave').onclick=()=>{if(running)return;try{let p={name:$('presetName').value.trim(),steps:steps.map(x=>x.slice()),lc:+$('linearCal').value,tc:+$('turnCal').value};if(!validPreset(p))throw Error('Introdu un nume, pasi valizi si calibrare valida');let a=readPresets(),i=a.findIndex(x=>x.name.toLowerCase()===p.name.toLowerCase());if(i>=0){if(!confirm('Inlocuiesti misiunea '+a[i].name+'?'))return;a[i]=p}else{if(a.length>=50)throw Error('Limita de 50 misiuni');a.push(p)}storePresets(a);presetNotice('Misiune salvata: '+p.name)}catch(e){presetNotice(e.message)}};
drawPresets();
</script></html>)HTML";

const char* ADDRESS="20:91:48:b2:b1:c6";
bool bleStarted=false, scanning=false;
unsigned long lastRetry=0;
String driveCommand="";
unsigned long driveLease=0,lastDriveTx=0;
bool writeCommand(const String &cmd){
 if(!bleStarted || !robot || !robot.connected() || !uart)return false;
 String payload=cmd+'\n';
 return uart.writeValue((const uint8_t*)payload.c_str(),payload.length(),(uart.properties() & BLEWrite)!=0);
}
void serviceDrive(){
 if(!driveCommand.length())return;
 if(!robot || !robot.connected()){driveCommand="";return;}
 unsigned long now=millis();
 if(now-driveLease>=1000){driveCommand="";writeCommand("DRIVE_STOP");return;}
 if(now-lastDriveTx>=150){lastDriveTx=now;if(!writeCommand("K")){driveCommand="";writeCommand("DRIVE_STOP");}}
}

void reply(WiFiClient &c,int status,const char* type,const char* body){
 c.print("HTTP/1.1 ");c.print(status);c.println(status==200?" OK":" Error");
 c.print("Content-Type: ");c.println(type);c.print("Content-Length: ");c.println(strlen(body));
 c.println("Cache-Control: no-store\r\nConnection: close\r\n");c.print(body);
}
bool valid(String cmd){
 if(cmd=="STOP" || cmd=="DRIVE_STOP" || cmd=="HOME" || cmd=="K" || cmd=="GO")return true;
 int i,k; unsigned long v; char tail;
 if(sscanf(cmd.c_str(),"B,%d%c",&i,&tail)==1)return i>=1&&i<=50;
 if(sscanf(cmd.c_str(),"P,%d,%d,%lu%c",&i,&k,&v,&tail)==3)return i>=0&&i<50&&((k>=0&&k<=4&&v>=1&&v<=120000)||(k>=9&&k<=11&&v<=180));
 int a,b;char extra;
 if(sscanf(cmd.c_str(),"S,%d,%d%c",&a,&b,&extra)==2){
  if(a==9)return b>=0&&b<=180;
  if(a==10)return b>=0&&b<=180;
  if(a==11)return b>=0&&b<=180;
 }
 if(sscanf(cmd.c_str(),"D,%d,%d%c",&a,&b,&extra)==2)return a>=1&&a<=4&&b>=0&&b<=200;
 return false;
}
void setup(){
 Serial.begin(115200);
 if(WiFi.beginAP(SSID,PASS)!=WL_AP_LISTENING){Serial.println("AP error");while(true)delay(1000);}
 server.begin();Serial.println(WiFi.localIP());
 bleStarted=BLE.begin();lastRetry=millis();
 if(!bleStarted)Serial.println("BLE error - retry");
}
void serviceBLE(){
 if(!bleStarted){if(millis()-lastRetry>=3000){lastRetry=millis();bleStarted=BLE.begin();Serial.println(bleStarted?"BLE initialized":"BLE error - retry");}return;}
 BLE.poll();
 if(robot && robot.connected())return;
 if(!scanning){BLE.scanForAddress(ADDRESS);scanning=true;}
 BLEDevice found=BLE.available();if(!found)return;
 BLE.stopScan();scanning=false;robot=found;
 if(robot.connect() && robot.discoverAttributes()){
  uart=robot.characteristic(CHARACTERISTIC);
  if(uart && uart.canWrite()){if(uart.canSubscribe()){uart.setEventHandler(BLEUpdated,receiveTelemetry);uart.subscribe();}lastTelemetry=0;Serial.println("BLE ready");return;}
 }
 robot.disconnect();Serial.println("BLE connect failed");
}
void loop(){
 serviceBLE();
 serviceDrive();
 WiFiClient c=server.available();if(!c)return;
 String line;line.reserve(180);bool complete=false,overflow=false;
 unsigned long start=millis();
 while(millis()-start<350){
  if(bleStarted)BLE.poll();
  serviceDrive();
  if(c.available()){char ch=c.read();if(ch=='\n'){complete=true;break;}if(ch!='\r'){if(line.length()<180)line+=ch;else overflow=true;}}
  else if(!c.connected())break;else delay(1);
 }
 if(!complete || overflow || !(line.endsWith(" HTTP/1.1") || line.endsWith(" HTTP/1.0"))){Serial.println("HTTP incomplete - rejected");reply(c,400,"text/plain","Cerere incompleta");}
 else if(line.startsWith("GET /cmd?c=")){
  int end=line.indexOf(' ',11);String cmd=line.substring(11,end);cmd.replace("%2C",",");cmd.replace("%2c",",");
  if(!valid(cmd)){Serial.print("Rejected: ");Serial.println(cmd);reply(c,400,"text/plain","Comanda invalida");}
  else if(!bleStarted || !robot || !robot.connected() || !uart){reply(c,503,"text/plain","BLE indisponibil");}
  else{bool ok=true;
    if(cmd.startsWith("D,")){
      driveLease=millis();
      if(cmd!=driveCommand){driveCommand=cmd;lastDriveTx=millis();ok=writeCommand(cmd);if(!ok)driveCommand="";}
    }else{
      if(cmd!="K")driveCommand="";
      int wanted=-1;if(cmd.startsWith("B,"))wanted=0;else if(cmd.startsWith("P,"))wanted=cmd.substring(2).toInt()+1;else if(cmd=="GO")wanted=99;
      ackValue=-1;ok=writeCommand(cmd);
      if(ok&&wanted>=0){unsigned long t=millis();while(ackValue!=wanted&&millis()-t<650){BLE.poll();delay(1);}ok=ackValue==wanted;}

    }if(!ok || !cmd.startsWith("D,")){Serial.print(ok?"TX OK: ":"TX FAIL: ");Serial.println(cmd);}reply(c,ok?200:503,"text/plain",ok?"OK":"Eroare BLE");}
 }else if(line.startsWith("GET /status ")){char out[180];bool connected=bleStarted && robot && robot.connected();bool fresh=connected && lastTelemetry && millis()-lastTelemetry<3000;snprintf(out,sizeof(out),"{\"connected\":%s,\"state\":%d,\"distance\":%d,\"battery\":%d,\"step\":%d,\"count\":%d}",connected?"true":"false",fresh?robotState:-1,fresh?robotDistance:-1,fresh?batteryMv:-1,fresh?missionStep:0,fresh?missionCount:0);reply(c,200,"application/json",out);
 }else if(line.startsWith("GET / "))reply(c,200,"text/html; charset=utf-8",PAGE);
 else reply(c,404,"text/plain","Not found");
 c.stop();
}
