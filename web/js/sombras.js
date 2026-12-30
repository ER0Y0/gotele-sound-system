// Los sombreadores del líquido. Todo se mide en píxeles del lienzo de 2400x1500, con la y hacia abajo.
const COMUN = `#version 300 es
precision highp float;
in vec2 p; out vec4 o;
uniform float uT, uPx, uLuz, uFila;
uniform sampler2D uOlas, uMapa;
const float TAU = 6.2831853;
const vec3 LIMA = vec3(0.730,0.950,0.050), TURQ = vec3(.16,.24,.26), AZUL = vec3(0.696,0.794,0.814), HONDO = vec3(.90,.95,.955), HIELO = vec3(.90,.98,1.), CORAL = vec3(1.,.36,.27);
float ola(float x){ return texture(uOlas, vec2(clamp(x,.006,.994), (uFila+.5)/12.)).r; }
float dist(vec2 q){ return (texture(uMapa, q/vec2(2400.,1500.)).r*255.-128.)/127.*32.; }
float azar(vec2 q){ return fract(sin(dot(q, vec2(41.3,289.1)))*43758.5453); }
float caustica(vec2 q, float t){
  vec2 a = mod(q*TAU, TAU)-250., i = a; float c = 1.;
  for (int n=0; n<4; n++){ float k = t*(1.-3.5/float(n+1)); i = a+vec2(cos(k-i.x)+sin(k+i.y), sin(k-i.y)+cos(k+i.x)); c += 1./length(vec2(a.x/(sin(i.x+k)/.005), a.y/(cos(i.y+k)/.005))); }
  return pow(abs(1.17-pow(c/4., 1.4)), 8.);
}
`;
export const VERTICE = `#version 300 es
uniform vec4 uCaja; out vec2 p;
void main(){ vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1); p = mix(uCaja.xy, uCaja.zw, q); gl_Position = vec4(p/vec2(1200.,-750.)+vec2(-1.,1.), 0., 1.); }`;

/* ---------- la lente grande: portada sumergida, burbujas que son botones y aro de avance ---------- */
export const LENTE = COMUN + `
uniform vec2 uC, uAspecto, uFoco;
uniform float uR, uNivel, uInc, uHay, uMez, uGris, uPulso, uAro, uAroV, uAroH, uAroP, uAroR, uClaro;
uniform sampler2D uArte, uArte2;
uniform vec4 uOndas[6], uB[32], uE[32]; uniform int uN;
vec3 toma(sampler2D s, vec2 w, float asp){ vec2 e = asp>1. ? vec2(1./asp,1.) : vec2(1.,asp); return texture(s, .5+w/(2.02*uR)*e).rgb; }
vec3 arte(vec2 w){
  float f = smoothstep(-.12,.12, uMez*1.5-.25-(1.-(w.y/uR*.5+.5))-.05*sin(w.x*.03+uT*3.));      // la portada nueva sube desde el fondo
  return mix(toma(uArte, w, uAspecto.x), toma(uArte2, w, uAspecto.y), f);
}
void main(){
  vec2 q = p-uC; float r = length(q), R = uR; if (r>R+40.) discard;
  vec2 w = q; vec3 suma = vec3(0.); vec4 tapa = vec4(0.); float osc = 0.;
  for (int i=0; i<uN; i++){
    vec4 b = uB[i], e = uE[i]; vec2 d = q-b.xy; if (max(abs(d.x),abs(d.y))>b.z*1.5) continue;
    float g = atan(d.y,d.x), Rb = b.z*(1.+.035*e.w*sin(g*2.+uT*17.)+.02*e.w*sin(g*3.-uT*11.));
    d *= vec2(1.-.06*e.y, 1.+.08*e.y); float m = length(d)/Rb, fino = 2.4*uPx/Rb;
    float a = 1.-smoothstep(1.-fino, 1., m); vec2 n = d/Rb; float z = sqrt(max(0.,1.-m*m));
    if (b.w<.5){                                    // botón: una gota de cristal que aumenta lo que hay detrás
      suma += mix(TURQ,LIMA,e.z)*exp(-max(0.,m-1.)*b.z/7.)*(1.-a)*(.16*e.x+.34*e.z)*step(1.,m);
      if (a<=0.) continue;
      w = mix(w, b.xy+d*(1.-.46*z), a);
      float brillo = (1.-smoothstep(.95,1., length((n-vec2(0.,-.40))/vec2(.72,.47))))*mix(.46,.05, smoothstep(-.88,.02,n.y));
      float filo = pow(1.-z,2.2), luna = smoothstep(.55,.98,m)*smoothstep(.15,.95,n.y);
      osc = max(osc, a*(.50+.22*e.y-.10*e.x));
      suma += a*(HIELO*(brillo*(1.-.55*e.y)*(.85+.45*e.x)+filo*(.42+.3*e.x)*(.45+.55*smoothstep(.4,-1.,n.y))) + mix(TURQ,LIMA,max(e.z,0.))*luna*(.55+.5*e.x+.75*e.z));
      suma += a*LIMA*e.z*(.16+.22*uPulso)*(1.-m*.6);
      suma += a*HIELO*e.x*.10;
    } else if (b.w<1.5){                            // burbuja de aire
      if (a<=0.) continue;
      w = mix(w, b.xy-d*.9, a*.9);
      suma += a*HIELO*(pow(1.-z,2.)*.55+.9*smoothstep(.26,.10,length(n-vec2(-.34,-.40)))+.35*smoothstep(.5,.95,m)*smoothstep(.2,.9,n.y));
    } else {                                        // salpicadura lima
      vec3 c = LIMA*(.55+.5*z)+HIELO*.9*smoothstep(.35,.1,length(n-vec2(-.3,-.38))); tapa = mix(tapa, vec4(c,1.), a);
    }
  }
  for (int i=0; i<6; i++){                          // ondas que salen de donde se pulsa
    vec4 k = uOndas[i]; if (k.w<=0.) continue; vec2 d = q-k.xy; float l = length(d)+.001, s = l-k.z*430., v = exp(-s*s/900.)*k.w*exp(-k.z*2.6);
    w += d/l*sin(s*.16)*v*9.; suma += HIELO*max(0.,cos(s*.16))*v*.20;
  }
  float x01 = w.x/R*.5+.5, borde = R-r, men = 13.*exp(-max(0., sqrt(max(0.,R*R-uNivel*uNivel))-abs(w.x))/13.)*step(abs(uNivel),R);
  float o1 = ola(x01), h = uNivel+uInc*w.x-o1-men, h2 = uNivel+uInc*.85*w.x-ola(1.-x01)*.55-13.*sqrt(max(0.,1.-uNivel*uNivel/(R*R)))-men*.5;
  float s = w.y-h, cur = (ola(x01+.012)-ola(x01-.012))*.5;
  float esf = r/R, lupa = 1.-.13*(1.-esf*esf); vec2 u = w*lupa*(1.-.014*uPulso);
  vec3 aire = vec3(0.); float aa = 0.;
  if (s<30.){
    float ab = pow(esf,5.)*.022;
    vec3 c = vec3(arte(u*(1.+ab)).r, arte(u).g, arte(u*(1.-ab)).b);
    float g = dot(c, vec3(0.300,0.590,0.110)); c = mix(c, vec3(0.814,0.874,0.886)+vec3(0.681,0.777,0.796)*g, uGris);
    aire = c*(.80+.24*uPulso)*mix(.45,1.,uLuz); aa = uHay;
    aire += HIELO*.05*(1.-smoothstep(0.,R*1.1,length(q-vec2(-120.,-210.))));
  }
  float hondo = max(0.,s), ca = caustica(vec2(w.x,w.y*1.25-s*.3)/420.+vec2(0.,uT*.012), uT*.55);
  vec2 v = u+vec2(cur*5.*exp(-hondo/90.)+(ca-.25)*7., -hondo*.10);
  vec3 ag = arte(v*.94), base = mix(vec3(0.686,0.787,0.807), vec3(0.778,0.850,0.864), smoothstep(0.,250.,hondo));
  base = mix(vec3(0.702,0.798,0.817), base, smoothstep(0.,70.,hondo));
  vec3 agua = mix(base, mix(vec3(dot(ag,vec3(.33))),ag,.35)*vec3(0.293,0.447,0.478)*.70+base*.40, uHay*(1.-.55*smoothstep(20.,260.,hondo)));
  float techo = dot(agua,vec3(.3,.59,.11)); agua += max(0.,mix(.60,.76,smoothstep(8.,60.,hondo))-techo);
  agua += TURQ*ca*(.20*exp(-hondo/60.)+.10*smoothstep(R*.55,R,r)*smoothstep(0.,40.,hondo));
  agua += LIMA*(.95*exp(-hondo/9.)+.36*exp(-hondo/34.))*(.75+.6*uPulso);
  float reloj = exp(-(q.x*q.x)/9500.-(q.y-300.)*(q.y-300.)/1500.);
  agua += TURQ*.62*smoothstep(R*.80,R*1.0,r)*smoothstep(R*.35,R,q.y)*(1.-.85*reloj); agua *= 1.-.42*reloj;
  agua *= mix(.30,1.,uLuz);
  float sup = smoothstep(-uPx,uPx,s), banda = smoothstep(-uPx,uPx,w.y-h2)*(1.-sup)*step(abs(uNivel),R*.995);
  vec3 col = mix(aire, agua, sup); float al = mix(aa, .97, sup);
  vec3 lam = mix(vec3(0.720,0.810,0.828), LIMA*1.02, smoothstep(0.,1.,(w.y-h2)/max(1.,h-h2))); lam += HIELO*.26*pow(.5+.5*sin(w.x*.017+cur*1.5+uT*.4),3.)*smoothstep(0.,.9,(w.y-h2)/max(1.,h-h2));
  lam *= (.84+.45*uPulso+.25*smoothstep(-1.,1.,cur)); col = mix(col, lam, banda*.93); al = max(al, banda*.95);
  float linea = smoothstep(3.2,0.,abs(s+.5))*step(abs(uNivel),R*.995); col += (LIMA*.6+HIELO*.45)*linea*(.55+.4*uPulso); al = max(al, linea);
  col = mix(col, col*.30+HONDO*.66, osc*.8); al = max(al, osc*.9);
  col += suma; al = max(al, clamp(max(suma.r,max(suma.g,suma.b)),0.,1.));
  col = mix(col, tapa.rgb, tapa.a); al = max(al, tapa.a);
  col *= 1.-.62*pow(smoothstep(R*.74,R,r),2.2)*(1.-.75*smoothstep(R*.3,R,q.y)*sup);                                       // el cristal se oscurece hacia el borde
  float den = smoothstep(R+uPx,R-uPx,r); al *= den;
  col += HIELO*uFoco.y*.05*den;
  vec4 f = vec4(clamp(col,0.,1.3)*al, al);
  // ---- aro de avance, dentro de la junta negra ----
  float an = mix(6.2,9.,uAroH), rr = abs(r-uAroR), ang = fract(atan(q.x,-q.y)/TAU), arco = TAU*uAroR;
  float ran = (1.-smoothstep(an-uPx,an+uPx,rr)); float bulto = sqrt(max(0.,1.-rr*rr/(an*an)));
  vec3 cr = mix(vec3(0.866,0.909,0.918), vec3(0.793,0.860,0.873), pow(1.-bulto,2.)); 
  float llen = smoothstep(-uPx,uPx,(uAro-ang)*arco+an*(bulto-1.))*step(.0005,uAro)*uAroV;
  float cabo = (ang>.5 ? ang-1. : ang)*arco; llen = max(llen, step(.5,ang)*smoothstep(-uPx,uPx,cabo+an*bulto)*step(.0005,uAro)*uAroV);
  float prev = uAroH*uAroV*step(min(uAro,uAroP),ang)*step(ang,max(uAro,uAroP));
  vec3 lm = LIMA*(.42+.62*bulto)+HIELO*.55*smoothstep(.45,.95,bulto)*smoothstep(0.,-2.5,r-uAroR+1.)*.8; lm *= .86+.14*sin(ang*150.-uT*5.)+.35*uPulso*smoothstep(.12,0.,uAro-ang);
  cr = mix(cr, HIELO*(.34+.3*bulto), prev*.8); cr = mix(cr, lm, llen);
  float al2 = ran*(.35+.6*uAroV)*mix(.4,1.,uLuz); f = f*(1.-al2)+vec4(cr*al2, al2);
  float halo = llen*(1.-ran)*exp(-max(0.,rr-an)/8.)*(.40+.35*uPulso)*uLuz; f += vec4(LIMA*halo, halo*.35);
  o = f;
}`;

/* ---------- recipientes pequeños: ampollas, gotas sueltas y volumen ---------- */
export const VASO = COMUN + `
uniform vec4 uVaso, uOndas[3], uB[14]; uniform vec2 uFoco, uLetra;
uniform float uNivel, uInc, uVivo, uSel, uHov, uHun; uniform vec3 uCa, uCb; uniform int uN;
const vec3 HUMO = vec3(0.207,0.253,0.239);
void main(){
  float d = dist(p); if (d>1.5) discard; float den = 1.-smoothstep(-uPx,uPx,d), dn = -d;
  vec2 w = p; vec3 suma = vec3(0.);
  for (int i=0; i<uN; i++){ vec2 e = p-uB[i].xy; float R = uB[i].z, m = length(e)/R; if (m>=1.) continue; float a = 1.-smoothstep(1.-2.4*uPx/R,1.,m), z = sqrt(1.-m*m); vec2 n = e/R;
    w = mix(w, uB[i].xy-e*.8, a); suma += a*mix(HIELO,LIMA,.35*uVivo)*(pow(1.-z,2.)*.5+.8*smoothstep(.34,.1,length(n-vec2(-.34,-.4)))); }
  for (int i=0; i<3; i++){ vec4 k = uOndas[i]; if (k.w<=0.) continue; vec2 e = p-k.xy; float l = length(e)+.001, s = l-k.z*340., v = exp(-s*s/420.)*k.w*exp(-k.z*3.2); w += e/l*sin(s*.22)*v*6.; suma += HIELO*max(0.,cos(s*.22))*v*.34; }
  float cx = (uVaso.x+uVaso.z)*.5, x01 = (w.x-uVaso.x)/(uVaso.z-uVaso.x), alto = uVaso.w-uVaso.y, men = 6.*exp(-dn/6.);
  float h = uNivel+uInc*(w.x-cx)-ola(x01)-men, h2 = uNivel+uInc*.85*(w.x-cx)-ola(1.-x01)*.5-5.-men*.4, s = w.y-h, hondo = max(0.,s);
  float hay = step(uNivel, uVaso.w-1.), lleno = step(uNivel, uVaso.y+.5);
  float gor = smoothstep(0.,alto*.42,dn), ca = caustica(w/vec2(330.,250.)+vec2(uT*.01,0.), uT*.5);
  float tras = 1.-.86*smoothstep(uLetra.x-34.,uLetra.x-4.,p.x)*(1.-smoothstep(uLetra.y+4.,uLetra.y+34.,p.x))*step(1.,uLetra.y);      // la superficie se apaga por detrás del texto, para no tacharlo
  vec3 c = mix(uCa, uCb, smoothstep(0.,alto*.85,hondo)); c = mix(c*.42, c, gor);
  c += HUMO*(ca*.10+.42*exp(-abs(dn-6.)/4.5)*smoothstep(uVaso.y+alto*.55,uVaso.w,p.y));
  c *= 1.+.16*uSel+.22*uHov; c += uCa*.07*uSel;
  c += mix(HUMO*.55,LIMA,uVivo)*(exp(-hondo/7.)*.7*tras+exp(-hondo/22.)*.25*uVivo*mix(.6,1.,tras))*(1.-lleno);
  float sup = smoothstep(-uPx,uPx,s)*hay, banda = smoothstep(-uPx,uPx,w.y-h2)*(1.-sup)*hay*(1.-lleno)*tras;
  vec3 col = c; float al = sup*.95;
  vec3 lam = mix(mix(uCa,HUMO,.5),LIMA,uVivo*.9)*(.7+.3*smoothstep(-.6,1.,sin(w.x*.05+uT*.7))); col = mix(col, lam, banda); al = max(al, banda*.92);
  float linea = smoothstep(2.2,0.,abs(s))*hay*(1.-lleno)*tras; col += mix(HIELO*.5,LIMA*.5+HIELO*.4,uVivo)*linea; al = max(al, linea*.9);
  float foco = exp(-dot(p-uFoco,p-uFoco)/5200.)*uHov; col += mix(HIELO,HUMO,.5)*foco*.22; al = max(al, foco*.22);
  col += mix(HUMO,HIELO,.45)*uSel*.85*exp(-dn/4.); al = max(al, uSel*.8*exp(-dn/4.));
  col += HIELO*.34*smoothstep(3.,0.,abs(dn-13.))*smoothstep(uVaso.y+alto*.36,uVaso.y,p.y)*smoothstep(0.,60.,w.x-uVaso.x-90.)*smoothstep(0.,60.,uVaso.z-60.-w.x)*al;
  col *= (1.-.40*uHun)*mix(.35,1.,uLuz); col += suma*max(sup,.35); al = max(al, clamp(max(suma.r,suma.g)*.7,0.,1.));
  al *= den; o = vec4(clamp(col,0.,1.2)*al, al);
}`;

/* ---------- la lente de canciones: agua honda ---------- */
export const HONDURA = COMUN + `
uniform vec4 uVaso, uOndas[3]; uniform vec2 uFoco; uniform float uNivel, uInc, uHov, uPulso, uMal;
void main(){
  float d = dist(p); if (d>1.5) discard; float den = 1.-smoothstep(-uPx,uPx,d), dn = -d; vec2 c0 = (uVaso.xy+uVaso.zw)*.5, w = p; vec3 suma = vec3(0.);
  for (int i=0; i<3; i++){ vec4 k = uOndas[i]; if (k.w<=0.) continue; vec2 e = p-k.xy; float l = length(e)+.001, s = l-k.z*420., v = exp(-s*s/700.)*k.w*exp(-k.z*2.8); w += e/l*sin(s*.18)*v*8.; suma += HIELO*max(0.,cos(s*.18))*v*.13; }
  float x01 = (w.x-uVaso.x)/(uVaso.z-uVaso.x), alto = uVaso.w-uVaso.y, men = 9.*exp(-dn/9.);
  float h = uNivel+uInc*(w.x-c0.x)-ola(x01)-men, h2 = uNivel-ola(1.-x01)*.5-12.-men*.4, s = w.y-h, y01 = (w.y-uVaso.y)/alto;
  vec3 c = mix(vec3(0.755,0.834,0.850), vec3(0.777,0.849,0.863), smoothstep(0.,.48,y01)); c = mix(c, vec3(0.769,0.843,0.858), smoothstep(.62,1.,y01));
  float ca = caustica(w/vec2(520.,430.)+vec2(uT*.006,-uT*.010), uT*.38), ray = .5+.5*sin(w.x*.022+w.y*.006+uT*.16)*sin(w.x*.013-uT*.11+2.);
  c += TURQ*(ca*(.09+.15*smoothstep(.72,1.,y01))+.13*ray*smoothstep(.75,0.,y01)*(1.+.9*uPulso));
  c += TURQ*.60*exp(-abs(dn-10.)/11.)*smoothstep(.62,1.,(p.y-uVaso.y)/alto);
  vec2 f = p-uFoco; c += vec3(0.754,0.833,0.849)*exp(-dot(f*vec2(.55,1.),f*vec2(.55,1.))/3600.)*uHov*.10;
  c = mix(c, c*vec3(1.6,.5,.5)+CORAL*.05, uMal*.30);
  float visto = step(uVaso.y+1., uNivel); c += TURQ*(exp(-max(0.,s)/10.)*.8+exp(-max(0.,s)/44.)*.3)*visto;
  c *= mix(.42,1.,smoothstep(0.,40.,dn)*.75+.25)*mix(.35,1.,uLuz);
  float sup = smoothstep(-uPx,uPx,s), banda = smoothstep(-uPx,uPx,w.y-h2)*(1.-sup)*visto; vec3 col = c+suma; float al = sup*.975;
  col = mix(col, mix(AZUL,TURQ,.7), banda); al = max(al, banda*.9); float li = smoothstep(3.,0.,abs(s))*visto; col += HIELO*.5*li; al = max(al,li);
  al *= den; o = vec4(clamp(col,0.,1.1)*al, al);
}`;

/* ---------- la boca lima: una charca vista en escorzo ---------- */
export const BOCA = COMUN + `
uniform vec2 uC, uS; uniform vec4 uOndas[6]; uniform float uHov, uHun, uVivo, uLlamada;
void main(){
  vec2 q = (p-uC)/uS; float r = length(q), fino = uPx/uS.y; if (r>1.+fino) discard; vec2 P = q*uS.x, G = vec2(0.);
  G += .10*vec2(sin(P.x*.021+uT*.9+sin(P.y*.017+uT*.4)), cos(P.y*.024-uT*.7+sin(P.x*.013)));
  for (int i=0; i<6; i++){ vec4 k = uOndas[i]; if (k.w<=0.) continue; vec2 e = P-k.xy*vec2(1.,uS.x/uS.y); float l = length(e)+.001, s = l-k.z*300., v = exp(-s*s/2600.)*k.w*exp(-k.z*1.7); G += e/l*cos(s*.085)*v; }
  G += q*uHun*1.1*(1.-r*r);
  float rr = r*(1.-.05*uHun); vec3 c = mix(vec3(.88,1.,.30), vec3(0.700,0.930,0.050), smoothstep(0.,.62,rr)); c = mix(c, vec3(0.520,0.820,0.030), smoothstep(.6,.98,rr));
  vec3 n = normalize(vec3(-G*.8,1.)); float ry = q.y+n.y*.8, rx = q.x+n.x*.5;
  c *= 1.-.26*clamp(dot(G,vec2(.3,.9)),-1.,1.);
  float cinta = smoothstep(-.88,-.74,ry)*(1.-smoothstep(-.52,-.40,ry))*(1.-smoothstep(.40,.86,abs(rx))); c = mix(c, vec3(1.,1.,.90), cinta*.62);
  float chispa = pow(max(0.,dot(n,normalize(vec3(-.35,-.62,.72)))),26.); c += vec3(1.,1.,.8)*chispa*.55*smoothstep(.1,.35,length(G));
  float ca = caustica(P/300.+G*.06, uT*.45); c += vec3(0.350,0.400,0.050)*ca*.35*(1.-smoothstep(.5,1.,r));
  c *= .94+.10*uHov+.10*uVivo*sin(uT*5.)+.07*uLlamada*(sin(uT*2.6)*.5+.5)-.24*uHun*(.55+.45*rr*rr); c *= mix(.16,1.,uLuz); float al = 1.-smoothstep(.80,1.,r);          // se funde con el borde de la charca renderizada
  o = vec4(clamp(c,0.,1.15)*al, al);
}`;

/* ---------- el tubo de formato: la gota lima que corre por dentro ---------- */
export const TUBO = COMUN + `
uniform vec2 uP0, uP1, uP2; uniform float uA, uZ, uRad, uHov, uTR; uniform vec2 uFoco;
vec2 bez(float t){ return mix(mix(uP0,uP1,t),mix(uP1,uP2,t),t); }
void main(){
  float d = dist(p); if (d>1.5) discard; float den = 1.-smoothstep(-uPx,uPx,d);
  float t = clamp((p.x-uP0.x)/(uP2.x-uP0.x),0.,1.);
  for (int i=0; i<4; i++){ vec2 b = bez(t)-p, v = 2.*mix(uP1-uP0,uP2-uP1,t), a = 2.*(uP2-2.*uP1+uP0); t = clamp(t-dot(b,v)/(dot(v,v)+dot(b,a)),0.,1.); }
  float tc = clamp(t,uA,uZ); vec2 b = bez(tc), v = normalize(uP2-uP0), e = p-b; float l = length(e);
  float rad = uRad*(1.+.05*sin(t*30.-uT*3.)*uHov)+ola(t)*.5, m = l/rad, fino = uPx/rad; float a = 1.-smoothstep(1.-fino,1.+fino,m);
  float z = sqrt(max(0.,1.-m*m)), ny = e.y/rad;
  vec3 c = mix(vec3(0.400,0.700,0.020), vec3(0.780,0.980,0.100), z); c = mix(c, vec3(.93,1.,.45), smoothstep(.2,.95,ny)*(1.-smoothstep(.86,1.,m))*.75);
  float br = smoothstep(.13,0.,abs(ny+.60))*smoothstep(1.,.8,m)*.8; c = mix(c, vec3(1.), br*.72); c *= 1.-.45*pow(m,6.);
  float ca = caustica(p/190.+vec2(uT*.03,0.), uT*.6); c += vec3(0.300,0.350,0.050)*ca*.35;
  float halo = exp(-max(0.,l-rad)/11.)*.34*(1.-a), foco = exp(-dot(p-uFoco,p-uFoco)/2600.)*uHov*(1.-a)*.30;
  vec3 col = c*a+LIMA*halo+HIELO*foco; float al = max(a,max(halo*.6,foco)); col *= mix(.25,1.,uLuz); al *= den; o = vec4(col*den, al);
}`;
