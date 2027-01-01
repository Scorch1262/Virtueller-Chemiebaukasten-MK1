"""GLSL-Programme der 3D-Ansicht (OpenGL 3.3)."""

# stufe: wie smoothstep, aber auch mit vertauschten Grenzen festgelegt (das überlässt GLSL sonst dem Treiber)
KOPF = "#version 330 core\nfloat stufe(float a, float b, float x){ float t=clamp((x-a)/(b-a),0.,1.); return t*t*(3.-2.*t); }\n" \
       "vec2 stufe(vec2 a, vec2 b, vec2 x){ vec2 t=clamp((x-a)/(b-a),0.,1.); return t*t*(3.-2.*t); }\n" \
       "vec3 stufe(vec3 a, vec3 b, vec3 x){ vec3 t=clamp((x-a)/(b-a),0.,1.); return t*t*(3.-2.*t); }\n"

GEMEINSAM = """
uniform vec3 uAuge;
uniform vec3 uSonne;          // Richtung zum Hauptlicht
uniform float uHell;          // Raumlicht 0..1
uniform vec4 uLampe;          // Punktlicht: Ort, Reichweite
uniform vec3 uLampeF;
uniform float uZeit;

float zuf(vec3 p){ p=fract(p*vec3(.1031,.1030,.0973)); p+=dot(p,p.yxz+33.33); return fract((p.x+p.y)*p.z); }
float rausch(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(mix(zuf(i),zuf(i+vec3(1,0,0)),f.x),mix(zuf(i+vec3(0,1,0)),zuf(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(zuf(i+vec3(0,0,1)),zuf(i+vec3(1,0,1)),f.x),mix(zuf(i+vec3(0,1,1)),zuf(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec3 p){ return .5*rausch(p)+.25*rausch(p*2.03)+.125*rausch(p*4.1)+.0625*rausch(p*8.2); }

float kasten(vec3 d, vec3 mitte, vec2 gr, float weich, bool kreuz){
  vec3 m=normalize(mitte); float k=dot(d,m); if(k<=0.02) return 0.;
  vec3 u=normalize(cross(vec3(0,1,0),m)), v=cross(m,u); vec2 q=vec2(dot(d,u),dot(d,v))/k;
  vec2 a=stufe(gr+weich,gr-weich,abs(q)); float s=a.x*a.y;
  if(kreuz) s*=stufe(.012,.012+weich+.01,abs(q.x))*stufe(.010,.010+weich+.01,abs(q.y-.05));
  return s; }
// Studio-Umgebung für Spiegelungen: Fenster links, Leuchtstreifen oben, helle Rückwand
vec3 umgebung(vec3 d, float rau){
  float w=.02+rau*.55;
  vec3 c=mix(vec3(.10,.11,.13),vec3(.34,.38,.42),stufe(-.25-w,.15+w,d.y));
  c=mix(c,vec3(.20,.22,.25),stufe(.3,1.,d.y));
  float a=1./(1.+rau*5.);
  c+=vec3(1.,.98,.94)*5.2*a*kasten(d,vec3(-.85,.55,.42),vec2(.42,.55),w,rau<.35);
  c+=vec3(.80,.92,1.)*3.0*a*kasten(d,vec3(.9,.75,.25),vec2(.16,.75),w,false);
  c+=vec3(1.)*2.2*a*kasten(d,vec3(.0,1.,-.25),vec2(.9,.14),w,false);
  c+=vec3(.70,.80,.86)*.55*stufe(.55,.0,length(d-vec3(0,.12,-1.)));
  return c*uHell+uLampeF*.02; }
"""

LICHT = """
uniform sampler2DShadow uSchatten;
uniform sampler2DShadow uSchattenG;
uniform mat4 uSM;
float schatten(vec3 p, vec3 n){
  vec4 q=uSM*vec4(p+n*.25,1.); vec3 s=q.xyz*.5+.5; if(s.x<0.||s.x>1.||s.y<0.||s.y>1.||s.z>1.) return 1.;
  float e=0.,g=0.; vec2 px=1./vec2(textureSize(uSchatten,0)), pg=1./vec2(textureSize(uSchattenG,0));
  for(int i=0;i<9;i++){ vec2 o=vec2(i%3-1,i/3-1)*1.6; e+=texture(uSchatten,vec3(s.xy+o*px,s.z-.0012)); g+=texture(uSchattenG,vec3(s.xy+o*pg*1.3,s.z-.0012)); }
  return (e/9.)*mix(.76,1.,g/9.); }
vec3 beleuchte(vec3 p, vec3 n, vec3 v, vec3 f, float metall, float rau){
  float sch=schatten(p,n);
  float d=max(dot(n,uSonne),0.)*sch;
  vec3 h=normalize(uSonne+v);
  float gl=mix(220.,6.,sqrt(rau));
  float sp=pow(max(dot(n,h),0.),gl)*(gl+8.)*.02*sch*(1.-.6*rau);
  vec3 amb=mix(vec3(.17,.18,.20),vec3(.50,.53,.57),.5+.5*n.y);
  float fr=pow(1.-max(dot(n,v),0.),5.);
  vec3 F0=mix(vec3(.04),f,metall), F=F0+(max(vec3(1.-rau),F0)-F0)*fr;
  vec3 c=f*(1.-metall)*(amb*uHell+vec3(1.,.97,.92)*d*1.05*uHell);
  c+=umgebung(reflect(-v,n),rau)*F*(1.-.5*rau)+vec3(1.,.97,.92)*sp*F0*3.*uHell;
  vec3 l=uLampe.xyz-p; float a=length(l); float q=1./(1.+a*a/(uLampe.w*uLampe.w)); l/=max(a,.001);
  c+=uLampeF*q*(f*(1.-.7*metall)*(max(dot(n,l),0.)*.8+.12)+F0*pow(max(dot(n,normalize(l+v)),0.),gl)*2.);
  return c; }
"""

# ---------------------------------------------------------------------- feste Teile (mit Instanzen)
FEST_V = KOPF + """
in vec3 in_pos; in vec3 in_norm; in mat4 i_M; in vec4 i_farbe; in vec4 i_art;   // Farbe+Leuchten, metall/rau/Muster/Zufall
uniform mat4 uVP; out vec3 wPos,wN,lPos; out vec4 vF,vA;
void main(){ vec4 p=i_M*vec4(in_pos,1.); wPos=p.xyz; wN=mat3(i_M)*in_norm; lPos=in_pos; vF=i_farbe; vA=i_art; gl_Position=uVP*p; }"""
FEST_F = KOPF + GEMEINSAM + LICHT + """
in vec3 wPos,wN,lPos; in vec4 vF,vA; out vec4 aus;
void main(){
  vec3 n=normalize(wN), v=normalize(uAuge-wPos); if(dot(n,v)<0.) n=-n;
  vec3 f=vF.rgb; float rau=vA.y, metall=vA.x;
  if(vA.z>.5&&vA.z<1.5){                                   // Metall mit Überzug: rauer, fleckig
    float b=fbm(lPos*7.+vA.w*9.); n=normalize(n+(vec3(rausch(lPos*16.),rausch(lPos*16.+7.),rausch(lPos*16.+13.))-.5)*.9);
    f*=.6+.9*b; rau=.7; }
  else if(vA.z>1.5&&vA.z<2.5){ f*=.82+.36*fbm(lPos*3.+vA.w*7.); }                       // Stein
  else if(vA.z>2.5&&vA.z<3.5){ f*=.80+.35*rausch(vec3(lPos.x*.35,lPos.y*4.,lPos.z*7.))+.1*rausch(lPos*vec3(2.,30.,40.)); } // Holz
  else if(vA.z>3.5&&vA.z<4.5){ n=normalize(n+(vec3(rausch(lPos*9.),rausch(lPos*9.+5.),rausch(lPos*9.+11.))-.5)*.35); f*=.8+.4*rausch(lPos*5.+vA.w*5.); } // Röhre
  else if(vA.z>4.5){ f*=.9+.2*rausch(lPos*40.); n=normalize(n+(vec3(rausch(lPos*30.),rausch(lPos*30.+5.),rausch(lPos*30.+11.))-.5)*.4); } // Pulver
  vec3 c=beleuchte(wPos,n,v,f,metall,rau)+f*vF.a;
  aus=vec4(c,1.); }"""

SCHATTEN_V = KOPF + """
in vec3 in_pos; in mat4 i_M; uniform mat4 uVP; void main(){ gl_Position=uVP*i_M*vec4(in_pos,1.); }"""
SCHATTEN_F = KOPF + "void main(){}"

# ---------------------------------------------------------------------- Tisch und Rückwand
RAUM_V = KOPF + """
in vec3 in_pos; uniform mat4 uVP; out vec3 wPos; void main(){ wPos=in_pos; gl_Position=uVP*vec4(in_pos,1.); }"""
RAUM_F = KOPF + GEMEINSAM + LICHT + """
in vec3 wPos; out vec4 aus; uniform int uTeil; uniform vec4 uPf[12]; uniform vec3 uPfF[12]; uniform int uPfN;
void main(){
  vec3 v=normalize(uAuge-wPos);
  if(uTeil==1){                                            // Rückwand: weiches Licht
    vec2 q=vec2(wPos.x/105.,(wPos.y-22.)/52.); float l=exp(-dot(q,q)*1.15);
    vec3 c=mix(vec3(.006,.008,.011),vec3(.118,.152,.180),l);
    float g=(stufe(.985,1.,abs(fract(wPos.x/20.)*2.-1.))+stufe(.985,1.,abs(fract(wPos.y/20.)*2.-1.)))*.025*l;
    aus=vec4((c+g)*uHell+uLampeF*.05/(1.+pow(length(wPos-uLampe.xyz)/60.,2.)),1.); return; }
  vec3 n=vec3(0,1,0); vec3 f=vec3(.036,.042,.050); float rau=.44;
  if(uTeil==2){ f=vec3(.05,.055,.065); n=vec3(0,0,1); rau=.5; }
  else {
    f*=.95+.1*fbm(wPos*vec3(.5,1.,.5));
    vec2 k=abs(fract(wPos.xz/10.+.5)-.5)*10.; float lin=stufe(.09,.03,min(k.x,k.y)); f=mix(f,f*2.4,lin*.6);
    vec2 r=vec2(66.,36.)-abs(wPos.xz); f=mix(vec3(.03,.33,.29),f,stufe(.35,.45,min(r.x,r.y)-.5)+stufe(.25,.15,min(r.x,r.y)-.5));
    for(int i=0;i<uPfN;i++){ vec2 d=wPos.xz-uPf[i].xy; float w=atan(d.y,d.x); float R=uPf[i].z*(1.+.16*sin(w*3.+uPf[i].x)+.09*sin(w*7.+uPf[i].y));
      float a=stufe(R,R-.25,length(d)); if(a>0.){ f=mix(f,f*exp(-uPfF[i]*.8)*.85,a); rau=mix(rau,.05,a); n=normalize(n+vec3(normalize(d+.001).x,0,normalize(d+.001).y)*stufe(R-.7,R,length(d))*a*.5); } } }
  aus=vec4(beleuchte(wPos,n,v,f,0.,rau),1.); }"""

# ---------------------------------------------------------------------- Glas
GLAS_V = KOPF + """
in vec3 in_pos; in vec3 in_norm; uniform mat4 uM,uVP; uniform vec4 uNassbis; out vec3 wPos,wN,lPos; out float vAussen,vInnen;
void main(){ vec4 p=uM*vec4(in_pos,1.); wPos=p.xyz; wN=mat3(uM)*in_norm; lPos=in_pos; vAussen=dot(in_norm.xz,in_pos.xz); vInnen=dot(in_norm,uNassbis.xyz*uNassbis.w-in_pos); gl_Position=uVP*p; }"""
GLAS_F = KOPF + GEMEINSAM + """
in vec3 wPos,wN,lPos; in float vAussen,vInnen; out vec4 aus;
uniform vec4 uTon;            // Farbe der Durchsicht, Deckung
uniform float uNebel,uNass,uSpiegel,uMilch,uSicht,uGlut; uniform vec4 uEbene; uniform vec4 uNassbis; // Flüssigkeitsspiegel
void main(){
  vec3 n=normalize(wN), v=normalize(uAuge-wPos); float vz=1.; if(dot(n,v)<0.){ n=-n; vz=-1.; }
  float nass=0.;
  if(uNass>.01){                                           // Tropfen, die an der Wand hinunterlaufen
    vec2 q=vec2(atan(lPos.z,lPos.x)*3.5,lPos.y*1.3); float s=zuf(vec3(floor(q.x*2.),3.,1.)); q.y+=uZeit*(.25+.9*s*s)*step(.55,s)*1.2;
    vec2 z=floor(q*2.), a=fract(q*2.)-.5; float h=zuf(vec3(z,2.)); a+=(vec2(h,fract(h*17.))-.5)*.5;
    float d=stufe(.30*h,.05*h,length(a*vec2(1.,.75)))*step(1.-uNass*.8,fract(h*7.3)); nass=d; n=normalize(n+vec3(a.x,a.y,0.)*d*2.2); }
  float nv=max(dot(n,v),0.);
  float F=.035+.965*pow(1.-nv,4.6);
  vec3 r=reflect(-v,n);
  vec3 c=umgebung(r,.04)*F*1.15;
  vec3 h=normalize(uSonne+v); c+=vec3(1.,.97,.92)*pow(max(dot(n,h),0.),420.)*5.*uHell;
  vec3 l=normalize(uLampe.xyz-wPos); float e=length(uLampe.xyz-wPos); c+=uLampeF*(pow(max(dot(n,normalize(l+v)),0.),160.)*.5+F*.35)/(1.+e*e/(uLampe.w*uLampe.w));
  float kante=pow(1.-nv,2.6);
  float a=clamp(kante*.50+F*.45,0.,1.);
  c+=vec3(.34,.43,.44)*kante*.26*uHell;                    // helle Kante
  a=max(a,uTon.a); c+=uTon.rgb*uTon.a*(.20+.30*max(n.y,0.)+.18*nv)*uHell;
  if(uMilch>0.){ a=max(a,uMilch); c+=vec3(.62,.66,.68)*uMilch*(.35+.65*max(dot(n,uSonne),0.)+.25*nv)*uHell; }
  if(uNebel>.01){ float b=uNebel*(.16+.34*fbm(wPos*3.))*(.6+.4*nv); a=a+b*(1.-a); c+=vec3(.75,.80,.84)*b*uHell; }
  c+=vec3(.8,.9,.95)*nass*.10*uHell; a=max(a,nass*.18);
  if(uSpiegel>.01){ float u=dot(lPos,uEbene.xyz)-uEbene.w; float m=uSpiegel*stufe(.15,-.25,u); if(vAussen<0.){ aus=vec4(c,a)*uSicht*(1.-m); return; } m*=.80+.25*fbm(lPos*2.);
    vec3 q=normalize(vec3(r.x,r.y*.3+.42+.10*fbm(lPos*1.5),r.z)); vec3 s=min(pow(umgebung(q,.06),vec3(1.7))*vec3(1.,.97,.93)*.75,vec3(1.1))+umgebung(r,.2)*.22; c=mix(c,s,m*.96); a=mix(a,1.,m*.97); }
  c+=vec3(1.,.22,.04)*uGlut;
  // Innenwand und Boden unter dem Flüssigkeitsspiegel: Glas an Wasser spiegelt kaum
  float bedeckt=vInnen>0.?stufe(.08,-.08,dot(lPos,uNassbis.xyz)-uNassbis.w):0.;
  aus=vec4(c,a)*uSicht*(1.-.94*bedeckt); }"""

# ---------------------------------------------------------------------- Flüssigkeit: Strahl durch das Volumen
FLUESSIG_V = KOPF + """
in vec3 in_pos; in vec3 in_norm; uniform mat4 uM,uVP; out vec3 vLok,vN;
void main(){ vLok=in_pos; vN=mat3(uM)*in_norm; gl_Position=uVP*uM*vec4(in_pos,1.); }"""
FLUESSIG_F = KOPF + GEMEINSAM + """
in vec3 vLok,vN; out vec4 aus;
uniform mat4 uM,uMi,uVP,uVPi; uniform vec2 uRes; uniform int uSchritte;
uniform sampler2D uSzene,uTiefe,uProfil; uniform sampler3D uFeld;
uniform float uY0,uY1,uR,uFeldH;       // Innenraum, Höhe des Strömungsfelds
uniform vec3 uOben; uniform vec4 uLagen; // Höhen entlang uOben: Bodensatz, Wasser, Öl, Schaum
uniform float uWelle,uWirbel,uTrueb,uEmulsion,uLeucht,uSiede,uGasNebel,uSicht,uGlitzer;
uniform float uSchwer,uGasO; uniform vec3 uTruebF,uSatzF,uOel,uSchwerF,uSchaumF,uGasF; uniform float uSkal,uSatzGlut;

float profil(float y){ return texture(uProfil,vec2(clamp((y-uY0)/(uY1-uY0),0.,1.),.5)).r; }
float wellen(vec3 p, float r){
  float w=uWelle*.075*(sin(r*4.6-uZeit*17.)*.7+sin(p.x*3.1+uZeit*9.)*.35+sin(p.z*3.7-uZeit*8.)*.35);
  w+=uSiede*.16*(rausch(vec3(p.xz*2.6,uZeit*5.))-.5)*2.;
  float R=uR; w+=-uWirbel*R*.55*(exp(-r*r/(R*R*.10))-.10)+uWirbel*R*.10*(r*r/(R*R)-.5);
  return w; }
float satz(vec3 p){ return uLagen.x+(uLagen.x>uY0*uOben.y+.02?(fbm(vec3(p.xz*1.7,3.))-.45)*.35:0.); }
// 0 Gas, 1 Wasser, 2 Öl, 3 Bodensatz, 4 Schaum, 5 schwere Flüssigkeit unter dem Wasser
int phase(vec3 p, out float R){
  R=profil(p.y); float r=length(p.xz); if(r>R||p.y<uY0||p.y>uY1) return -1;
  float h=dot(p,uOben); if(h<satz(p)) return 3;
  float men=.10*exp(-(R-r)/.11);
  float w=wellen(p,r)+men;
  if(h<uSchwer+(uLagen.z>uSchwer+.01?w*.3:w)) return 5;
  if(h<uLagen.y+(uLagen.z>uLagen.y+.01?w*.3:w)) return 1;
  if(h<uLagen.z+w) return 2;
  if(h<uLagen.w+(uLagen.w>uLagen.z+.02?.12*sin(p.x*3.)*sin(p.z*2.7+1.):-1.)) return 4;
  return 0; }
vec2 zellen(vec3 p){ vec3 i=floor(p),f=fract(p); float a=9.,b=9.; for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)for(int z=-1;z<=1;z++){ vec3 g=vec3(x,y,z);
  vec3 o=vec3(zuf(i+g),zuf(i+g+17.),zuf(i+g+31.)); float d=length(g+o-f); if(d<a){b=a;a=d;} else if(d<b) b=d; } return vec2(a,b); }
vec3 schaum(vec3 p, vec3 n){ vec2 c=zellen(p*vec3(4.2,4.2,4.2)); vec2 e=zellen(p*9.+5.); float k=stufe(.0,.16,c.y-c.x)*.75+stufe(0.,.2,e.y-e.x)*.25;
  float l=.62+.38*max(dot(normalize(mat3(uM)*n),uSonne),0.); return uSchaumF*((.52+.48*k)*l*(.86*uHell+.02)+uLampeF*.03); }
vec3 bodensatz(vec3 p, vec3 n){ vec3 m=normalize(n+(vec3(rausch(p*7.),rausch(p*7.+3.),rausch(p*7.+8.))-.5)*.8); float l=.40+.62*max(dot(normalize(mat3(uM)*m),uSonne),0.);
  float g=uGlitzer*pow(rausch(p*22.+floor(uZeit*3.)*.0),14.)*5.; vec3 e=vec3(0.); if(uSatzGlut>.01){ float k=fbm(p*2.6+vec3(0,-uZeit*.6,uZeit*.3)); e=mix(vec3(1.,.16,.02),vec3(1.,.62,.22),k)*uSatzGlut*(.5+2.6*k*k); }
  return uSatzF*(.80+.35*rausch(p*13.))*l*uHell*.95+g*vec3(1.,.95,.8)*uHell+uLampeF*uSatzF*.05+e; }
void main(){
  vec2 uv=gl_FragCoord.xy/uRes;
  vec3 ro=(uMi*vec4(uAuge,1.)).xyz, d=vLok-ro; float t0=length(d); vec3 rd=d/t0;
  // Ende des Strahls: Hüllzylinder, Boden, Deckel und feste Teile davor
  float a=dot(rd.xz,rd.xz), b=dot(ro.xz,rd.xz), c=dot(ro.xz,ro.xz)-uR*uR*1.001; float D=max(b*b-a*c,0.);
  float t1=a>1e-6?(-b+sqrt(D))/a:1e6; float ty=rd.y>0.?(uY1-ro.y)/rd.y:(rd.y<0.?(uY0-ro.y)/rd.y:1e6); t1=min(t1,ty);
  float z=texture(uTiefe,uv).r; vec4 q=uVPi*vec4(vec3(uv,z)*2.-1.,1.); vec3 rdw=normalize(mat3(uM)*rd); float tS=dot(q.xyz/q.w-uAuge,rdw);
  bool fest=tS<t1; if(fest) t1=tS;
  if(t1<=t0) discard;
  vec3 T=vec3(1.), col=vec3(0.); float weg=0.; bool etwas=false;
  float dt=(t1-t0)/float(uSchritte), R, tv=t0+dt*.02; vec3 nw=normalize(vec3(vLok.x,0.,vLok.z)+vec3(0,.0001,0));
  int alt=phase(ro+rd*tv,R);
  if(alt==3){ col=bodensatz(ro+rd*tv,nw); T=vec3(0.); etwas=true; }
  else if(alt==4){ col=schaum(ro+rd*tv,nw); T=vec3(0.); etwas=true; }
  float jit=zuf(vec3(gl_FragCoord.xy,fract(uZeit)*7.));
  if(!etwas) for(int i=0;i<uSchritte;i++){
    float t=min(t0+(float(i)+.5+.5*jit)*dt,t1); vec3 p=ro+rd*t; int ph=phase(p,R);
    float tg=t; int neu=ph;
    if(ph!=alt&&ph!=-1&&alt!=-1){                          // Grenzfläche genau suchen
      float x=tv,y=t; for(int k=0;k<7;k++){ float m=.5*(x+y); if(phase(ro+rd*m,R)==alt) x=m; else y=m; } tg=y; }
    float s=tg-tv; vec3 pm=ro+rd*(tv+s*.5);
    if(alt==1||alt==2||alt==5){
      weg+=s; vec3 ab; float st=0.;
      if(alt==1){ vec4 f=texture(uFeld,vec3(pm.x/uR*.5+.5,pm.z/uR*.5+.5,(pm.y-uY0)/uFeldH)); ab=f.rgb*2.; st=f.a*uTrueb;
        vec3 lf=exp(-ab*1.1); col+=T*lf*(1.-exp(-(ab.r+ab.g+ab.b)*.33*s))*vec3(.105,.11,.115)*uHell;
        if(uLeucht>.001) col+=T*vec3(.035,.20,1.)*uLeucht*s*(.55+.9*fbm(pm*1.3+vec3(0,-uZeit*.5,uZeit*.2)))*.42; }
      else ab=alt==2?uOel:uSchwerF;
      if(uEmulsion>.01){ st+=uEmulsion*2.2; }
      vec3 tr=exp(-(ab+st)*s); float ss=1.-exp(-st*s); float tief=exp(-max(uLagen.z-dot(pm,uOben),0.)*.05);
      vec3 sf=alt==1&&uEmulsion<.01?uTruebF:mix(uTruebF,vec3(.93,.88,.66),clamp(uEmulsion,0.,1.));
      col+=T*ss*sf*exp(-ab*.35)*(.66*tief*uHell+.02)+T*ss*sf*uLampeF*.02; T*=tr; etwas=true; }
    else if(alt==0&&(uGasNebel>.01||uGasF.b+uGasF.r+uGasF.g>.0001)){
      float n=uGasNebel>.01?uGasNebel*stufe(.35,.75,fbm(pm*.9+vec3(0,-uZeit*.9,0))):0.;
      vec3 ga=vec3(0.); if(uGasF.b+uGasF.r+uGasF.g>.0001){  // farbiges Gas füllt das Gefäß von unten und wallt dabei auf
        float wa=fbm(pm*.62+vec3(uZeit*.12,-uZeit*.75,0.)); float ho=dot(pm,uOben); float d=stufe(uGasO+1.3,uGasO-1.3,ho-(wa-.5)*3.2); d*=.55+.9*wa; ga=uGasF*d;
        float st=(ga.r+ga.g+ga.b)*.16; col+=T*(1.-exp(-st*s))*exp(-uGasF*1.7)*(.62*uHell+.02); }
      vec3 tr=exp(-(ga+n*.35)*s); col+=T*(1.-exp(-n*.35*s))*vec3(.72,.76,.80)*uHell; T*=tr; etwas=true; }
    if(neu!=alt&&neu!=-1&&alt!=-1){
      vec3 g=ro+rd*tg; float e=.05; float r=length(g.xz);
      vec3 n=normalize(uOben-vec3(wellen(g+vec3(e,0,0),length(g.xz+vec2(e,0)))-wellen(g,r),0.,wellen(g+vec3(0,0,e),length(g.xz+vec2(0,e)))-wellen(g,r))/e);
      if(neu==3){ col+=T*bodensatz(g,uOben); T=vec3(0.); etwas=true; break; }
      if(neu==4){ col+=T*schaum(g,uOben); T=vec3(0.); etwas=true; break; }
      if((alt==0)||(neu==0)){ float c1=abs(dot(rd,n)); float F; if(alt==0) F=.02+.98*pow(1.-c1,5.); else { float s2=1.-1.77*(1.-c1*c1); F=s2<=0.?1.:.02+.98*pow(1.-sqrt(s2),5.); }
        vec3 rr=normalize(mat3(uM)*reflect(rd,alt==0?n:-n)); vec3 sp=alt==0?umgebung(rr,.03):umgebung(rr,.25)*exp(-texture(uFeld,vec3(g.x/uR*.5+.5,g.z/uR*.5+.5,.95)).rgb*2.)*.55;
        F=min(F,.85); col+=T*F*sp; T*=1.-F; etwas=true; }
      else if(alt!=neu){ col+=T*.05*vec3(.8,.75,.5)*uHell; T*=.94; }
    }
    alt=ph; tv=t; if(max(T.r,max(T.g,T.b))<.004||t>=t1) break; }
  if(!etwas) discard;
  // Durchblick: gefüllte Gefäße wirken als Linse
  vec3 nv=normalize(vN); vec3 re=normalize(cross(rdw,vec3(0,1,0))), ob=cross(re,rdw); vec2 nn=vec2(dot(nv,re),dot(nv,ob));
  vec2 u2=uv-nn*vec2(uSkal*uRes.y/uRes.x,uSkal*.35)*.50*clamp(weg/(uR*1.1),0.,1.);
  u2=clamp(u2,vec2(.002),vec2(.998)); if(fest||texture(uTiefe,u2).r<gl_FragCoord.z) u2=uv;
  vec3 bg=texture(uSzene,u2).rgb;
  aus=vec4(mix(texture(uSzene,uv).rgb,col+T*bg,uSicht),1.); }"""

# ---------------------------------------------------------------------- Kugeln und Wolken als Scheiben
PUNKT_V = KOPF + """
in vec2 in_eck; in vec4 i_ort; in vec4 i_farbe; in vec4 i_art;    // Ort+Radius, Farbe+Deckung, Art/Alter/Zufall/Streckung
uniform mat4 uVP; uniform vec3 uRechts,uHoch; uniform vec3 uAuge; out vec2 vE; out vec4 vF,vA; out vec3 vM; out float vR;
void main(){ vE=in_eck; vF=i_farbe; vA=i_art; vM=i_ort.xyz; vR=i_ort.w; vec3 h=uHoch*(1.+i_art.w);
  gl_Position=uVP*vec4(i_ort.xyz+(uRechts*in_eck.x+h*in_eck.y)*i_ort.w,1.); }"""
PUNKT_F = KOPF + GEMEINSAM + """
in vec2 vE; in vec4 vF,vA; in vec3 vM; in float vR; out vec4 aus;
uniform vec3 uRechts,uHoch; uniform mat4 uVP; uniform sampler2D uTiefe; uniform vec2 uRes; uniform vec2 uNF; uniform int uGang;
float linear(float z){ return uNF.x*uNF.y/(uNF.y-z*(uNF.y-uNF.x)); }
vec2 zellen(vec3 p){ vec3 i=floor(p),f=fract(p); float a=9.,b=9.; for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)for(int z=-1;z<=1;z++){ vec3 g=vec3(x,y,z);
  vec3 o=vec3(zuf(i+g),zuf(i+g+17.),zuf(i+g+31.)); float d=length(g+o-f); if(d<a){b=a;a=d;} else if(d<b) b=d; } return vec2(a,b); }
void main(){
  float r2=dot(vE,vE); if(r2>1.) discard; float r=sqrt(r2);
  vec3 vor=normalize(cross(uRechts,uHoch)); vec3 n=uRechts*vE.x+uHoch*vE.y+vor*sqrt(1.-r2);
  vec3 v=normalize(uAuge-vM); int art=int(vA.x+.5);
  if(uGang==0){                                            // deckende Kugeln: Pulver, Schaum
    vec3 p=vM+n*vR*.85; vec4 k=uVP*vec4(p,1.); gl_FragDepth=k.z/k.w*.5+.5; vec3 c;
    if(art==4){ vec2 z=zellen(n*3.1+vA.z*50.); vec2 y=zellen(n*7.+vA.z*50.); float e=stufe(0.,.17,z.y-z.x)*.7+stufe(0.,.2,y.y-y.x)*.3;
      float l=.55+.45*max(dot(n,uSonne),0.); float ao=.62+.38*stufe(-.8,.5,n.y); c=vF.rgb*(.55+.45*e)*l*ao*(.92*uHell+.02); }
    else { float l=.40+.65*max(dot(n,uSonne),0.); c=vF.rgb*l*uHell*.95; }
    aus=vec4(c+uLampeF*vF.rgb*.03,1.); return; }
  gl_FragDepth=gl_FragCoord.z;
  float weich=clamp((linear(texture(uTiefe,gl_FragCoord.xy/uRes).r)-linear(gl_FragCoord.z))/max(vR*.8,.05),0.,1.);
  if(art==6){                                              // Gasblase in der Flüssigkeit
    if(weich<=0.) discard;
    float rand=stufe(.55,.95,r)*stufe(1.,.93,r); vec3 h=normalize(uSonne+v); float s=pow(max(dot(n,h),0.),60.)*1.6+pow(max(dot(normalize(n*vec3(-1.,-1.,1.)),h),0.),12.)*.25;
    vec3 c=vF.rgb*(rand*.75+s+.05)*uHell+vF.rgb*uLampeF*.04; float a=clamp(rand*.55+s*.6+.05,0.,.9)*vF.a; aus=vec4(c*vF.a,a*.7); return; }
  if(art==2){                                              // Tropfen
    float F=.04+.9*pow(1.-n.z,3.); vec3 c=vF.rgb*(.25+.45*max(n.y,0.)+.2*stufe(.2,.95,r))*uHell+umgebung(reflect(-v,n),.03)*F*.8; float a=vF.a*(.45+.5*stufe(.3,1.,r)); aus=vec4(c*a*1.2,a); return; }
  if(art==1){ float k=pow(1.-r,2.)*3.+stufe(.35,.0,r)*4.; aus=vec4(vF.rgb*k*(1.-vA.y),0.); return; }   // Funke
  if(art==8){                                              // Schliere: farbloses Gas als feiner, heller Schleier
    vec2 w=vE+.35*(vec2(rausch(vec3(vE*1.3,vA.z*23.+uZeit*.3)),rausch(vec3(vE*1.3+7.,vA.z*23.+uZeit*.3)))-.5); float s1=fbm(vec3(w.x*1.7+vA.z*31.,w.y*1.1-uZeit*.35,vA.z*17.));
    float s=exp(-pow((s1-.5)*16.,2.))*.75+exp(-pow((s1-.40)*22.,2.))*.35;
    float a=vF.a*s*(1.-stufe(.25,1.,r))*(1.-stufe(.35,1.,vA.y))*stufe(0.,.15,vA.y)*weich; aus=vec4(vF.rgb*a*(.9*uHell+.1),a*.5); return; }
  float n1=fbm(vec3(vE*1.5+vA.z*40.,uZeit*.35+vA.z*9.)); float d=stufe(1.,.15,r+(n1-.45)*.9);          // Dampf, Rauch
  float a=vF.a*d*(1.-stufe(.45,1.,vA.y))*stufe(0.,.12,vA.y)*weich; vec3 c=vF.rgb*(.62+.25*n1)*(.95*uHell+.01)+uLampeF*.03;
  aus=vec4(c*a,a); }"""

# ---------------------------------------------------------------------- Flamme
FLAMME_V = GLAS_V
FLAMME_F = KOPF + GEMEINSAM + """
in vec3 wPos,wN,lPos; out vec4 aus; uniform mat4 uMi; uniform vec4 uFl; // Höhe, Luft, Deckel, Stärke
uniform vec4 uFaerb; uniform float uKern; uniform sampler2D uTiefe; uniform mat4 uVPi; uniform vec2 uRes;   // uKern: Brenner mit Innenkegel, 0 = freie Flamme
void main(){
  vec3 ro=(uMi*vec4(uAuge,1.)).xyz, rd=normalize(lPos-ro); float t0=length(lPos-ro);
  float a=dot(rd.xz,rd.xz), b=dot(ro.xz,rd.xz), c=dot(ro.xz,ro.xz)-(uFl.z>0.?26.:3.6); float D=b*b-a*c; if(D<0.) discard;
  t0=max(t0,(-b-sqrt(D))/a); float t1=min((-b+sqrt(D))/a,t0+14.);
  vec2 uv=gl_FragCoord.xy/uRes; vec4 q=uVPi*vec4(vec3(uv,texture(uTiefe,uv).r)*2.-1.,1.); float ts=length(q.xyz/q.w-uAuge); t1=min(t1,ts/ length(mat3(inverse(uMi))*rd));
  if(t1<=t0) discard;
  float H=uFl.x, l=uFl.y; vec3 col=vec3(0.); const int N=44; float dt=(t1-t0)/float(N), jit=zuf(vec3(gl_FragCoord.xy,fract(uZeit)*9.));
  for(int i=0;i<N;i++){ vec3 p=ro+rd*(t0+(float(i)+jit)*dt); if(p.y<0.) continue; float y=p.y/H;
    float auf=uFl.z>0.?stufe(uFl.z-2.4,uFl.z-.1,p.y):0.; if(uFl.z>0.&&p.y>uFl.z) continue;
    float s=1.+auf*3.6; vec3 f=vec3(p.xz*1.1,p.y*.55-uZeit*(5.+4.*l)); float u=mix(.55,.16,l); vec2 w=(vec2(rausch(f),rausch(f+19.))-.5)*u*stufe(0.,3.,p.y)*2.;
    float r=length(p.xz/s+w*.6)*1.; float w1=uZeit*1.; if(y>.995) continue;
    float hy=clamp(y,0.,1.);
    float Ra=.74*(1.+.55*hy)*pow(max(1.-hy,0.),.55)*(1.+.12*auf);          // äußerer Kegel
    float schale=exp(-pow((r-Ra*.86)/(.13+.10*hy),2.)); float fuell=stufe(Ra,Ra*.4,r);
    float hi=H*.42; float Ri=.66*max(1.-p.y/hi,0.); float kern=p.y<hi*1.03?exp(-pow((r-Ri)/.085,2.)):0.;
    vec3 blau=vec3(.10,.22,1.)*schale*.42*(1.-.5*hy)+vec3(.10,.16,.6)*fuell*.10+vec3(.15,.75,1.)*kern*1.9*(1.-auf)*uKern;
    float gelbR=stufe(Ra*1.12,Ra*.25,r+.25*(rausch(f*1.6)-.5)); vec3 gelb=mix(vec3(1.,.42,.06),vec3(1.,.80,.36),gelbR)*gelbR*1.7*stufe(-.05,.35,y)*(1.-stufe(.75,1.1,y+.3*(rausch(f*2.)-.5)));
    gelb+=vec3(.05,.12,.8)*fuell*stufe(.22,0.,y)*.5;
    vec3 e=mix(gelb,blau,stufe(.25,.75,l));
    if(uFaerb.a>.01){ float g=stufe(2.6*uKern-.01,4.2*uKern+.8*(1.-uKern),p.y)*stufe(Ra*1.05,Ra*.2,r); float u=1.-uKern; e=mix(e,vec3(0.),g*mix(.4,.90,u)*uFaerb.a)+mix(uFaerb.rgb,uFaerb.rgb*uFaerb.rgb,u)*g*mix(2.3,1.35,u)*uFaerb.a; }
    e*=mix(stufe(1.,.62,y),1.,uKern);
    col+=e*dt; }
  aus=vec4(col*uFl.w*.95,0.); }"""

# ---------------------------------------------------------------------- Bilder (Skalen, Etiketten, Anzeigen)
BILD_V = KOPF + """
in vec3 in_pos; in vec3 in_norm; in vec2 in_uv; uniform mat4 uM,uVP; out vec3 wPos,wN; out vec2 vU;
void main(){ vec4 p=uM*vec4(in_pos,1.); wPos=p.xyz; wN=mat3(uM)*in_norm; vU=in_uv; gl_Position=uVP*p; }"""
BILD_F = KOPF + """
in vec3 wPos,wN; in vec2 vU; out vec4 aus; uniform sampler2D uBild; uniform vec3 uAuge; uniform float uHell,uSicht; uniform int uArt;
void main(){ vec4 t=texture(uBild,vU); if(uArt==1){ aus=vec4(t.rgb*1.15,1.)*uSicht; return; }
  float nv=dot(normalize(wN),normalize(uAuge-wPos)); float a=t.a*(nv>0.?1.:(uArt==2?0.:.35))*uSicht; vec3 l=t.rgb*(uArt==2?(.35+.6*max(nv,0.)):.92)*(uHell*.95+.03); aus=vec4(l*a,a); }"""

# ---------------------------------------------------------------------- Nachbearbeitung
VOLL_V = KOPF + "in vec2 in_eck; out vec2 uv; void main(){ uv=in_eck*.5+.5; gl_Position=vec4(in_eck,0.,1.); }"
GLUT_F = KOPF + """
in vec2 uv; out vec4 aus; uniform sampler2D uBild; uniform vec2 uSchritt; uniform float uSchwelle;
void main(){ vec3 s=vec3(0.); float g[5]=float[5](.227,.194,.121,.054,.016);
  for(int i=-4;i<=4;i++){ vec3 c=min(texture(uBild,uv+uSchritt*float(i)).rgb,vec3(12.)); if(uSchwelle>0.){ float h=max(c.r,max(c.g,c.b)); c*=max(h-uSchwelle,0.)/max(h,.001); } s+=c*g[abs(i)]; }
  aus=vec4(s,1.); }"""
ENDE_F = KOPF + """
in vec2 uv; out vec4 aus; uniform sampler2D uBild,uGlut1,uGlut2; uniform float uBlitz; uniform int uFrei; uniform vec2 uRes;
vec3 ton(vec3 x){ x*=.92; vec3 a=x*(2.51*x+.03), b=x*(2.43*x+.59)+.14; return clamp(a/b,0.,1.); }
void main(){ vec4 t=texture(uBild,uv); vec3 c=t.rgb+texture(uGlut1,uv).rgb*.55+texture(uGlut2,uv).rgb*.65; c+=uBlitz*vec3(1.,.98,.95)*.35;
  c=pow(ton(c),vec3(1./2.2)); c=mix(c,c*c*(3.-2.*c),.55); vec2 q=uv-.5; if(uFrei==0) c*=1.-dot(q,q)*.60;
  c+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5)/255.;
  float al=clamp(max(t.a,max(c.r,max(c.g,c.b))*1.1),0.,1.); aus=uFrei==1?vec4(c,al):vec4(c,1.); }"""
