// La pared de gotelé: un relieve que se calcula una vez y se ilumina en cada cuadro.
const VERTICE = `#version 300 es
in vec2 a;void main(){gl_Position=vec4(a,0.,1.);}`;
const LADO = 1056;      // el relieve se repite cada 1056 px, en las dos direcciones

const RELIEVE = `#version 300 es
precision highp float;out vec4 o;
vec2 az(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.xx+p.yx)*p.xy);}
float capa(vec2 p,float n,float s){vec2 i=floor(p),f=fract(p);float h=0.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y),r=az(mod(i+g,n)+s);if(fract(r.x*7.7+r.y*3.1)<.28)continue;
 vec2 q=g+.15+.7*r-f;float a=r.x*6.28;q=mat2(cos(a),-sin(a),sin(a),cos(a))*q;q.x*=.6+.4*r.y;float R=.13+.40*r.y*r.x+.09*r.y,d=1.-dot(q,q)/(R*R);h=max(h,d>0.?sqrt(d)*R:0.);}return h;}
float alto(vec2 p){return max(capa(p/44.,24.,0.)*30.,capa(p/22.,48.,3.)*11.);}
void main(){vec2 p=gl_FragCoord.xy;float h=alto(p);o=vec4((alto(p+vec2(1.2,0.))-h)/1.2,(alto(p+vec2(0.,1.2))-h)/1.2,h,1.);}`;

const PARED = `#version 300 es
precision highp float;out vec4 o;uniform sampler2D G;
uniform vec2 R,Dv,L;uniform float T,D,S,Rad,Y0,W,Ni,Luz,Go;uniform vec2 K[8];uniform float O[64];
float az1(float n){return fract(sin(n*127.1)*43758.5453);}
float camino(float y){float x=K[0].y;for(int i=1;i<8;i++)x=mix(x,K[i].y,smoothstep(K[i-1].x,K[i].x,y));return x;}
vec3 amb(vec3 r){float y=r.y*.5+.5;vec3 c=mix(vec3(.05,.20,.23),vec3(.45,.70,.20),smoothstep(0.,.36,y));c=mix(c,vec3(.03,.10,.12),smoothstep(.36,.47,y));c=mix(c,vec3(.93,.99,1.),smoothstep(.49,.56,y));c=mix(c,vec3(.36,.66,.76),smoothstep(.6,.97,y));return c+smoothstep(.93,.99,dot(r,normalize(vec3(-.45,.62,.64))));}
float ola(float x){float f=clamp(x,0.,1.)*63.;int i=int(f);return mix(O[i],O[min(i+1,63)],fract(f))+sin(x*7.+T*1.1)*9.+sin(x*15.-T*1.7)*4.;}
// gotas que resbalan: una por columna, con su rastro
vec4 corre(vec2 p,float an,float s){float c=floor(p.x/an),r=az1(c+s),al=620.+r*500.,v=T*(26.+60.*az1(c+s+9.))+r*900.;float y=p.y-v,n=floor(y/al);y=y-n*al;float q=az1(c*7.+n+s);if(q>.62)return vec4(0.);
 float x=(fract(p.x/an)-.5)*an-(q-.3)*an*.7-sin((p.y+n*70.)*.018+r*9.)*5.,ce=al*.8,rad=5.+q*9.;vec2 d=vec2(x,(y-ce)*(y<ce?.72:1.));float k=1.-dot(d,d)/(rad*rad);
 if(k>0.)return vec4(d/rad*vec2(1.,1.),1.,1.);float ra=rad*.52*smoothstep(ce-al*.7,ce,y)*step(y,ce);return ra>1.&&abs(x)<ra?vec4(x/ra*.55,0.,.0,smoothstep(ra,ra-2.,abs(x))):vec4(0.);}
void main(){
 vec2 s=vec2(gl_FragCoord.x,R.y*D-gl_FragCoord.y)/D;float sup=Ni-ola(s.x/R.x),hondo=s.y-sup,bajo=smoothstep(-1.,1.,hondo);vec2 q=s;
 if(hondo>0.)q+=vec2(sin(s.y*.03+T*1.6),cos(s.x*.026-T*1.3))*min(7.,hondo*.08);
 vec2 P=vec2(q.x,q.y+S);vec4 g=texture(G,P/${LADO}.);vec2 n2=vec2(g.x,g.y);float h=g.z;
 float yd=S+Dv.y,t=clamp(P.y,min(Y0,yd),yd),cx=mix(Dv.x,camino(t)*R.x,smoothstep(0.,160.,yd-t));vec2 e=P-vec2(cx,t);e.y*=1.32;
 float bor=length(e)+sin(P.x*.021+T*.4)*24.+sin(P.y*.027-T*.3)*24.+h*5.,mj=1.-smoothstep(-44.,44.,bor-Rad-(yd-t)*.30-W);
 vec4 c1=corre(P,64.,0.),c2=corre(P+vec2(31.,300.),103.,40.);vec4 co=c2.w>0.?c2:c1;co.w*=Go*smoothstep(.75,1.,mj);if(co.w>0.){n2=mix(n2,co.z>.5?-co.xy*0.:co.xy*1.6,co.w);h=mix(h,co.z*9.,co.w);}
 vec3 l=vec3(L.x-s.x,L.y-s.y,150.);float dl=length(l);l/=dl;vec3 n=normalize(vec3(-n2*.62,1.));float dif=max(dot(n,l),0.),luz=1.25/(1.+dl*dl/330000.);
 float som=clamp((texture(G,(P+l.xy*13.)/${LADO}.).z-g.z-1.)*.1,0.,1.);
 vec3 seco=vec3(.985,.965,.925)*(.63*Luz+.02+.5*dif*luz*(1.-som*.6)*(.08+.92*Luz))-vec3(0.,.012,.03)*som*Luz;
 vec2 nb=co.z>.5&&co.w>0.?co.xy:-n2*1.7;vec3 nm=co.z>.5&&co.w>0.?vec3(nb,sqrt(max(.02,1.-dot(nb,nb)))):normalize(vec3(nb,1.));nm.y=-nm.y;
 vec3 cr=amb(reflect(vec3((s-R*.5)/R.y*vec2(-.5,.5),-1.),nm));float gota=smoothstep(.6,3.,h);
 vec3 lim=mix(vec3(.42,.70,0.),vec3(.80,1.,.16),.5+.5*sin(P.x*.012+P.y*.017+T*.7+n2.x));lim+=.35*pow(max(dot(nm,normalize(vec3(l.x,-l.y,l.z+1.))),0.),40.);
 vec3 moj=mix(lim*(.75+.3*dif*Luz),cr*(.5+.35*Luz+.3*luz*(.2+.8*Luz)),gota);
 float filo=smoothstep(.02,.5,mj)*(1.-smoothstep(.5,.98,mj));vec3 col=mix(seco,moj,mj)+vec3(.55,.75,.05)*filo*(.35+.5*(1.-Luz));
 col+=vec3(.50,.72,.04)*(1.-Luz)*(1.-mj)*exp(-max(0.,bor-Rad-(yd-t)*.30-W)/170.)*(.35+.4*dif);
 if(bajo>0.){float pf=clamp(hondo/R.y,0.,1.6)+max(0.,-Ni)/R.y*.42;vec3 ag=mix(vec3(.74,.96,.12),vec3(.34,.68,.09),smoothstep(0.,.32,pf));ag=mix(ag,vec3(.07,.42,.31),smoothstep(.25,.8,pf));ag=mix(ag,vec3(.01,.20,.22),smoothstep(.75,1.7,pf));
  vec2 c=q*.011;float ca=0.;for(int i=0;i<3;i++){float k=float(i);c+=vec2(sin(c.y*1.7+T*.5+k*2.1),cos(c.x*1.5-T*.43+k))*.62;ca+=pow(1.-abs(sin(c.x+c.y*.7)),9.);}
  float ry=pow(max(0.,sin((s.x+hondo*.34)*.0062+sin(T*.2)*1.4)*.5+.5),6.)*exp(-pf*1.5);vec3 a=ag*(.80+.26*dot(col,vec3(.33)))+vec3(.75,.95,.35)*(ca*.12*exp(-pf*1.1)+ry*.20);a*=.55+.45*Luz;a=mix(a,vec3(.98,1.,.84),exp(-hondo*hondo/5.)*.9);col=mix(col,a,bajo);}
 else col*=1.-.22*exp(hondo/26.);
 o=vec4(col,1.);}`;

export function pared(lienzo) {
  const g = lienzo.getContext('webgl2', {alpha: false, antialias: false, powerPreference: 'high-performance'}); if (!g) return null;
  const compila = f => { const p = g.createProgram(); for (const [t, s] of [[g.VERTEX_SHADER, VERTICE], [g.FRAGMENT_SHADER, f]]) { const q = g.createShader(t); g.shaderSource(q, s); g.compileShader(q); if (!g.getShaderParameter(q, g.COMPILE_STATUS)) console.error(g.getShaderInfoLog(q)); g.attachShader(p, q); } g.bindAttribLocation(p, 0, 'a'); g.linkProgram(p); return p; };
  let p, u, d = 1, nitidez = 1;
  function empieza() {
    const flota = g.getExtension('EXT_color_buffer_float') || g.getExtension('EXT_color_buffer_half_float'); if (!flota) return false;
    g.bindVertexArray(g.createVertexArray()); g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
    const t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t); g.texStorage2D(g.TEXTURE_2D, 1, g.RGBA16F, LADO, LADO);
    for (const [k, v] of [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.REPEAT], [g.TEXTURE_WRAP_T, g.REPEAT]]) g.texParameteri(g.TEXTURE_2D, k, v);
    const f = g.createFramebuffer(); g.bindFramebuffer(g.FRAMEBUFFER, f); g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, t, 0); if (g.checkFramebufferStatus(g.FRAMEBUFFER) !== g.FRAMEBUFFER_COMPLETE) return false;
    g.viewport(0, 0, LADO, LADO); g.useProgram(compila(RELIEVE)); g.drawArrays(g.TRIANGLES, 0, 3); g.bindFramebuffer(g.FRAMEBUFFER, null);
    p = compila(PARED); g.useProgram(p); u = {}; for (let i = 0; i < g.getProgramParameter(p, g.ACTIVE_UNIFORMS); i++) { const n = g.getActiveUniform(p, i).name; u[n.replace('[0]', '')] = g.getUniformLocation(p, n); } mide(); return true;
  }
  function mide() { d = Math.min(devicePixelRatio || 1, 1.25, 2200 / innerWidth) * nitidez; lienzo.width = Math.round(innerWidth * d); lienzo.height = Math.round(innerHeight * d); }
  if (!empieza()) return null;
  lienzo.addEventListener('webglcontextlost', e => { e.preventDefault(); p = null; }); lienzo.addEventListener('webglcontextrestored', empieza);
  return {mide, afloja() { if (nitidez > .55) { nitidez *= .82; mide(); } }, pinta(v) {
    if (!p) return; g.viewport(0, 0, lienzo.width, lienzo.height); g.uniform2f(u.R, innerWidth, innerHeight); g.uniform1f(u.D, d); g.uniform1f(u.T, v.t % 3600);
    g.uniform2f(u.Dv, v.x, v.y); g.uniform2f(u.L, v.lx, v.ly); g.uniform2fv(u.K, v.camino); g.uniform1fv(u.O, v.olas); for (const k of ['S', 'Rad', 'Y0', 'W', 'Ni', 'Luz', 'Go']) g.uniform1f(u[k], v[k]); g.drawArrays(g.TRIANGLES, 0, 3);
  }};
}
