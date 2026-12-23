#include <cmath>
#include <cstdio>
#include <algorithm>
#include <vector>
#include <random>
#include <cstdint>
#include <omp.h>
using namespace std;
using u8=unsigned char;
using u32=uint32_t;
struct RGB{
 float r,g,b;
 RGB operator+(RGB a) const{return {r+a.r,g+a.g,b+a.b};}
 RGB operator-(RGB a) const{return {r-a.r,g-a.g,b-a.b};}
 RGB operator*(float a) const{return {r*a,g*a,b*a};}
};
float sat(float x){return min(1.f,max(0.f,x));}
float sq(float x){return x*x;}
float ease(float x){return x*x*(3-2*x);}
float S(float a,float b,float x){return ease(sat((x-a)/(b-a)));}
template<class T> T mix(T a,T b,float x){return a+(b-a)*x;}
const int N=1024;
float field[N][N];
u32 hash32(u32 x){x=x^(x>>16);x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;return x^(x>>16);}
float rand1(u32 i){return (float)hash32(i)*2.328306437e-10f;}
float noise(float x,float y){
 int i=floorf(x),j=floorf(y);
 float u=ease(x-i),v=ease(y-j);int h=(j+1)&1023,k=(i+1)&1023;
 j&=1023;i&=1023;
 return mix(mix(field[j][i],field[j][k],u),mix(field[h][i],field[h][k],u),v);
}
float fb(float x,float y,int n=5,float fall=.5){
 float f=0,w=.54;for(int i=0;i<n;i++){f+=w*noise(x,y);float X=1.67f*x+1.19f*y+47;y=-1.19f*x+1.67f*y+42;x=X;w*=fall;}return f;
}
int W,H,mode,num; float s,t;
vector<RGB> p;
vector<u8> pixels;
inline void put(int x,int y,RGB c,float a){if(x<0||y<0||x>=W||y>=H)return;RGB &v=p[y*W+x];v=mix(v,c,sat(a));}
void ellipse(float X,float Y,float rx,float ry,RGB c,float opacity,float edge,bool add=false){
 X*=W;Y*=H;rx*=W;ry*=W;
 for(int j=max(0,(int)(Y-ry));j<=min(H-1,(int)(Y+ry+1));j++)
 for(int i=max(0,(int)(X-rx));i<=min(W-1,(int)(X+rx+1));i++){
 float d=sq((i-X)/rx)+sq((j-Y)/ry); if(d>1) continue;
 float a=S(1,edge,d)*opacity;
 if(add)p[j*W+i]=p[j*W+i]+c*a;else put(i,j,c,a);}
}
void birds(bool sea){
 for(int i=0;i<10;i++){
  float z=rand1(i+789),r=.008+.02*z, u=rand1(i+645),x=-.17+.78*u+(.041+.027*z)*t,y=(sea?.18:.266)-.076*u+.056*rand1(i+925)+.01*sinf(.7*t+2*i);
  float a=.24+.44*sinf(t*(4.7+1.1*z)+i*4.93)*S(-.8,.2,sinf(t*1.25+i)),bank=.28*sinf(.88*t+11*i);
  for(int n=-1;n<=1;n+=2)for(float d=0;d<=1;d+=.35/(r*W)){
    float R=(.025+.044*sinf(d*3.14))*r+.32/W;
    ellipse(x+n*r*d,y+r*.5625f*(d*bank*n-.16f*sinf(d*4)-d*d*a),R,R,RGB{18,32,41},.42+.46*z,.24);
  }
 }
}
float heights[10][2300];
void landscape(bool sea){
 float sy=(sea?.206:.322)-.004*t,sx=(sea?.665:.635)+.006*t,hz=sea?.298f:.41f;
 float sr=sea?.038f:.060f;
 for(int k=0;k<10;k++)for(int i=0;i<W;i++){
  float xx=(float)i/W + (.004+.00018*k*k)*(t-3);
  float n=fb(2.3*xx+14.2*k,8.1*k+3,9,.556);
  float slope=.10f*cosf(4.16f*k+.82f)+.027;
  float base=.365f+.063*k+.06*sinf(2.1*k);
  float h=base+slope*(xx-.47f)-(.048+.013*k)*n+.016*sinf(xx*9+k*4);
  if(sea)h=hz+.024f-.016f*n-.118f*powf(sat((k%2==0?xx:(1-xx))-.35f),2.1f)+k*.012f;
  heights[k][i]=h;
 }
 #pragma omp parallel for schedule(dynamic,5)
 for(int j=0;j<H;j++){
  float y=(float)j/H;
  for(int i=0;i<W;i++){
   float x=(float)i/W,dx=x-sx,dy=(y-sy)*1.77778f,dist=sqrtf(dx*dx+dy*dy);
   float gr=rand1(j*W+i+15)-.5;
   RGB c;
   if(y<hz||!sea){
    float sky=sat(y/hz);
    float f=fb(4*x+.037*t+131,12*y+.01*t,6),q=fb(x*4+.064*t+36,56*y+1.6*f,5);
    c=mix(RGB{44,82,115},RGB{240,211,177},S(-.08,1,sky));
    c=mix(c,RGB{255,176,128},.53*S(.2,.95,sky));
    c=mix(c,RGB{244,206,181},.28*S(.04,.55,f));
    c=mix(c,RGB{109,116,134},.54*S(-.07,.35,q*.48+f-.11)*S(1,.65,sky));
    c=c+RGB{18,13,9}*(q+.75*f);
    c=c+RGB{48,40,19}*expf(-dist*3.7f)+RGB{33,51,45}*expf(-dist*10.f);
    c=mix(c,RGB{255,253,226},S(sr+.001,sr-.001,dist));
    if(y>hz-.13){
     int k=sea?3:9;
     while(k>=0&&y<heights[k][i])k--;
     if(k>=0){
      float a=(k+.55)/9.55,b=y-heights[k][i];
      float lit=expf(-1.9f*sqrtf(dx*dx+sq(dy*.93)))*expf(-a*3);
      float rock=fb((x+y*.45+.0033*t*k)*33,10*y+7*k,4);
      float haze=S(.00,.12,b)*(.70f-.045*k);
      float sm=fb(4.8*x+.023*t+42,32*y+.07*t,6);
      float mist=S(.008,.085,b+.046*sm)*S(.25,.04,b)*(.71f-.052*k);
      RGB rd=mix(RGB{156,147,153},RGB{4,19,33},sqrtf(a));
      rd=rd+RGB{1,.95,.79}*(7*rock+5*sm);
      rd=rd+RGB{149,66,23}*lit;
      rd=mix(rd,mix(RGB{230,190,171},RGB{16,51,70},a),haze*.5+mist*.7);
      if(!sea){
       rd=rd+RGB{25,19,13}*(S(0,.05,b)*S(.1,.036,b)*(.6+.16*rock)*S(.95,.35,y));
       rd=mix(rd,RGB{173,202,210},.26*S(.13,.0,b+.018*sm)*S(.0,.1,b+.016*sm)*(.5+.5*sm));
      }else rd=mix(rd,RGB{236,176,135},.55*S(.02,0,hz-y));
      c=rd;
     }
    }
   }else{
    float v=(y-hz)/(1-hz);
    float q=1.f/(.082+v);
    float xx=(x-.5)*q,yy=-q;
    float da=t*.8;
    float rip=noise(xx*1.8-1.33*da,yy*4.9+.23*da);
    float f=noise(xx*3.7+da,yy*9.1+da+.80*rip);
    float g=noise(xx*8+da*.5+f*.23,yy*23+da*1.17+rip*.71+.84*f);
    float h=noise(xx*16-da*.77+.2*rip,yy*42+1.8*da+g+.8*f);
    float l=noise(xx*33+da*.9,yy*84+1.2*da+h*.9+.9*g);
    float m=noise(xx*84-.71*da,yy*214+da*2+.9*h+.5*g);
    float bb=noise(xx*147,yy*470+t*2+h);
    float swell=.62*rip+.62*f+.56*g+.4*h+.25*l+.19*m+.14*bb;
    float qx=xx+da*.32;
    float qy=yy*3.7+da+1.05*rip+.66*f+.46*g;
    float w=noise(qx*3.1,qy*2.1)+.45*noise(xx*9,qy*4)+.29*noise(xx*26-da,qy*8)+.19*noise(xx*60,qy*18)+.15*noise(xx*135,qy*41);
    float path=expf(-sq(dx/(.055+.29*v)));
    float haze=S(.27,0,v),a=S(.03,.79,v);
    RGB trough=mix(RGB{43,81,103},RGB{3,31,48},sqrtf(v));
    RGB refl=mix(RGB{233,190,167},RGB{65,145,157},S(.12,.86,v));
    float norm=(.51*swell+.57*w+.075*g);
    float refl_amt=.15+.54*S(-.58,.65,norm)+.26*S(-.16,.17,norm-.26);
    c=mix(trough,refl,refl_amt*(.87-.48*v));
    c=mix(c,RGB{255,161,107},(.28+.66*S(-.45,1,norm))*path*(1-.75*v));
    c=c+RGB{97,55,21}*(.66f*expf(-sq(dx/(.30f+.14f*v)))*expf(-v*4.4f));
    c=mix(c,RGB{245,186,148},.68*haze*expf(-v*12));
    float spec=.76*w+.54*swell+.1*l+.15*m-.55*sq(dx/(.096+.31*v))-.36*v;
    float glow=expf(min(0.f,(spec-.71f)*4.5f));
    c=c+RGB{189,149,103}*glow + RGB{139,131,96}*S(.59,.94,spec)+RGB{58,47,34}*expf(-sq(dx/.04)-v*6);
   }
   float vig=1-.19*sq(x-.50)*3-.22*S(.63,1,y);
   c=c*vig+RGB{1,1,1}*(gr*4);
   p[j*W+i]=c;
  }
 }
 if(!sea) birds(false);
}
void dive();
int main(int ac,char** av){
 if(ac<5)return 1;
 mode=atoi(av[1]); W=atoi(av[2]); H=W*16/9;float start=atof(av[3]);int n=atoi(av[4]);s=W/1080.f;
 p.resize(W*H);pixels.resize(W*H*3);
 for(int j=0;j<N;j++)for(int i=0;i<N;i++)field[j][i]=2*rand1(j*N+i+31)-1;
 for(num=0;num<n;num++){
  t=start+num/30.f;
  if(mode==2)dive();else landscape(mode==1);
  #pragma omp parallel for
  for(int k=0;k<W*H;k++){
   auto &v=p[k];pixels[k*3]=min(255.f,max(0.f,v.r));pixels[k*3+1]=min(255.f,max(0.f,v.g));pixels[k*3+2]=min(255.f,max(0.f,v.b));
  }
  if(fwrite(pixels.data(),pixels.size(),1,stdout)!=1)return 1;
 }
}
#include "dive.h"
