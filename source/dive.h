void fish(float x,float y,float len, float slope, float ph, float dept){
 float h=len*.123f;
 float tw=sinf(ph),ca=1-.03*slope,sa=slope;
 float X=x*W,Y=y*H;float l=len*W;
 float gain=1.0f-.53f*dept;
 if(X+l<0||X-l>W)return;
 RGB ink=mix(RGB{2,13,26},RGB{28,110,135},dept*.82);
 for(int j=max(0,int(Y-.42*l-1));j<min(H,int(Y+.42*l+1));j++)
 for(int i=max(0,int(X-.7*l-1));i<min(W,int(X+.7*l+1));i++){
   float u=((i-X)*ca+(j-Y)*sa)/l, v=(-(i-X)*sa+(j-Y)*ca)/l;
   float u1=.52f-u;
   if(u1<0||u1>1.12f)continue;
   float body=.153*sqrtf(sat(3.8f*u1*(.91f-u1)))*(1.20-.81*u1);
   v-=.036*sq(u1)*tw+.01f*u1;
   bool fin=(u1>.27&&u1<.60&&v<0&&v>-.136-.074*(1.-fabsf(u1-.45)*6))||(u1>.43&&u1<.66&&v>0&&v<.094+.052*(1-fabsf(u1-.56)*11));
   float av=fabsf(v);
   bool tail=(u1>.79f&&u1<1.02+.04*tw&&av<.022+(u1-.79f)*(.57+.12*tw)&&av>.04+(u1-.99-.04*tw)*.77);
   if(av>body&&!tail&&!fin)continue;
   float gleam=powf(sat(1-11*fabsf(v+.05)),3)*(.16+.45*sq(sinf(ph*.36)))*S(.06,.26,u1)*S(.88,.6,u1);
   RGB fc=ink+RGB{70,130,140}*gleam;
   if(sq(u1-.128)+sq(v+.004)<.00029)fc={0,7,15};
   put(i,j,fc,gain);
 }
}
void dive(){
 float cx=.38+.029*t,off=.03*sinf(t*1.1);
 #pragma omp parallel for schedule(dynamic,8)
 for(int j=0;j<H;j++){
  float y=(float)j/H;
  for(int i=0;i<W;i++){
   float x=(float)i/W,dx=x-cx;
   float zz=.27+y*1.55,r=dx/zz;
   float beam=fb(r*8+.35*t+.2*y,1.26+t*.22,5,.54);
   float volume=fb(r*20+.48*t-.18*y,4.22+t*.18,4,.64);
   float fine=noise(r*71+.51*t,4+.5*y+.41*t);
   float focus=expf(-.59*sq(r));
   float mixr=sat(.31f+.92f*beam+.36f*volume+.087f*fine);
   float ray=(.42+mixr*.91)*focus*expf(-4.39*y);
   RGB col=mix(RGB{1,29,52},RGB{6,107,134},expf(-3.88*y)) + RGB{79,184,177}*ray;
   float haze=expf(-5.2f*y-1.08f*sq(dx));
   col=col+RGB{13,50,43}*haze;
   if(y<.31){
    float q=1/(.10f+y*2.6f);
    float wx=dx*7*q,wy=q*4.3;
    float a=fb(wx*.43+t*.57,wy+.73*t,4);
    float b=fb(wx*.91+t*.38+.89*a,wy*1.9-.8*t+1.24*a,4);
    float c=fb(wx*2.2+.95*b+.47*t,wy*4.4+b*1.06+.6*a-t*.38,3);
    float k=1.0f-S(.0,.092,fabsf(a+.72*b+.19*c+.09));
    float u=(-.75*a-.68*b-.31*c+.19*k+.2);
    float sun=expf(-sq(dx/.22)-sq(y/.13));
    col=mix(col,RGB{1,42,59}+RGB{91,162,163}*sat(.46+u)+RGB{171,143,119}*(sun*(.62+u)+k*.12),S(.30,.0,y)*(.86+.07*c));
    col=col+RGB{51,39,26}*(sun+.9f*sat(u)*sun);
   }
   if(y>.53f){
    float slope=.96-.4*powf(fabsf(x-.56)*1.7,2);
    for(int k=0;k<3;k++){
     float a=fb(7*(x-t*k*.007)+k*9.5,2.4,7,.56);
     float border=slope+.068f*(k-1)-(.088f+.025f*k)*a;
     if(y>border){
      float rim=fb(8*x+.07*t+k*8,11*y,4);
      RGB rock=RGB{1,9,22}+RGB{2,45,54}*sat(.55-.19*k+.3*rim);
      col=mix(col,rock,.58f+.18f*k);
     }
    }
   }
   float vig=1-.30*sq(x-.5)*3.2-.36*S(.60,1,y);
   float grain=(rand1(j*W+i+15)-.5)*4;
   p[j*W+i]=col*vig+RGB{1,1,1}*grain;
  }
 }
 for(int k=0;k<1800;k++){
  float z=rand1(k*93+1);
  float x=rand1(k+1534)+.004*t*(1+z)+.013*z*sinf(t*.68+3.77*k);
  float y=rand1(k+7943)*1.23-t*.035*(.12+.82*z);
  float rad=.00051+.00095*sq(z)+.009*powf(z,21);
  float glow=(.65+.3*sinf(1.56*k+.58*t))*(z>.93?.22:.77);
  ellipse(x,y,rad,rad*.88,RGB{86,149,154},glow,0,true);
 }
 for(int k=0;k<114;k++){
  float m=rand1(k+476);
  float d=.18+.82*(1-k/114.f);
  float x=1.21-1.67*m+t*(.052+.074*(1-d));
  float y=.278-.078*sinf(3*x-.025*t)+(.12+.26*m)*(rand1(k+369)-.52)+.004*sinf(t+12*m)+.042*d;
  float len=(.012+.065*sq(1-d))*(.66+.67*rand1(k*81+52));
  float slope=-.36*cosf(x*3-.025*t)+.08*cosf(t+12*m);
  fish(x,y,len,slope,t*(6+1.7*d)+9*k,d);
 }
 for(int k=0;k<9;k++){
  float x=-.73+.90*rand1(88877+k)+t*.24;
  float y=.71+.13*rand1(k*7+373)+.023*sinf(2*x+1.3*k+t*.37)+.046*cosf(x*3-t*.35);
  fish(x,y,.07+.092*rand1(k*9+561),.143*cosf(2*x+1.3*k+t*.37)-.126*sinf(x*3-t*.35),t*4.6+11.7*k,.27f);
 }
}
