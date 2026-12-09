#include <Servo.h>
Servo s[3];
int pos[]={0,0,100}, target[]={0,0,100};
struct Step { uint32_t value; byte kind; };
Step route[50]; byte count=0, expected=0, indexStep=0; bool loading=false, running=false, entered=false, manual=false;
unsigned long since=0, heartbeat=0, lastServo=0,lastPing=0,lastReport=0,echoStart=0,echoWait=0;
byte ping=0,state=0; int direction=-1, appliedSpeed=-1, distance=-1,batteryMv=-1; bool blocked=false;
const bool BATTERY_ENABLED=false;
char buf[32]; byte n=0; bool overflow=false;
void motor(int d,int v){if(d==direction&&v==appliedSpeed)return; if(d!=direction){analogWrite(5,0);analogWrite(6,0);digitalWrite(4,LOW);shiftOut(8,2,MSBFIRST,d);digitalWrite(4,HIGH);}analogWrite(5,v);analogWrite(6,v);direction=d;appliedSpeed=v;}
void stopAll(byte reason){motor(0,0);running=false;manual=false;loading=false;entered=false;state=reason;for(byte i=0;i<3;i++)target[i]=pos[i];}
int code(int d){return d==1?163:d==2?92:d==3?172:83;}
void drive(int d,int v){if(d==1&&(blocked||(distance>0&&distance<=15))){blocked=true;stopAll(2);return;}motor(code(d),v);state=1;}
void ack(int v){Serial.print("A,");Serial.println(v);}
void command(){int a,b;unsigned long v;char extra;
 if(!strcmp(buf,"STOP")||!strcmp(buf,"DRIVE_STOP")){stopAll(0);blocked=false;return;}
 if(!strcmp(buf,"K")){heartbeat=millis();return;}
 if(sscanf(buf,"B,%d%c",&a,&extra)==1&&a>=1&&a<=50){stopAll(0);count=0;expected=a;loading=true;ack(0);return;}
 if(sscanf(buf,"P,%d,%d,%lu%c",&a,&b,&v,&extra)==3&&loading&&a==count&&count<expected&&((b>=0&&b<=4&&v>=1&&v<=120000UL)||(b>=9&&b<=11&&v<=180))){route[count++]={v,(byte)b};ack(count);return;}
 if(!strcmp(buf,"GO")&&loading&&count==expected){loading=false;running=true;entered=false;indexStep=0;heartbeat=millis();blocked=false;state=0;ack(99);return;}
 if(!strcmp(buf,"HOME")){stopAll(0);target[0]=0;target[1]=0;target[2]=100;return;}
 if(sscanf(buf,"S,%d,%d%c",&a,&b,&extra)==2&&a>=9&&a<=11&&b>=0&&b<=180){if(running||loading)stopAll(0);target[a-9]=b;return;}
 if(sscanf(buf,"D,%d,%d%c",&a,&b,&extra)==2&&a>=1&&a<=4&&b>=1&&b<=200){if(running||loading)stopAll(0);if(a!=1)blocked=false;manual=true;heartbeat=millis();drive(a,b);return;}
}
void mission(unsigned long now){if(!running)return;if(indexStep>=count){stopAll(4);return;}Step &p=route[indexStep];if(!entered){entered=true;since=now;if(p.kind>=9){motor(0,0);state=0;target[p.kind-9]=p.value;}else if(p.kind==0){motor(0,0);state=0;}else drive(p.kind,200);if(!running)return;}bool done=p.kind>=9?pos[p.kind-9]==target[p.kind-9]:now-since>=p.value;if(done){motor(0,0);state=0;indexStep++;entered=false;}}
void sonar(){unsigned long u=micros();if(ping==0&&millis()-lastPing>=80){lastPing=millis();digitalWrite(12,HIGH);echoWait=u;ping=1;}else if(ping==1&&u-echoWait>=10){digitalWrite(12,LOW);echoWait=u;ping=2;}else if(ping==2&&digitalRead(13)){echoStart=u;ping=3;}else if(ping==3&&!digitalRead(13)){distance=(u-echoStart)/58;ping=0;}else if(ping>=2&&u-echoWait>=24000){distance=-1;ping=0;}if(direction==163&&distance>0&&distance<=15){blocked=true;stopAll(2);}}
void setup(){const byte outputs[]={2,4,5,6,7,8,12};for(byte p:outputs)pinMode(p,OUTPUT);pinMode(13,INPUT);digitalWrite(7,HIGH);digitalWrite(12,LOW);motor(0,0);digitalWrite(7,LOW);for(byte i=0;i<3;i++){s[i].write(pos[i]);s[i].attach(9+i);}Serial.begin(9600);}
void loop(){sonar();while(Serial.available()){char c=Serial.read();if(c=='\n'){if(!overflow&&n){buf[n]=0;command();}n=0;overflow=false;}else if(c!='\r'){if(n<sizeof(buf)-1&&!overflow)buf[n++]=c;else overflow=true;}sonar();}unsigned long now=millis();if((manual||running)&&now-heartbeat>1200)stopAll(3);if(now-lastServo>=20){lastServo=now;for(byte i=0;i<3;i++)if(pos[i]!=target[i]){pos[i]+=target[i]>pos[i]?1:-1;s[i].write(pos[i]);}}mission(now);if(now-lastReport>=700&&Serial.availableForWrite()>=32){lastReport=now;if(BATTERY_ENABLED)batteryMv=analogRead(A0)*15000L/1023;char out[32];snprintf(out,sizeof(out),"T,%d,%d,%d,%d,%d\n",state,distance,batteryMv,running?indexStep+1:0,count);Serial.print(out);}}
