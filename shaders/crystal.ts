/**
 * THE CLEAR STONE: the stone's eight planes traced analytically as cut glass,
 * with the one black stone inside it (docs/FILM-34.md). Two programs: BASE
 * traces the frame small, FINAL lays it out and traces again only where the
 * picture changes.
 */
const HEAD = /* glsl */ `
precision highp sampler2D;
uniform vec2 uRes;
uniform float uAspect;
varying vec2 vUv;
`;

export const CRYSTAL_VERT = /* glsl */ `
varying vec2 vUv;
void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }
`;

const TRACE = /* glsl */ `
uniform vec3 uRo;       // camera, object space
uniform mat3 uCam;      // right, up, back (columns), object space
uniform mat3 uW;        // object -> studio
uniform vec4 uLens;     // tan(half fov), shift x, shift y
uniform vec4 uGround;   // the floor: its up and its height, in object space
uniform vec2 uMirrorK;  // how much of the stone it gives back, and how fast that goes with height
uniform float uInside;  // camera is inside the glass
uniform float uSkin;    // 0: the entry surface behaves as air (as the lens passes through it)
uniform vec4 uClear;    // radius of the cleared heart, softness, dark sigma, clear sigma
uniform vec4 uCore;     // the light within: position (object), strength
uniform vec4 uCoreR;    // its size, spin (cos, sin), glow
uniform mat3 uTR; uniform vec3 uTT; uniform vec4 uTx; // word plane: object -> word camera; depth, tan, coverage
uniform float uDay; uniform float uFloor; uniform float uEdge; uniform vec2 uThread; uniform float uCurve; uniform float uSheen; uniform float uBow;     // how much the facets are pillowed
uniform float uDisp;
uniform float uAAx; // when a path has too little left to matter
uniform float uSoft;    // edge radius
uniform vec4 uIn[5]; uniform mat3 uInR[5]; uniform int uMany; uniform vec4 uInB; uniform vec4 uInK; // the black stone within (one, or opened into five): place, size; object -> its own frame; mirror, thread head, thread strength, on
uniform sampler2D uWord; uniform sampler2D uClaims; uniform vec4 uWordBox; // texture box: x0,y0,w,h (word-camera tan units)
const vec3 PAPER = vec3(.9216,.9131,.8879);
const vec3 INK = vec3(.0030,.0033,.0052);
const vec4 AX=vec4(0.634978,-0.624221,-0.631430,0.641942);
const vec4 AY=vec4(0.440007,0.469783,0.450102,0.419309);
const vec4 AZ=vec4(0.634978,0.624221,-0.631430,-0.641942);
const vec4 AD=vec4(0.451637,0.444210,0.449189,0.456438);
const vec4 BX=vec4(0.684862,-0.684862,-0.684862,0.684862);
const vec4 BY=vec4(-0.248854,-0.248854,-0.248854,-0.248854);
const vec4 BZ=vec4(0.684862,0.684862,-0.684862,-0.684862);
const vec4 BD=vec4(0.482777,0.482777,0.482777,0.482777);
float ss(float a,float b,float x){ x=clamp((x-a)/(b-a),0.,1.); return x*x*(3.-2.*x); }
float box(vec2 p, vec2 c, vec2 h, float s){ vec2 d=abs(p-c)-h; float q=length(max(d,0.))+min(max(d.x,d.y),0.); return 1.-ss(-s,s,q); }

// THE STUDIO as the glass passes it on. x right, y up, z toward the camera. A bright field behind, black flags at the sides, a bank overhead.
vec3 studio(vec3 d){
  float b=-d.z; vec2 w=(d.xy-vec2(.02,.08))*vec2(1.2,1.);
  float pool = exp(-dot(w,w)*mix(1.35,.40,uDay));
  vec3 c = vec3(.006,.0062,.007);
  c += PAPER*ss(.0,.5,b)*(.14+.96*pool)*(1.+.07*uDay);
  c += vec3(2.3,2.32,2.36)*ss(.40,.78,d.y)*(.10+.90*ss(-.55,.5,b+.45*d.x));
  c += PAPER*uFloor*ss(.30,.95,-d.y)*(.35+.65*ss(-.4,.6,d.x));
  c += vec3(2.0,2.02,2.08)*box(vec2(atan(d.x,d.z),d.y),vec2(-.93,.02),vec2(.085,.62),.016)*ss(-.3,0.,d.z);
  return c;
}
// ... and as its polish mirrors it (lights linked to the surface only): two banks, each with one crisp edge and a long fall, and a graded sky
vec3 front(vec3 d){
  float az=atan(d.x,d.z), y=d.y;
  float v=ss(-1.,-.1,y)*(1.-.75*ss(.25,.85,y));
  float l=ss(-1.92,-1.88,az)*exp(-max(az+1.88,0.)*3.4)*step(az,0.);      // left bank: crisp at the back, long fall to the front
  float r=ss(1.98,1.94,az)*exp(-max(1.94-az,0.)*4.2)*step(0.,az);
  vec3 c=vec3(.006,.0063,.0072);
  c+=vec3(2.5,2.52,2.6)*(l+r*.6)*v;
  float q=y*.90-d.x*.40+d.z*.18;                                        // the sky bank, hung at an angle
  c+=vec3(3.4,3.42,3.5)*ss(.560,.572,q)*exp(-max(q-.565,0.)*8.5);
  c+=vec3(1.5,1.51,1.56)*ss(.90,.905,q)*exp(-max(q-.90,0.)*16.);
  c+=vec3(2.8,2.82,2.9)*box(vec2(az,y),vec2(-.80,-.20),vec2(.028,.62),.008)*(.25+.75*ss(-.8,.35,y));
  c+=vec3(1.2,1.21,1.25)*box(vec2(az,y),vec2(.62,-.30),vec2(.012,.50),.006);
  c+=PAPER*.42*ss(.3,1.,-d.z);
  return c;
}

// where a ray leaving p meets the word plane, in texture space
vec3 wordUv(vec3 q, vec3 d, float tmax){
  vec3 r=uTR*d; float t=(-uTx.x-q.z)/(abs(r.z)<1e-4?1e-4:r.z);
  float ok = t>0. && t<tmax ? 1. : 0.;
  return vec3(((q.xy+r.xy*t)/(uTx.x*uTx.y)-uWordBox.xy)/uWordBox.zw, ok);
}
// The words are stored as a soft ramp across each edge, so they stay sharp at any magnification. W: wanted edge width, in texels.
float tap(vec2 u, float W){
  vec2 e=step(vec2(0.),u)*step(u,vec2(1.)); float l=max(0.,log2(W/7.));
  float c=uTx.w<0.?textureLod(uWord,u,l).r:textureLod(uClaims,vec2(u.x,(u.y+uTx.w)*.5),l).r;
  return clamp(.5+(c-.5)*max(1.,7.5/W),0.,1.)*e.x*e.y;
}
// the word through a prism: three wavelengths, each tap as wide as the gap to the next, so the spectrum is continuous
vec3 wordSpec(vec3 p, vec3 dr, vec3 db, float w0){
  vec3 q=uTR*p+uTT, a=wordUv(q,dr,1e4), b=wordUv(q,db,1e4);
  if(a.z*b.z<.5) return vec3(0.);
  vec2 s=(b.xy-a.xy)*.5, m=max(-a.xy,a.xy-1.); if(max(m.x,m.y)>.3) return vec3(0.);
  float W=max(w0,length(s*vec2(2048.,uTx.w<0.?2048.*uWordBox.w/uWordBox.z:1024.))*1.25);
  float k0=tap(a.xy,W),k1=tap(a.xy+s,W),k2=tap(b.xy,W);
  vec3 k=vec3(k0*.80+k1*.20,k0*.14+k1*.72+k2*.14,k1*.20+k2*.80); float sm=ss(26.,120.,W); return mix(vec3((k0+k1+k2)/3.),k,.62*(1.-sm))*(1.-.6*sm)*uTx.z; // smeared past reading it is only a shade
}
float tExit(vec3 ro, vec3 rd, out vec3 n){
  vec4 a=AX*rd.x+AY*rd.y+AZ*rd.z, b=BX*rd.x+BY*rd.y+BZ*rd.z;
  vec4 ta=(AD-(AX*ro.x+AY*ro.y+AZ*ro.z))/max(a,1e-6), tb=(BD-(BX*ro.x+BY*ro.y+BZ*ro.z))/max(b,1e-6);
  ta=mix(ta,vec4(1e4),lessThan(a,vec4(1e-5))); tb=mix(tb,vec4(1e4),lessThan(b,vec4(1e-5)));
  float t=min(min(min(ta.x,ta.y),min(ta.z,ta.w)),min(min(tb.x,tb.y),min(tb.z,tb.w)));
  vec4 sa=step(ta,vec4(t)), sb=step(tb,vec4(t));
  n=normalize(vec3(dot(AX,sa)+dot(BX,sb),dot(AY,sa)+dot(BY,sb),dot(AZ,sa)+dot(BZ,sb))+1e-7);
  return max(t,0.);
}
bool tEnter(vec3 ro, vec3 rd, out float t0, out vec3 n){
  vec4 a=AX*rd.x+AY*rd.y+AZ*rd.z, b=BX*rd.x+BY*rd.y+BZ*rd.z;
  a=mix(a,vec4(1e-6),lessThan(abs(a),vec4(1e-6))); b=mix(b,vec4(1e-6),lessThan(abs(b),vec4(1e-6)));
  vec4 ta=(AD-(AX*ro.x+AY*ro.y+AZ*ro.z))/a, tb=(BD-(BX*ro.x+BY*ro.y+BZ*ro.z))/b;
  bvec4 fa=lessThan(a,vec4(0.)), fb=lessThan(b,vec4(0.)); // mix() by a bool: by a float it would lose the small number in the big one
  vec4 ea=mix(vec4(-1e4),ta,fa), eb=mix(vec4(-1e4),tb,fb), xa=mix(ta,vec4(1e4),fa), xb=mix(tb,vec4(1e4),fb);
  t0=max(max(max(ea.x,ea.y),max(ea.z,ea.w)),max(max(eb.x,eb.y),max(eb.z,eb.w)));
  float t1=min(min(min(xa.x,xa.y),min(xa.z,xa.w)),min(min(xb.x,xb.y),min(xb.z,xb.w)));
  if(t0>=t1||t0<=0.) return false;
  vec4 sa=step(vec4(t0),ea), sb=step(vec4(t0),eb);
  n=normalize(vec3(dot(AX,sa)+dot(BX,sb),dot(AY,sa)+dot(BY,sb),dot(AZ,sa)+dot(BZ,sb))+1e-7);
  return true;
}
// a facet is not a flat plane: its edges are polished round and its face is pillowed, like a hand-ground lens
vec3 shade(vec3 g, vec3 p, float w, out float ed){
  vec4 wa=clamp(1.-(AD-(AX*p.x+AY*p.y+AZ*p.z))/w,0.,1.), wb=clamp(1.-(BD-(BX*p.x+BY*p.y+BZ*p.z))/w,0.,1.);
  wa*=wa; wb*=wb;
  vec3 n=normalize(vec3(dot(AX,wa)+dot(BX,wb),dot(AY,wa)+dot(BY,wb),dot(AZ,wa)+dot(BZ,wb))+g*1e-3);
  ed=clamp(dot(wa,vec4(1.))+dot(wb,vec4(1.))-1.,0.,1.);
  vec3 r=p-vec3(0.,g.y>0.?.14:-.60,0.); r-=g*dot(r,g);
  vec2 h=normalize(vec2(g.z,-g.x)+1e-5); float a=r.x*h.x+r.z*h.y; vec3 H=vec3(h.x,0.,h.y)*a;
  return normalize(n+uBow*(g.y>0.?1.:.8)*(H+(r-H)*.30));
}
float fres(float c, float eta){
  float k=1.-eta*eta*(1.-c*c); if(k<=0.) return 1.; float ct=sqrt(k);
  float a=(eta*c-ct)/(eta*c+ct), b=(c-eta*ct)/(c+eta*ct); return clamp(.5*(a*a+b*b),0.,1.);
}
vec3 refr(vec3 d, vec3 n, float eta){ float c=dot(d,n); float k=max(1.-eta*eta*(1.-c*c),0.); return normalize(eta*d-(eta*c+sqrt(k))*n); }
float chord(vec3 ro, vec3 rd, float t, float R){
  if(R<=0.) return 0.;
  vec3 q=ro-uCore.xyz; float b=dot(q,rd), c=dot(q,q)-R*R, h=b*b-c; if(h<=0.) return 0.; h=sqrt(h);
  return max(0.,min(t,-b+h)-max(0.,-b-h));
}
// one thread of indigo light that runs along the polished edges
const vec3 INDIGO=vec3(.105,.047,.87);
float thread(vec3 p){ float d=(uThread.x-p.y); vec2 h=normalize(p.xz+1e-5); return uThread.y*ss(.03,.10,abs(p.y))*ss(.90,.985,max(h.x,h.y))*(d>0.?exp(-d*3.2):exp(d*40.)); } // on two of its ridges only
// the black stone that lives in the glass: hit distance (or none) and what it looks like
bool inner(vec3 ro, vec3 rd, float tmax, out float t, out vec3 c){
  t=tmax; c=vec3(0.);
  // (One sphere round them all, then each one's own, then the round bar it fits in: a ray that misses any of these misses the stone.)
  { vec3 m=ro-uInB.xyz; float mb=dot(m,rd), mc=dot(m,m)-uInB.w; if(mb*mb<mc||(mb>0.&&mc>0.)) return false; }
  float best=tmax; vec3 p=vec3(0.), f=vec3(0.,1.,0.), d=vec3(0.,0.,1.); mat3 M=mat3(1.);
  for(int i=0;i<5;i++){
    if(i>=uMany) break;
    vec4 I=uIn[i]; mat3 R=uInR[i];
    vec3 ax=vec3(0.,1.,0.)*R, o=ro-I.xyz, k=cross(rd,ax); float side=dot(o,k); if(side*side>.55*I.w*I.w*dot(k,k)) continue;
    vec3 m=o+ax*(.464*I.w); float mb=dot(m,rd), mc=dot(m,m)-2.19*I.w*I.w; if(mb*mb<mc||(mb>0.&&mc>0.)) continue;
    vec3 q=R*o/I.w, e=R*rd, g; float t0;
    if(!tEnter(q,e,t0,g)||t0*I.w>=best) continue;
    best=t0*I.w; p=q+e*t0; d=e; f=g; M=R;
  }
  t=best; c=vec3(0.); if(best>=tmax) return false;
  float ed; vec3 n=shade(f,p,uSoft*1.6,ed);
  float k=clamp(-dot(n,d),.02,1.), F=.05+.95*pow(1.-k,5.);
  vec3 r=reflect(d,n); r=uW*(r*M); // (v*M = transpose(M)*v)
  vec3 e=max(front(r)*1.35+studio(r)*.35-.45*(1.-F),0.); c=vec3(.0028,.0030,.0046)+F*uInK.x*e*(1.+1.1*ss(.8,3.,e.g));
  float dd=uInK.y-p.y; vec2 h=normalize(p.xz+1e-5);
  c=mix(c,INDIGO*1.35,uInK.z*ss(.10,.40,ed)*ss(.90,.985,max(h.x,-h.y))*(dd>0.?exp(-dd*2.6):exp(dd*40.)));
  return true;
}
vec4 trace(vec2 ndc){
  vec3 rd=normalize(uCam*vec3((ndc.x-uLens.y)*uAspect*uLens.x,(ndc.y-uLens.z)*uLens.x,-1.));
  vec3 ro=uRo, col=vec3(0.), thr=vec3(1.); const float N0=1.60;
  float seen=1.;
  if(uInside<.5){
    float t0; vec3 g;
    if(!tEnter(ro,rd,t0,g)){
      // Not the stone: the floor it stands over, and the stone again in that.
      float dn=dot(rd,uGround.xyz);
      if(uMirrorK.x<.002||dn>-1e-5) return vec4(0.);
      ro+=rd*((uGround.w-dot(ro,uGround.xyz))/dn); rd=reflect(rd,uGround.xyz);
      if(!tEnter(ro,rd,t0,g)) return vec4(0.);
      seen=uMirrorK.x*exp(-uMirrorK.y*t0*dot(rd,uGround.xyz)); seen*=smoothstep(.004,.05,seen);
      if(seen<.004) return vec4(0.);
    }
    float ed; vec3 p=ro+rd*t0, n=shade(g,p,uSoft,ed);
    float c=clamp(-dot(n,rd),.03,1.), F=fres(c,1./N0)*uSkin;
    vec3 rr=reflect(rd,n); float s0=dot(rr,g); if(s0<.02) rr=normalize(rr+g*(.03-s0));
    col+=F*front(uW*rr)*uSheen; thr*=1.-F;
    if(ed>.001){ float k=ed*uEdge*uSkin; vec3 q=refr(rd,n,1./N0); float h=thread(p)*ss(.16,.36,ed); col+=thr*(k*studio(uW*normalize(q+rd*.6))*(1.-h)+INDIGO*h); thr*=(1.-k)*(1.-h); } // a polished edge passes the studio on once, and that is all
    rd=refr(rd,n,mix(1.,1./N0,uSkin)); float s=dot(rd,g); if(s>-.02) rd=normalize(rd-g*(s+.03));
    ro=p-g*1e-4;
  }
  float lod=.7;
  for(int i=0;i<BOUNCES;i++){
    vec3 g; float t=tExit(ro,rd,g);
    { float ti; vec3 ci; if(inner(ro,rd,t,ti,ci)){ col+=thr*exp(-uClear.w*ti)*ci; thr=vec3(0.); break; } }
    float L=t; if(uClear.x<2.6) L=.5*(chord(ro,rd,t,uClear.x)+chord(ro,rd,t,uClear.x+uClear.y));
    if(uCore.w>.001){
      vec3 q=uCore.xyz-ro; float b=clamp(dot(q,rd),0.,t); vec3 m=q-rd*b; float dd=dot(m,m);
      float dark=uClear.x<2.6?exp(-uClear.z*max(0.,b-chord(ro,rd,b,uClear.x))):1.;
      if(uCoreR.w>.001){ float D=sqrt(dd+.016); float I=(atan((t-b)/D)+atan(b/D))/D; col+=thr*dark*uCore.w*uCoreR.w*vec3(.0390,.0386,.0398)*I; }
      float k=dd/(uCoreR.x*uCoreR.x); if(k<9.) col+=thr*dark*uCore.w*vec3(.62,.615,.63)*exp(-k*2.);
    }
    thr*=exp(-(uClear.z*(t-L)+uClear.w*L)*vec3(1.03,1.,.965));
    float ed; vec3 p=ro+rd*t, n=shade(g,p,i<2?uSoft:uSoft*.3,ed);
    float c=clamp(dot(n,rd),.001,1.), F=fres(c,N0);
    if(ed>.001&&i<3){ float k=ed*uEdge; vec3 q=F<.999?refr(rd,-n,N0):reflect(rd,n); float h=i<2?thread(p)*ss(.16,.36,ed):0.; col+=thr*(k*studio(uW*q)*(1.-h)+INDIGO*h); thr*=(1.-k)*(1.-h); }
    if(F<1.&&max(thr.r,thr.g)*(1.-F)>.004){
      vec3 e;
      vec3 dg=refr(rd,-n,N0); e=studio(uW*dg);
      if(uTx.z>.001){ e=mix(e,INK,wordSpec(p,refr(rd,-n,N0-uDisp),refr(rd,-n,N0+uDisp),lod)); }
      col+=thr*(1.-F)*e;
    }
    thr*=F; if(max(thr.r,thr.g)<uAAx) break;
    rd=reflect(rd,n); float s=dot(rd,g); if(s>-.02) rd=normalize(rd-g*(s+.03));
    ro=p-g*1e-4; lod*=1.35;
  }
  col+=thr*mix(.25,.8,uInside)*studio(uW*rd);
  col=max(col,1e-5); { float l=max(col.r,max(col.g,col.b))/.9216; if(l<1.) col*=pow(l,uCurve); } // deepen the middle: ink, silver, white
  vec3 hi=1.-.075*exp(-(col-.925)/.35); col=mix(col,hi,step(.925,col)); // paper stays paper, highlights roll to white
  return vec4(pow(col,vec3(1./2.2)),1.)*seen;
}
`;

export const CRYSTAL_BASE = HEAD + TRACE + /* glsl */ `
void main(){ gl_FragColor=trace(vUv*2.-1.); }
`;

export const CRYSTAL_FINAL = HEAD + TRACE + /* glsl */ `
uniform float uMix; uniform sampler2D base; uniform vec2 baseRes; uniform vec4 uAA; // on, threshold, rays, show
float hash(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
void main(){
  vec2 x=vUv*baseRes-.5; ivec2 c=ivec2(floor(x)), m=ivec2(baseRes)-1;
  vec4 hi=vec4(-1.),lo=vec4(2.);
  for(int j=-1;j<=2;j++)for(int i=-1;i<=2;i++){ vec4 s=texelFetch(base,clamp(c+ivec2(i,j),ivec2(0),m),0); hi=max(hi,s); lo=min(lo,s); }
  vec4 a=textureLod(base,vUv,0.); vec4 d=hi-lo; float k=max(max(d.r,d.g),max(d.b,d.a));
  if(k>uAA.y && uAA.x>.5){
    vec4 sum=vec4(0.); int N=k>uAA.y*3.?int(uAA.z):2;
    for(int i=0;i<N;i++){ float t=float(i)*2.399963+.6, r=sqrt((float(i)+.5)/float(N))*.62; sum+=trace((gl_FragCoord.xy+vec2(cos(t),sin(t))*r)/uRes*2.-1.); }
    a=sum/float(N); if(uAA.w>.5) a=vec4(k>uAA.y*3.?1.:.4,0.,0.,1.);
  }
  a.rgb+=(hash(gl_FragCoord.xy)-.5)/255.*a.a;
  gl_FragColor=uMix*vec4(min(a.rgb,vec3(a.a)),a.a);
}
`;
