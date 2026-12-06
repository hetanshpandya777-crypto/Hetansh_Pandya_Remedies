/* sky.js — the live sky behind the site.
   A real-time, ray-traced solar system written for WebGL2 with no libraries and no image files: every surface
   (Jupiter's bands, Saturn's rings and their shadow, Earth's clouds and night lights, the Sun's granulation,
   the craters of the Moon and Mercury) is computed per pixel, so it stays sharp at any resolution up to 8K.
   Positions are the real ones: Keplerian elements (JPL, "approximate positions of the planets"), a short lunar
   theory and the mean lunar node — so the orrery shows today's sky, and the strip shows sidereal (Lahiri)
   longitudes, the tithi and the Moon's nakṣatra at this moment. */
"use strict";
(function () {
const D2R = Math.PI / 180, R2D = 180 / Math.PI, TAU = Math.PI * 2;
const N360 = x => ((x % 360) + 360) % 360;

/* ------------------------------------------------------------------ ephemeris */
// a, e, I, L, long.peri, long.node  (J2000 ecliptic) and their rates per Julian century
const EL = {
  Mercury: [[0.38709927, 0.20563593, 7.00497902, 252.25032350, 77.45779628, 48.33076593], [0.00000037, 0.00001906, -0.00594749, 149472.67411175, 0.16047689, -0.12534081]],
  Venus:   [[0.72333566, 0.00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255], [0.00000390, -0.00004107, -0.00078890, 58517.81538729, 0.00268329, -0.27769418]],
  Earth:   [[1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0.0], [0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0.0]],
  Mars:    [[1.52371034, 0.09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891], [0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343]],
  Jupiter: [[5.20288700, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909], [-0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106]],
  Saturn:  [[9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448], [-0.00125060, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794]],
  Uranus:  [[19.18916464, 0.04725744, 0.77263783, 313.23810451, 170.95427630, 74.01692503], [-0.00196176, -0.00004397, -0.00242939, 428.48202785, 0.40805281, 0.04240589]],
  Neptune: [[30.06992276, 0.00859048, 1.77004347, -55.12002969, 44.96476227, 131.78422574], [0.00026291, 0.00005105, 0.00035372, 218.45945325, -0.32241464, -0.00508664]],
};
function helio(n, d) {
  const T = d / 36525, [e0, r] = EL[n];
  const a = e0[0] + r[0] * T, e = e0[1] + r[1] * T, I = (e0[2] + r[2] * T) * D2R, L = e0[3] + r[3] * T, w = e0[4] + r[4] * T, O = e0[5] + r[5] * T;
  let M = (N360(L - w) > 180 ? N360(L - w) - 360 : N360(L - w)) * D2R;
  let E = M + e * Math.sin(M);
  for (let i = 0; i < 6; i++) E -= (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E));
  const xp = a * (Math.cos(E) - e), yp = a * Math.sqrt(1 - e * e) * Math.sin(E);
  const om = (w - O) * D2R, Om = O * D2R, co = Math.cos(om), so = Math.sin(om), cO = Math.cos(Om), sO = Math.sin(Om), cI = Math.cos(I), sI = Math.sin(I);
  return [(co * cO - so * sO * cI) * xp + (-so * cO - co * sO * cI) * yp, (co * sO + so * cO * cI) * xp + (-so * sO + co * cO * cI) * yp, so * sI * xp + co * sI * yp];
}
function moon(d) { // geocentric, ecliptic of date (degrees); good to a fraction of a degree
  const L = 218.316 + 13.176396 * d, Mm = (134.963 + 13.064993 * d) * D2R, Ms = (357.529 + 0.98560028 * d) * D2R,
        D = (297.850 + 12.190749 * d) * D2R, F = (93.272 + 13.229350 * d) * D2R, s = Math.sin;
  const lon = L + 6.289 * s(Mm) + 1.274 * s(2 * D - Mm) + 0.658 * s(2 * D) + 0.214 * s(2 * Mm) - 0.186 * s(Ms) - 0.114 * s(2 * F)
            + 0.059 * s(2 * D - 2 * Mm) + 0.057 * s(2 * D - Ms - Mm) + 0.053 * s(2 * D + Mm) + 0.046 * s(2 * D - Ms) - 0.041 * s(Ms - Mm)
            - 0.035 * s(D) - 0.030 * s(Mm + Ms);
  return { lon: N360(lon), lat: 5.128 * s(F) };
}
const node = d => N360(125.04452 - 0.052953765 * d);   // mean Rahu, ecliptic of date
const prec = d => 1.39688 * d / 36525;                    // J2000 → of-date
const ayan = d => 23.853 + prec(d);                       // Lahiri, approx.
const J2000 = Date.UTC(2000, 0, 1, 12);
const dayNow = () => (Date.now() - J2000) / 86400000;
function geo(n, d) {
  const E = helio("Earth", d);
  if (n === "Sun") return N360(Math.atan2(-E[1], -E[0]) * R2D + prec(d));
  const P = helio(n, d); return N360(Math.atan2(P[1] - E[1], P[0] - E[0]) * R2D + prec(d));
}
function skyNow(d = dayNow()) {
  const A = ayan(d), o = {};
  for (const n of ["Sun", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]) {
    const l = geo(n, d), l2 = geo(n, d + 1);
    o[n] = { lon: N360(l - A), r: n !== "Sun" && ((l2 - l + 540) % 360 - 180) < 0 };
  }
  const m = moon(d).lon, sun = geo("Sun", d);
  o.Moon = { lon: N360(m - A), r: false };
  o.Rahu = { lon: N360(node(d) - A), r: true }; o.Ketu = { lon: N360(node(d) + 180 - A), r: true };
  o.elong = N360(m - sun); o.tithi = Math.floor(o.elong / 12) + 1; o.nak = Math.floor(o.Moon.lon / (360 / 27)) + 1; o.ayan = A;
  return o;
}

/* ------------------------------------------------------------------ the scene */
const NAMES = ["Sun", "Mercury", "Venus", "Earth", "Moon", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Rahu", "Ketu"];
const RAD = [1.75, 0.2, 0.34, 0.36, 0.11, 0.25, 1.05, 0.88, 0, 0, 0.3, 0.13]; // the nine grahas + Earth; no Uranus, Neptune or Pluto
const TILT = [7, 0, 177, 23.4, 6.7, 25, 3.1, 26.7, 97.8, 28.3, 0, 0];
const SPIN = [0.02, 0.03, -0.015, 0.11, 0.02, 0.1, 0.22, 0.2, -0.14, 0.15, 0.04, 0.12];
const ORBITERS = [1, 2, 3, 5, 6, 7, 8, 9];
const AXIS = TILT.map((t, i) => { const a = 0.6 + i * 0.37; return [Math.sin(t * D2R) * Math.cos(a), Math.cos(t * D2R), Math.sin(t * D2R) * Math.sin(a)]; });
const sc = (x, y) => { const r = Math.hypot(x, y), s = 6 * Math.pow(r, 0.55) / r; return [x * s, 0, -y * s]; };
function positions(d) {
  const P = new Array(12), E = helio("Earth", d);
  P[0] = [0, 0, 0]; P[8] = [0, -999, 0]; P[9] = [0, -999, 0];
  for (const n of ["Mercury", "Venus", "Mars", "Jupiter", "Saturn"]) { const h = helio(n, d); P[NAMES.indexOf(n)] = sc(h[0], h[1]); }
  P[3] = sc(E[0], E[1]);
  const m = moon(d), ml = (m.lon - prec(d)) * D2R, nl = (node(d) - prec(d)) * D2R;
  P[4] = [P[3][0] + 0.95 * Math.cos(ml), 0.95 * Math.sin(m.lat * D2R), P[3][2] - 0.95 * Math.sin(ml)];
  P[10] = [P[3][0] + 1.6 * Math.cos(nl), 0, P[3][2] - 1.6 * Math.sin(nl)];
  P[11] = [P[3][0] - 1.6 * Math.cos(nl), 0, P[3][2] + 1.6 * Math.sin(nl)];
  return P;
}

/* ------------------------------------------------------------------ shader */
const VS = `#version 300 es
in vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }`;
const FS = `#version 300 es
precision highp float;
uniform vec2 uRes, uCenter; uniform vec3 uEye, uFw, uRt, uUp; uniform float uF, uTime, uAyan;
uniform vec4 uB[12]; uniform vec4 uS[12]; uniform float uOrb[8];
uniform int uPortrait, uHot, uSubject;
out vec4 o;
float hash(vec3 p){ p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f);
  return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z); }
float fbm(vec3 p, int oc){ float a = .5, s = 0.; for(int i = 0; i < 10; i++){ if(i >= oc) break; s += a * noise(p); p = p * 2.03 + vec3(1.7, 9.2, 3.1); a *= .5; } return s; }
float craters(vec3 p){ vec3 i = floor(p), f = fract(p); float h = 0.;
  for(int x = -1; x <= 1; x++) for(int y = -1; y <= 1; y++) for(int z = -1; z <= 1; z++){
    vec3 g = vec3(x, y, z), c = i + g; if(hash(c + 3.1) > .38) continue;
    vec3 off = vec3(hash(c), hash(c + 11.1), hash(c + 23.7)); float r = .12 + .32 * pow(hash(c + 5.3), 2.);
    float d = length(g + off - f) / r;
    if(d < 1.6) h += -.5 * smoothstep(1., 0., d) * smoothstep(1., .55, d) * 1.6 - .25 * smoothstep(1., 0., d) + .32 * exp(-(d - 1.) * (d - 1.) / .03); }
  return h; }
bool hitSphere(vec3 ro, vec3 rd, vec3 c, float r){ vec3 oc = ro - c; float b = dot(oc, rd), h = b * b - dot(oc, oc) + r * r; return h > 0. && -b - sqrt(h) > 0.; }
vec3 toLocal(int i, vec3 n){ vec3 ax = uS[i].yzw; vec3 e1 = normalize(cross(ax, abs(ax.z) > .9 ? vec3(1,0,0) : vec3(0,0,1))); vec3 e2 = cross(ax, e1);
  vec3 q = vec3(dot(n, e1), dot(n, ax), dot(n, e2)); float s = uS[i].x, cs = cos(s), sn = sin(s); return vec3(cs * q.x - sn * q.z, q.y, sn * q.x + cs * q.z); }
float relief(vec3 q, int oc){ return fbm(q * 2.5, oc) * .5 + craters(q * 4.) * .55 + craters(q * 11.) * .18; }
float gRingT;
vec4 rings(vec3 ro, vec3 rd){
  gRingT = 1e9; vec3 C = uB[7].xyz; float R = uB[7].w; if(R <= 0.) return vec4(0);
  vec3 N = uS[7].yzw; float dn = dot(rd, N); if(abs(dn) < 1e-6) return vec4(0);
  float t = dot(C - ro, N) / dn; if(t < 0.) return vec4(0);
  vec3 P = ro + rd * t; float r = length(P - C) / R; if(r < 1.24 || r > 2.32) return vec4(0);
  gRingT = t;
  float dens = .42 + .32 * noise(vec3(r * 55., 1., 1.)) + .22 * noise(vec3(r * 190., 3., 3.)) - .12 * sin(r * 37.);
  dens *= smoothstep(1.24, 1.34, r) * smoothstep(2.32, 2.22, r);
  if(r > 1.93 && r < 2.01) dens *= .06; if(r > 1.24 && r < 1.5) dens *= .45;
  dens = clamp(dens, 0., .96);
  vec3 c = mix(vec3(.62, .55, .44), vec3(.93, .87, .74), noise(vec3(r * 21., 7., 7.)));
  vec3 L = normalize(-P); float sh = hitSphere(P, L, C, R) ? .06 : 1.;
  return vec4(c * (.35 + .75 * abs(dot(N, L))) * sh * 1.05, dens);
}
vec3 stars(vec3 d, float pix){
  vec3 c = vec3(0);
  for(int l = 0; l < 3; l++){
    float s = l == 0 ? 42. : l == 1 ? 120. : 260.; float th = l == 0 ? .955 : l == 1 ? .975 : .984;
    vec3 p = d * s, id = floor(p); float h = hash(id + float(l) * 17.3); if(h < th) continue;
    vec3 j = vec3(hash(id + 1.3), hash(id + 2.7), hash(id + 4.1)) - .5; vec3 q = fract(p) - .5 - j * .6;
    float r = length(q - d * dot(q, d)) / s; float sz = pix * (l == 0 ? 1.25 : .8);
    float b = exp(-r * r / (sz * sz)) * pow(hash(id + 7.7), 3.) * (l == 0 ? 2.4 : 1.1);
    c += mix(vec3(1., .82, .66), vec3(.72, .83, 1.), hash(id + 9.1)) * b;
  }
  return c;
}
vec3 shade(int i, vec3 P, vec3 rd, float t, float pix){
  vec3 C = uB[i].xyz; float R = uB[i].w; vec3 n = normalize(P - C), V = -rd, q = toLocal(i, n);
  float fp = max(t * pix / R, 1e-5); int oc = int(clamp(log2(1. / (fp * 2.5)) + 1., 2., 9.));
  if(i == 0){
    float g = fbm(q * 3.5 + vec3(0., uTime * .03, 0.), oc), gr = fbm(q * 38. + vec3(uTime * .15), max(oc - 3, 2));
    float spots = smoothstep(.72, .8, fbm(q * 2.2 + 11., 5));
    vec3 c = mix(vec3(.95, .3, .04), vec3(1., .74, .34), clamp(g * 1.1 + (gr - .5) * .7, 0., 1.)) * (1. - .7 * spots);
    float mu = max(dot(n, V), 0.); return c * (.28 + .72 * pow(mu, .55)) * 1.45;
  }
  vec3 L = normalize(-P); float ndl = dot(n, L);
  float lit = smoothstep(-.03, .35, ndl) * .9, amb = uPortrait == 1 ? .03 : .018;
  vec3 alb = vec3(.5), em = vec3(0); float spec = 0.;
  if(i == 1 || i == 4 || i == 11){
    vec3 Ll = toLocal(i, L); float h0 = relief(q, oc), h1 = relief(normalize(q + Ll * .012), oc);
    lit *= clamp(1. + (h1 - h0) * 7., .35, 1.6);
    float m = fbm(q * 3., oc);
    alb = (i == 1 ? vec3(.52, .49, .46) : vec3(.56, .55, .53)) * (.72 + .5 * m);
    if(i == 4) alb *= 1. - .42 * smoothstep(.48, .58, fbm(q * 1.3 + 5., 5));
    if(i == 11) alb = vec3(.28, .27, .26) * (.6 + .6 * m);
  } else if(i == 2){
    float w = fbm(q * vec3(2.2, 6., 2.2) + fbm(q * 3., 4) * 1.5 + vec3(uTime * .004, 0, 0), oc);
    alb = mix(vec3(.95, .87, .66), vec3(.76, .6, .37), w);
  } else if(i == 3){
    float h = fbm(q * 1.7, oc), m2 = fbm(q * 5. + 3., oc), land = smoothstep(.5, .525, h);
    vec3 ocean = vec3(.015, .07, .19) * (.85 + .3 * fbm(q * 3., 3));
    vec3 ground = mix(vec3(.16, .26, .09), vec3(.47, .38, .22), smoothstep(.38, .66, m2));
    ground = mix(ground, vec3(.62, .52, .36), smoothstep(.6, .72, h));
    float ice = smoothstep(.86, .9, abs(q.y) + .05 * m2);
    alb = mix(mix(ocean, ground, land), vec3(.9, .93, .96), ice);
    vec3 qc = q; float ca = uTime * .012; qc.xz = mat2(cos(ca), -sin(ca), sin(ca), cos(ca)) * qc.xz;
    float cl = smoothstep(.5, .76, fbm(qc * 2.4 + vec3(0, 0, uTime * .002), oc));
    spec = (1. - land) * (1. - cl) * pow(max(dot(reflect(-L, n), V), 0.), 70.) * .9 * step(0., ndl);
    alb = mix(alb, vec3(.96), cl * .92);
    float night = 1. - smoothstep(-.18, .04, ndl);
    float city = land * (1. - ice) * smoothstep(.62, .92, noise(q * 110.)) * smoothstep(.44, .62, fbm(q * 7., 4));
    em = vec3(1., .6, .24) * city * night * (1. - cl) * 1.3;
  } else if(i == 5){
    float h = fbm(q * 2., oc), d2 = fbm(q * 6. + 7., oc);
    alb = mix(vec3(.6, .25, .11), vec3(.8, .47, .26), h);
    alb = mix(alb, vec3(.27, .13, .08), smoothstep(.55, .7, fbm(q * 1.3 + 2., oc)) * .8) * (.82 + .32 * d2);
    vec3 Ll = toLocal(i, L); float h0 = craters(q * 6.), h1 = craters(normalize(q + Ll * .01) * 6.); lit *= clamp(1. + (h1 - h0) * 5., .5, 1.5);
    alb = mix(alb, vec3(.93, .91, .89), smoothstep(.89, .93, abs(q.y) + .04 * h));
  } else if(i == 6 || i == 7){
    vec3 qw = q + .09 * vec3(fbm(q * vec3(3., 11., 3.) + vec3(uTime * .003, 0, 0), oc) - .5, 0., fbm(q * vec3(3., 11., 3.) + 4., oc) - .5);
    float w = fbm(qw * vec3(2., 9., 2.), oc), y = qw.y + .07 * (w - .5);
    float b = sin(y * (i == 6 ? 24. : 18.) + 1.3) * .5 + .5, b2 = sin(y * 71. + w * 6.) * .5 + .5;
    vec3 c1 = i == 6 ? vec3(.82, .7, .54) : vec3(.86, .76, .55), c2 = i == 6 ? vec3(.5, .3, .18) : vec3(.66, .51, .31);
    alb = mix(c1, c2, smoothstep(.25, .85, b) * (i == 6 ? .95 : .6)); alb = mix(alb, vec3(.93, .88, .8), b2 * .25 * (1. - abs(q.y)));
    alb *= .8 + .4 * fbm(qw * vec3(6., 26., 6.), oc);
    if(i == 6){ float lo = atan(q.z, q.x), la = asin(clamp(q.y, -1., 1.)); float dx = (lo - .6) / .2, dy = (la + .38) / .075;
      alb = mix(alb, vec3(.74, .32, .19), smoothstep(.25, .75, exp(-(dx * dx + dy * dy)))); }
    alb *= 1. - .35 * smoothstep(.62, .96, abs(q.y));
    if(i == 7){ vec3 N = uS[7].yzw; float dn = dot(L, N);
      if(abs(dn) > 1e-4){ float tt = dot(C - P, N) / dn; if(tt > 0.){ float r = length(P + L * tt - C) / R; if(r > 1.24 && r < 2.32 && !(r > 1.93 && r < 2.01)) lit *= .32; } } }
  } else if(i == 8){
    alb = vec3(.6, .84, .87) * (.93 + .08 * sin(q.y * 11. + fbm(q * 3., 4) * 2.));
  } else if(i == 9){
    float w = fbm(q * vec3(2., 6., 2.), oc);
    alb = mix(vec3(.13, .25, .7), vec3(.32, .48, .92), sin(q.y * 13. + w * 3.) * .5 + .5);
    float lo = atan(q.z, q.x), la = asin(clamp(q.y, -1., 1.)); float dx = (lo + 1.2) / .25, dy = (la + .35) / .1;
    alb = mix(alb, vec3(.05, .09, .3), smoothstep(.3, .8, exp(-(dx * dx + dy * dy))));
  } else if(i == 10){
    alb = vec3(.03, .025, .035) * (.6 + .8 * fbm(q * 3., oc)); lit *= .5;
  }
  vec3 c = alb * (lit + amb) + spec + em;
  float fr = pow(1. - max(dot(n, V), 0.), 3.), day = smoothstep(-.25, .45, ndl);
  if(i == 3) c += vec3(.28, .52, 1.) * fr * day * .9;
  if(i == 2) c += vec3(1., .9, .7) * fr * day * .5;
  if(i == 5) c += vec3(1., .55, .4) * fr * day * .25;
  if(i == 8 || i == 9) c += vec3(.5, .8, 1.) * fr * day * .45;
  if(i == 10) c += vec3(1., .3, .08) * pow(1. - max(dot(n, V), 0.), 6.) * 1.2;
  return c;
}
float segDist(vec3 ro, vec3 rd, vec3 a, vec3 b, out float s){ // closest distance between a ray and a segment
  vec3 ab = b - a, w = ro - a; float A = dot(ab, ab), B = dot(ab, rd), Cc = dot(rd, rd), D = dot(ab, w), E = dot(rd, w);
  float den = A * Cc - B * B; s = den > 1e-6 ? clamp((Cc * D - B * E) / den, 0., 1.) : 0.;
  float t = max(dot(a + ab * s - ro, rd), 0.); return length(ro + rd * t - (a + ab * s)); }
void main(){
  vec2 uv = (gl_FragCoord.xy - uCenter) / uRes.y;
  vec3 rd = normalize(uFw * uF + uRt * uv.x + uUp * uv.y), ro = uEye;
  float pix = 1. / (uRes.y * uF);
  float tb = 1e9; int hb = -1;
  for(int i = 0; i < 12; i++){ vec4 b = uB[i]; if(b.w <= 0.) continue; vec3 oc = ro - b.xyz; float B = dot(oc, rd), h = B * B - dot(oc, oc) + b.w * b.w;
    if(h > 0.){ float t = -B - sqrt(h); if(t > 0. && t < tb){ tb = t; hb = i; } } }
  vec3 col = vec3(0); float alpha = 1.;
  if(hb >= 0) col = shade(hb, ro + rd * tb, rd, tb, pix);
  else if(uPortrait == 0) col = stars(rd, pix);
  if(uPortrait == 0 && abs(rd.y) > 1e-5){
    float tp = -ro.y / rd.y;
    if(tp > 0. && tp < tb){
      vec3 P = ro + rd * tp; float r = length(P.xz), w = tp * pix * 1.15;
      for(int k = 0; k < 8; k++){ float a = 1. - smoothstep(0., w, abs(r - uOrb[k]));
        if(a > 0.){ bool hot = uHot == k; col += (hot ? vec3(1., .33, .12) * 1.2 : vec3(.93, .89, .82) * .16) * a; } }
      vec3 E = uB[3].xyz; float re = length(P.xz - E.xz);
      float am = 1. - smoothstep(0., w, abs(re - length(uB[4].xz - E.xz))); col += vec3(.93, .89, .82) * .11 * am;
      float lon = atan(-P.z, P.x) * 57.29578 - uAyan; lon = mod(lon, 360.);
      float an = 1. - smoothstep(0., w, abs(re - 1.6)); float dash = step(.5, fract(atan(-(P.z - E.z), P.x - E.x) * 9.549));
      col += vec3(1., .33, .12) * .28 * an * dash;
      float zr = 27.; float ring = 1. - smoothstep(0., w, abs(r - zr)); col += vec3(.93, .89, .82) * .2 * ring;
      float ds = min(fract(lon / 30.), 1. - fract(lon / 30.)) * 30. * D2R_ * r;
      if(r > zr - 2.6 && r < zr) col += vec3(1., .33, .12) * .55 * (1. - smoothstep(0., w, ds));
      float dn = min(fract(lon / 13.3333), 1. - fract(lon / 13.3333)) * 13.3333 * D2R_ * r;
      if(r > zr - .9 && r < zr) col += vec3(.93, .89, .82) * .3 * (1. - smoothstep(0., w, dn));
    }
  }
  if(hb < 0 || hb == 0){
    vec3 s0 = uB[0].xyz; float rs = uB[0].w; float t0 = max(dot(s0 - ro, rd), 0.); float d0 = length(ro + rd * t0 - s0);
    if(hb < 0 && rs > 0.){ float x = max(d0 - rs, 0.); col += vec3(1., .5, .16) * (exp(-x / (rs * .07)) * .85 + exp(-x / (rs * .3)) * .14); }
  }
  if(hb < 0){
    vec4 b = uB[10]; if(b.w > 0.){ float t1 = max(dot(b.xyz - ro, rd), 0.); float x = max(length(ro + rd * t1 - b.xyz) - b.w, 0.);
      col += vec3(1., .3, .08) * (exp(-x / (b.w * .05)) * 1.4 + exp(-x / (b.w * .35)) * .25); }
  }
  vec4 k = uB[11]; if(k.w > 0.){
    vec3 away = normalize(k.xyz); float s; vec3 a = k.xyz, bb = k.xyz + away * k.w * 22.;
    float dd = segDist(ro, rd, a, bb, s); float wdt = k.w * (.16 + s * 1.3);
    float tl = exp(-dd * dd / (wdt * wdt)) * pow(1. - s, 1.3) * .95;
    float t2 = max(dot(k.xyz - ro, rd), 0.); float dc = length(ro + rd * t2 - k.xyz);
    float coma = exp(-dc / (k.w * .42)) * .75;
    if(hb < 0 || t2 < tb) col += vec3(.75, .88, 1.) * tl + vec3(.85, .93, 1.) * coma;
  }
  vec4 rg = rings(ro, rd);
  if(rg.a > 0. && gRingT < tb){ col = mix(col, rg.rgb, rg.a); if(uPortrait == 1 && hb < 0) alpha = rg.a; }
  if(uPortrait == 1 && hb < 0 && rg.a <= 0.) alpha = 0.;
  col = (col * (2.51 * col + .03)) / (col * (2.43 * col + .59) + .14);
  col = pow(clamp(col, 0., 1.), vec3(1. / 2.2));
  if(uPortrait == 1 && hb < 0){ float m = max(col.r, max(col.g, col.b)); alpha = max(alpha, m); if(alpha > 0.) col = col / max(alpha, 1e-3); }
  o = vec4(col, alpha);
}`.replace(/D2R_/g, "0.0174533");

function program(gl) {
  const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x);
    if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x)); return x; };
  const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FS));
  gl.bindAttribLocation(p, 0, "p"); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const U = {}; for (const n of ["uRes", "uCenter", "uEye", "uFw", "uRt", "uUp", "uF", "uTime", "uAyan", "uB", "uS", "uOrb", "uPortrait", "uHot", "uSubject"]) U[n] = gl.getUniformLocation(p, n);
  gl.useProgram(p); return U;
}

/* ------------------------------------------------------------------ camera */
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const len = a => Math.hypot(a[0], a[1], a[2]), nrm = a => mul(a, 1 / (len(a) || 1));
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const rotY = (v, a) => [v[0] * Math.cos(a) + v[2] * Math.sin(a), v[1], -v[0] * Math.sin(a) + v[2] * Math.cos(a)];
const lerp = (a, b, t) => a + (b - a) * t, lerp3 = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const FOV = 38 * D2R;

const S = { gl: null, U: null, cv: null, P: null, sim: 0, speed: 0, anim: 0, mode: "hero", shot: { wide: true }, from: null, t0: 0, dur: 1800,
  q: 1, ft: [], userAz: 0, userEl: 0, hot: -1, reduce: false, dirty: true, last: 0, labels: null, hud: null, onlabels: null, ok: false,
  px: 0, py: 0, sx: 0, sy: 0, scK: 0, scT: 0 };

/* where the subject sits behind the page, and how big (CSS pixels). The sky is always the full background. */
function layout() {
  const w = innerWidth, h = innerHeight, H = 96, narrow = w < 900;
  if (S.mode === "hero") return narrow ? { cx: w * .5, cy: h * .34, r: Math.min(w, h) * .3 } : { cx: w * .66, cy: h * .52, r: h * .34 };
  return narrow ? { cx: w * .88, cy: H + h * .07, r: w * .2 } : { cx: w * .8, cy: H + (h - H) * .46, r: Math.min(w * .22, (h - H) * .32) };
}
function target(spec, P) {
  const L = layout(), fpx = .5 * innerHeight / Math.tan(FOV / 2);
  const fit = R => R / Math.sin(Math.atan(L.r / fpx));
  const pAz = S.sx * .09, pEl = S.sy * .05;                       // a slight turn toward the pointer
  if (spec.wide) {
    const az = (spec.az ?? .6) + S.userAz + pAz, el = Math.min(1.45, Math.max(.08, (spec.el ?? .38) + S.userEl + pEl));
    return { T: [0, 0, 0], dir: [Math.cos(el) * Math.sin(az), Math.sin(el), Math.cos(el) * Math.cos(az)], d: fit(spec.R ?? 22), cx: L.cx, cy: L.cy };
  }
  const i = NAMES.indexOf(spec.focus), T = P[i], R = RAD[i] * ({ Saturn: 2.35, Ketu: 5.5, Rahu: 1.7, Sun: 1.15 }[spec.focus] || 1);
  let u = i === 0 ? [0, 0, 1] : nrm(mul(T, -1));
  const ang = (spec.phase != null ? Math.PI - spec.phase * D2R : (spec.ang ?? .78)) + S.userAz + pAz;
  u = rotY(u, ang); const el = (spec.el ?? .2) + S.userEl + pEl;
  const dir = nrm([u[0] * Math.cos(el), Math.sin(el), u[2] * Math.cos(el)]);
  return { T, dir, d: fit(R) * (spec.zoom || 1), cx: L.cx, cy: L.cy };
}
function camera(P, now) {
  const to = target(S.shot, P); let c = to;
  if (S.from && !S.reduce) {
    const e = ease(Math.min(1, (now - S.t0) / S.dur));
    c = { T: lerp3(S.from.T, to.T, e), dir: nrm(lerp3(S.from.dir, to.dir, e)), d: Math.exp(lerp(Math.log(S.from.d), Math.log(to.d), e)), cx: lerp(S.from.cx, to.cx, e), cy: lerp(S.from.cy, to.cy, e) };
    if (e >= 1) S.from = null;
  }
  S.cam = c;
  // scrolling into the page: the subject recedes and rises a little, so the text sits over quiet sky
  const k = S.scK; return { ...c, d: c.d * (1 + .55 * k), cy: c.cy - innerHeight * .1 * k };
}

/* ------------------------------------------------------------------ render */
function uniforms(gl, U, P, cam, wpx, hpx, scale, portrait, subject) {
  const eye = add(cam.T, mul(cam.dir, cam.d)), fw = mul(cam.dir, -1), rt = nrm(cross(fw, [0, 1, 0])), up = cross(rt, fw);
  const t = portrait ? 2 : S.anim;                                  // surfaces turn only while the sky is set moving
  gl.uniform2f(U.uRes, wpx, hpx); gl.uniform2f(U.uCenter, cam.cx * scale, hpx - cam.cy * scale);
  gl.uniform3fv(U.uEye, eye); gl.uniform3fv(U.uFw, fw); gl.uniform3fv(U.uRt, rt); gl.uniform3fv(U.uUp, up);
  gl.uniform1f(U.uF, .5 / Math.tan(FOV / 2)); gl.uniform1f(U.uTime, t + 40); gl.uniform1f(U.uAyan, 23.853); // scene longitudes are J2000: sidereal = λ(J2000) − 23.853°
  const B = [], Sx = [];
  for (let i = 0; i < 12; i++) {
    const solo = !portrait && !S.from && S.solo >= 0 && i !== S.solo && i !== 0; // a close-up shows its subject (and the Sun) alone
    const on = portrait ? i === subject : !solo; B.push(...P[i], on ? RAD[i] : 0);
    Sx.push(SPIN[i] * t + i * 1.7, ...AXIS[i]);
  }
  gl.uniform4fv(U.uB, B); gl.uniform4fv(U.uS, Sx);
  gl.uniform1fv(U.uOrb, ORBITERS.map(i => RAD[i] > 0 ? Math.hypot(P[i][0], P[i][2]) : -100));
  gl.uniform1i(U.uPortrait, portrait ? 1 : 0); gl.uniform1i(U.uHot, S.hot); gl.uniform1i(U.uSubject, subject ?? -1);
  return { eye, fw, rt, up };
}
function resize() {
  const cv = S.cv, dpr = devicePixelRatio || 1, w = innerWidth, h = innerHeight;
  const cap = Math.min(dpr, 7680 / w, 4320 / h), s = Math.max(.35, cap * S.q);
  const W = Math.round(w * s), Hh = Math.round(h * s);
  if (cv.width !== W || cv.height !== Hh) { cv.width = W; cv.height = Hh; S.gl.viewport(0, 0, W, Hh); S.dirty = true; }
  return s;
}
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(.1, (now - (S.last || now)) / 1000); S.last = now;
  if (document.hidden || !S.ok) return;
  // ease the pointer and scroll responses; redraw only when something actually changed
  const ease2 = S.reduce ? 1 : .09;
  const dx = S.px - S.sx, dy = S.py - S.sy, dk = S.scT - S.scK;
  if (Math.abs(dx) + Math.abs(dy) + Math.abs(dk) > 1e-4) { S.sx += dx * ease2; S.sy += dy * ease2; S.scK += dk * (S.reduce ? 1 : .14); S.dirty = true; }
  const moving = S.speed !== 0 && !S.reduce;
  if (!S.dirty && !S.from && !moving) return;
  if (moving) { S.sim += dt * S.speed; S.anim += dt; }
  S.ft.push(dt); if (S.ft.length > 45) { const a = S.ft.reduce((x, y) => x + y) / S.ft.length; S.ft = [];
    if (a > .021 && S.q > .3) S.q *= .85; else if (a < .0175 && S.q < 1) S.q = Math.min(1, S.q * 1.08); }
  const scale = resize(), P = positions(S.sim); S.P = P;
  const cam = camera(P, now), gl = S.gl;
  const basis = uniforms(gl, S.U, P, cam, S.cv.width, S.cv.height, scale, false);
  gl.drawArrays(gl.TRIANGLES, 0, 3); S.dirty = false;
  S.basis = basis; S.camR = cam;
  S.cv.style.opacity = String(S.mode === "hero" ? 1 - .74 * S.scK : (innerWidth < 900 ? .55 : .74) - .4 * S.scK);   // the page reads over a quieter sky
  if (S.onlabels) S.onlabels(project);
  if (S.hud) { const dd = new Date(J2000 + S.sim * 86400000);
    S.hud.textContent = `${S.cv.width}×${S.cv.height} · ${dd.toISOString().slice(0, 10)}${Math.abs(S.sim - dayNow()) > .5 ? " · simulated" : " · live"}`; }
}
function project(name) { // CSS-pixel position of a body (or null if behind the camera)
  const i = NAMES.indexOf(name), P = S.P, c = S.camR, b = S.basis; if (!P || !c || !b) return null;
  const v = sub(P[i], b.eye), z = dot(v, b.fw); if (z <= .01) return null;
  const f = .5 / Math.tan(FOV / 2) * innerHeight;
  const r = RAD[i] / z * f;
  return { x: c.cx + dot(v, b.rt) / z * f, y: c.cy - dot(v, b.up) / z * f, r };
}
function projectLon(lonSid) { // a point on the zodiac ring, for sign labels
  const c = S.camR, b = S.basis; if (!c || !b) return null;
  const a = (lonSid + 23.853) * D2R, p = [27.8 * Math.cos(a), 0, -27.8 * Math.sin(a)];
  const v = sub(p, b.eye), z = dot(v, b.fw); if (z <= .01) return null; const f = .5 / Math.tan(FOV / 2) * innerHeight;
  return { x: c.cx + dot(v, b.rt) / z * f, y: c.cy - dot(v, b.up) / z * f };
}

/* ------------------------------------------------------------------ planet portraits (images for the interface) */
function portraits(size = 192) {
  const out = {}; let cv, gl;
  try {
    cv = document.createElement("canvas"); cv.width = cv.height = size;
    gl = cv.getContext("webgl2", { alpha: true, premultipliedAlpha: false, preserveDrawingBuffer: true, antialias: false });
    if (!gl) return out;
    const U = program(gl); gl.viewport(0, 0, size, size);
    const P = positions(dayNow()), keepMode = S.mode, keepCam = S.cam;
    for (let i = 0; i < 12; i++) {
      if (!RAD[i]) continue;
      const R = RAD[i] * ({ Saturn: 2.35, Ketu: 3.2, Rahu: 1.45, Sun: 1.25 }[NAMES[i]] || 1.06);
      let u = i === 0 ? [0, 0, 1] : nrm(mul(P[i], -1)); u = rotY(u, .72); const dir = nrm([u[0], .22, u[2]]);
      const fpx = .5 * size / Math.tan(FOV / 2), d = R / Math.sin(Math.atan(size * .5 / fpx));
      const cam = { T: P[i], dir, d, cx: size / 2, cy: size / 2 };
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      uniforms(gl, U, P, cam, size, size, 1, true, i); gl.drawArrays(gl.TRIANGLES, 0, 3);
      out[NAMES[i]] = cv.toDataURL("image/png");
    }
    S.mode = keepMode; S.cam = keepCam;
    const lose = gl.getExtension("WEBGL_lose_context"); if (lose) lose.loseContext();
  } catch (e) { console.warn("sky portraits:", e.message); }
  return out;
}

/* ------------------------------------------------------------------ public */
window.Sky = {
  NAMES, skyNow, dayNow,
  init(cv, opts = {}) {
    S.cv = cv; S.hud = opts.hud || null; S.reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    S.sim = dayNow(); S.speed = 0;   // still by default: today's real sky
    const gl = cv.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "high-performance", preserveDrawingBuffer: false });
    if (!gl) { document.documentElement.classList.add("no-sky"); return false; }
    try { S.U = program(gl); } catch (e) { console.error("sky shader:", e.message); document.documentElement.classList.add("no-sky"); return false; }
    S.gl = gl; S.ok = true;
    addEventListener("resize", () => { S.dirty = true; });
    addEventListener("scroll", () => { S.scT = Math.min(1, scrollY / (innerHeight * (S.mode === "hero" ? .9 : .55))); }, { passive: true });
    addEventListener("pointermove", e => { if (e.pointerType !== "mouse") return; S.px = e.clientX / innerWidth * 2 - 1; S.py = e.clientY / innerHeight * 2 - 1; }, { passive: true });
    let drag = null;
    addEventListener("pointerdown", e => { if (!opts.canDrag || !opts.canDrag(e)) return; drag = { x: e.clientX, y: e.clientY, az: S.userAz, el: S.userEl }; });
    addEventListener("pointermove", e => { if (!drag) return; S.userAz = drag.az - (e.clientX - drag.x) * .005; S.userEl = Math.max(-.3, Math.min(1, drag.el + (e.clientY - drag.y) * .004)); S.dirty = true; });
    addEventListener("pointerup", () => { drag = null; });
    requestAnimationFrame(frame); return true;
  },
  go(spec, mode) {
    if (S.cam) S.from = { ...S.cam }; S.t0 = performance.now();
    const changed = JSON.stringify(spec) !== JSON.stringify(S.shot) || mode !== S.mode;
    if (changed && !spec.keepUser) { S.userAz = 0; S.userEl = 0; }
    S.shot = spec; S.mode = mode; S.dirty = true; if (!changed) S.from = null;
    S.scT = Math.min(1, scrollY / (innerHeight * (mode === "hero" ? .9 : .55)));
    S.solo = spec.focus ? NAMES.indexOf(spec.focus) : -1;
  },
  setSpeed(d) { S.speed = d; if (d === 0) { S.sim = dayNow(); S.anim = 0; } S.dirty = true; },
  speed: () => S.speed,
  resetTime() { S.sim = dayNow(); S.dirty = true; },
  hot(name) { const i = ORBITERS.indexOf(NAMES.indexOf(name)); S.hot = i; S.dirty = true; },
  onLabels(fn) { S.onlabels = fn; },
  projectLon, portraits, get ok() { return S.ok; }, get reduce() { return S.reduce; },
};
})();
