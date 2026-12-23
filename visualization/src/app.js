"use strict";
const D = JSON.parse(document.getElementById("data").textContent), R = D.R;
const CLIP = new URLSearchParams(location.search).has("clip");
const $ = s => document.querySelector(s);
const C = {bg:"#07090f", panel:"#0c0f18", land:"#141926", ink:"#f4f5f7", dim:"#98a0b3", key:"#f2e94e", jam:"#e8742f", ovx:"#4597f0", grid:"#1f2433", line:"#2b3145", coast:"#7d879d"};
const clamp = (x,a=0,b=1) => Math.min(b,Math.max(a,x));
const lerp = (a,b,u) => a+(b-a)*u;
const ease = x => { x = clamp(x); return x*x*(3-2*x); };
const MON = ["January","February","March","April","May","June","July","August","September","October","November","December"];
const day0 = Date.UTC(...D.start.split("-").map((v,i)=>i==1?v-1:+v))/864e5;
const toDay = s => Date.UTC(...s.split("-").map((v,i)=>i==1?v-1:+v))/864e5-day0;
const ymd = i => { const d = new Date((day0+Math.floor(i))*864e5); return [d.getUTCFullYear(),d.getUTCMonth(),d.getUTCDate()]; };
const fmt = (i,short) => { const [y,m,d] = ymd(i); return d+" "+(short?MON[m].slice(0,3):MON[m])+" "+y; };
const font = (px,w=400) => `${w} ${px}px Inter, sans-serif`;
const pc = (v,k=0) => v == null ? "no data" : (100*v).toFixed(k)+"%";
const signed = (v,k=1) => (v < 0 ? "\u2212" : "+")+Math.abs(v).toFixed(k);
const text = (c,s,x,y,px,fill,w=400,al="left") => { c.font = font(px,w); c.fillStyle = fill; c.textAlign = al; c.fillText(s,x,y); };

/* share of aircraft with a degraded position: slate where the sky is clean, then a heat ramp */
const STOPS = [[0,[30,38,60]],[.17,[72,28,104]],[.36,[138,34,106]],[.53,[190,54,82]],[.70,[232,97,45]],[.86,[250,162,26]],[1,[252,251,170]]];
const TOP = .6, tone = s => Math.sqrt(clamp(s/TOP));
const LUT = Array.from({length:256},(_,i)=>{ const t = i/255; let k = 0; while (k < STOPS.length-2 && t > STOPS[k+1][0]) k++; const [a,A] = STOPS[k],[b,B] = STOPS[k+1], u = (t-a)/(b-a); return `rgb(${A.map((v,j)=>Math.round(lerp(v,B[j],u))).join(",")})`; });

const unb64 = s => Uint8Array.from(atob(s),c=>c.charCodeAt(0));
const gunzip = async s => new Uint8Array(await new Response(new Blob([unb64(s)]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
let M, P, NH, ND = D.ndays;
const DEC = Float32Array.from({length:256},(_,v)=>v <= 200 ? (v/200)**2 : -1);
const share = (d,h) => { const v = M[d*NH+h]; return v; };

/* ---------- map ---------- */
const PATH = {};
function geo(zone,W,H){ /* cached per zone and size */
  const key = zone+W+"x"+H; if (PATH[key]) return PATH[key];
  const [s,w,n,e] = D.geo[zone].view, k = Math.cos((s+n)/2*Math.PI/180), sc = Math.max(W/((e-w)*k),H/(n-s));
  const ox = W/2-((w+e)/2-w)*k*sc, oy = H/2-(n-(s+n)/2)*sc, X = lo => ox+(lo-w)*k*sc, Y = la => oy+(n-la)*sc;
  const mk = L => { const p = new Path2D(); for (const r of L) { for (let i = 0; i < r.length; i += 2) i ? p.lineTo(X(r[i]),Y(r[i+1])) : p.moveTo(X(r[i]),Y(r[i+1])); } return p; };
  const hx = [];
  for (let h = 0; h < NH; h++) { let cx = 0, cy = 0; const v = []; for (let j = 0; j < 6; j++) { const x = X(P[h*12+2*j+1]/100), y = Y(P[h*12+2*j]/100); v.push(x,y); cx += x/6; cy += y/6; }
    if (cx < -30 || cx > W+30 || cy < -30 || cy > H+30) continue;
    const q = new Path2D(); for (let j = 0; j < 6; j++) { const x = cx+(v[2*j]-cx)*.94, y = cy+(v[2*j+1]-cy)*.94; j ? q.lineTo(x,y) : q.moveTo(x,y); } q.closePath(); hx.push({h,q,cx,cy}); }
  return PATH[key] = {land:mk(D.geo[zone].land), border:mk(D.geo[zone].border), hx, X, Y, r:sc*.2};
}
function drawMap(c,W,H,zone,t,o={}){
  const g = geo(zone,W,H), d0 = clamp(Math.floor(t),0,ND-1), d1 = Math.min(d0+1,ND-1), u = t-d0;
  c.save(); c.beginPath(); c.rect(0,0,W,H); c.clip();
  c.fillStyle = C.panel; c.fillRect(0,0,W,H); c.fillStyle = C.land; c.fill(g.land,"evenodd");
  for (const {h,q} of g.hx) {
    const a = DEC[M[d0*NH+h]], b = DEC[M[d1*NH+h]];
    let v, al; if (u < .001) { if (a < 0) continue; v = a; al = 1; } else { if (a < 0 && b < 0) continue; al = a < 0 ? u : b < 0 ? 1-u : 1; v = a < 0 ? b : b < 0 ? a : lerp(a,b,u); }
    c.globalAlpha = al; c.fillStyle = LUT[Math.round(255*tone(v))]; c.fill(q);
  }
  c.globalAlpha = 1; c.strokeStyle = "rgba(152,160,179,.34)"; c.lineWidth = o.lw ? o.lw*.6 : .7; c.stroke(g.border);
  c.strokeStyle = C.coast; c.lineWidth = o.lw||1.1; c.lineJoin = "round"; c.stroke(g.land);
  for (const [n,la,lo,al="left"] of (o.places||D.places[zone]||[])) { const x = g.X(lo), y = g.Y(la), px = o.px||13; c.lineJoin = "round"; c.font = font(px,500); c.textAlign = al; c.lineWidth = px*.32; c.strokeStyle = "rgba(7,9,15,.85)"; c.strokeText(n,x,y); c.fillStyle = "#e3e6ed"; c.fillText(n,x,y); }
  c.restore(); return g;
}
function scale(c,x,y,w,px,al){ /* colour key */
  for (let i = 0; i < w; i++) { c.fillStyle = LUT[Math.round(255*i/(w-1))]; c.fillRect(x+i,y,1.5,px*.6); }
  for (const s of [0,.05,.2,.6]) text(c,s === .6 ? "60%+" : pc(s),x+w*tone(s),y+px*1.75,px,"#c9ced9",400,s === 0 ? "left" : s === .6 ? "right" : "center");
}

/* ---------- time strips ---------- */
const SX = D.sess.map(toDay);
const daily = {}; for (const z in D.J) daily[z] = D.J[z];
const sessAt = t => { let lo = 0, hi = SX.length-1; while (lo < hi) { const m = (lo+hi+1)>>1; SX[m] <= t ? lo = m : hi = m-1; } return lo; };
function strips(c,b,zone,t,r,o){ /* b: box; r: [first,last] day; o: sizes */
  const fs = o.fs, gap = o.gap, h1 = (b.h-gap)*o.split, h2 = b.h-gap-h1, X = d => b.x+(d-r[0])/(r[1]-r[0])*b.w;
  const s = daily[zone], end = o.reveal ? t : r[1];
  const a = {y:b.y, h:h1, max:o.jmax||niceMax(s,r)}, v = {y:b.y+h1+gap, h:h2, max:o.vmax||niceMax(D.vol.concat(D.ovx),null)};
  const years = [], span = r[1]-r[0];
  for (let d = Math.ceil(r[0]); d <= r[1]; d++) { const [y,m,q] = ymd(d); if (q === 1 && (span > 500 ? m === 0 : m%o.mstep === 0)) years.push([d,span > 500 ? y : MON[m].slice(0,3)]); }
  for (const p of [a,v]) { c.lineWidth = 1; for (let k = 0; k <= 2; k++) { const y = p.y+p.h*(1-k/2); c.strokeStyle = k ? C.grid : C.line; c.beginPath(); c.moveTo(b.x,y); c.lineTo(b.x+b.w,y); c.stroke(); if (k) text(c,pc(p.max*k/2,p.max < .1 ? 1 : 0),b.x+b.w+fs*.4,y+fs*.36,fs,C.dim); } }
  /* days when the sky is too empty to read */
  c.fillStyle = "rgba(152,160,179,.22)"; for (let d = Math.max(0,Math.floor(r[0])), q = null; d <= Math.min(end,r[1])+1; d++) { const e = d <= Math.min(end,r[1]) && D.J[zone][d] == null; if (e && q == null) q = d; if (!e && q != null) { c.fillRect(X(q),a.y,Math.min(X(d),X(Math.min(end,r[1])))-X(q)+(q === d-1 ? 1 : 0),a.h); q = null; } }
  const Y = (p,q) => p.y+p.h*(1-clamp(q/p.max));
  const stop = Math.floor(end);
  c.beginPath(); let on = false, x0 = 0; c.fillStyle = "rgba(232,116,47,.28)";
  const area = new Path2D(), ln = new Path2D();
  for (let d = Math.max(0,Math.floor(r[0])); d <= stop+1; d++) { const q = d <= stop ? s[d] : null; if (q == null) { if (on) { area.lineTo(X(d-1),a.y+a.h); area.closePath(); } on = false; continue; } const x = X(d), y = Y(a,q); if (!on) { area.moveTo(x,a.y+a.h); area.lineTo(x,y); ln.moveTo(x,y); } else { area.lineTo(x,y); ln.lineTo(x,y); } on = true; }
  c.fill(area); c.strokeStyle = C.jam; c.lineWidth = o.lw; c.lineJoin = "round"; c.stroke(ln);
  const rw = D.raw[zone]; if (rw) { c.beginPath(); let on = false; for (let d = Math.max(0,Math.floor(r[0])); d <= stop; d++) { if (rw[d] == null) { on = false; continue; } const x = X(d), y = Y(a,rw[d]); on ? c.lineTo(x,y) : c.moveTo(x,y); on = true; } c.setLineDash([o.lw,o.lw*1.6]); c.strokeStyle = C.jam; c.lineWidth = o.lw*.8; c.stroke(); c.setLineDash([]); }
  const line = (arr,col) => { c.beginPath(); let on = false; for (let i = 0; i < SX.length; i++) { if (SX[i] < r[0] || SX[i] > end) continue; if (arr[i] == null) continue; const x = X(SX[i]), y = Y(v,arr[i]); on ? c.lineTo(x,y) : c.moveTo(x,y); on = true; } c.strokeStyle = col; c.lineWidth = o.lw; c.stroke(); };
  line(D.ovx,C.ovx); line(D.vol,C.ink);
  for (const [d,l] of years) text(c,l,X(d),b.y+b.h+fs*1.45,fs,C.dim,400,"left");
  const i = sessAt(t), jv = s[Math.floor(t)];
  c.strokeStyle = "rgba(244,245,247,.55)"; c.lineWidth = Math.max(1,o.lw*.5); c.beginPath(); c.moveTo(X(t),a.y); c.lineTo(X(t),v.y+v.h); c.stroke();
  const dot = (y,col) => { c.fillStyle = col; c.strokeStyle = C.panel; c.lineWidth = 2; c.beginPath(); c.arc(X(t),y,o.lw*2,0,7); c.fill(); c.stroke(); };
  if (jv != null) dot(Y(a,jv),C.jam); if (D.ovx[i] != null) dot(Y(v,D.ovx[i]),C.ovx); if (D.vol[i] != null) dot(Y(v,D.vol[i]),C.ink);
  return {X, inv:x => r[0]+(x-b.x)/b.w*span, a, v, jv, vol:D.vol[i], ovx:D.ovx[i]};
}
function niceMax(s,r){ let m = 0; (r ? s.slice(Math.max(0,r[0]),r[1]+1) : s).forEach(q => { if (q > m) m = q; }); for (const k of [.01,.02,.04,.06,.1,.2,.3,.4,.6,.8,1,1.2,1.6,2,2.4]) if (m <= k) return k; return m; }
function key(c,x,y,fs,items){ for (const [col,l,w=500] of items) { if (col) { c.fillStyle = col; c.fillRect(x,y-fs*.42,fs*1.1,Math.max(3,fs*.16)); x += fs*1.45; } text(c,l,x,y,fs,col ? C.ink : C.dim,w); x += c.measureText(l).width+fs*1.1; } return x; }

/* ---------- square clip ---------- */
const CL = D.clip, KEYS = CL.keys.map(([u,d]) => [u,toDay(d)]);
function clipDay(u){ let i = 0; while (i < KEYS.length-2 && u > KEYS[i+1][0]) i++; const [a,A] = KEYS[i], [b,B] = KEYS[i+1]; return lerp(A,B,clamp((u-a)/(b-a))); }
function clipScene(c,u,al=1){
  const CLT = [], MH = 700, r = CL.range.map(toDay), t = clipDay(u), i = Math.floor(t+1e-6);
  c.fillStyle = C.bg; c.fillRect(0,0,1080,1080);
  drawMap(c,1080,MH,"gulf",t,{lw:2,px:23,places:D.places.gulf.filter(q => q[0] !== "Kuwait")});
  const cap = CL.caps.filter(q => toDay(q[0]) <= i).pop()[1];
  c.font = font(25,500); let w0 = c.measureText(cap).width; c.font = font(56,600); w0 = Math.max(330,w0+44,c.measureText(fmt(i,true)).width+44);
  c.fillStyle = "rgba(7,9,15,.94)"; c.beginPath(); c.roundRect(24,24,w0,132,8); c.fill();
  CLT.push([fmt(i,true),45,88,56,C.ink,600],[cap,46,133,25,"#d5d9e2",500]);
  c.fillStyle = "rgba(7,9,15,.94)"; c.beginPath(); c.roundRect(24,MH-112,392,96,8); c.fill(); text(c,"Share of aircraft with bad GPS",44,MH-82,23,C.ink,500); scale(c,44,MH-68,350,20);
  const S = strips(c,{x:30,y:MH+46,w:958,h:222},"gulf",t,r,{fs:21,gap:44,split:.43,lw:3,mstep:1,reveal:true,jmax:CL.jmax,vmax:CL.vmax});
  const j = daily.gulf[i], rw = D.raw.gulf[i];
  key(c,30,MH+33,23,[[C.jam,"Gulf aircraft jammed"]]); CLT.push([j != null ? pc(j,j < .1 ? 1 : 0) : "too few aircraft",988,MH+33,25,C.ink,600,"right"]);
  key(c,30,S.v.y-12,23,[[C.ink,"Brent realised, 5 sessions"],[C.ovx,"OVX, implied"]]); CLT.push([pc(S.vol)+" / "+pc(S.ovx),988,S.v.y-12,25,C.ink,600,"right"]);
  c.font = font(CL.fs,600); const w = CL.title.reduce((a,q) => a+c.measureText(q[0]).width,0); let x = (1080-w)/2; for (const [q,k] of CL.title) { text(c,q,x,1056,CL.fs,k ? C.key : C.ink,600); c.font = font(CL.fs,600); x += c.measureText(q).width; }
  c.globalAlpha = al; for (const q of CLT) text(c,...q); c.globalAlpha = 1; return CLT;
}
let first, last; function clipFrame(c,u){ /* the last frames dissolve into the first one */
  c.setTransform(1,0,0,1,0,0); const f = clamp((u-CL.fade)/(1-CL.fade));
  if (!first) { first = document.createElement("canvas"); first.width = first.height = 1080; last = clipScene(first.getContext("2d"),0,0); }
  const now = clipScene(c,u,f > 0 ? 0 : 1); if (f > 0) { c.globalAlpha = ease(f); c.drawImage(first,0,0); const h = f < .5; c.globalAlpha = Math.abs(1-2*f); for (const q of h ? now : last) text(c,...q); c.globalAlpha = 1; }
}

/* ---------- explorer ---------- */
const S = {zone:"gulf", t:toDay(D.open), r:null, play:0};
const RANGES = {all:[0,ND-1], y26:[toDay("2026-01-01"),ND-1]};
S.r = RANGES.y26;
const fit = (cv,ratio) => { const w = cv.clientWidth, h = Math.round(w*ratio), k = Math.min(2,devicePixelRatio||1); if (cv.width !== Math.round(w*k) || cv.height !== Math.round(h*k)) { cv.width = Math.round(w*k); cv.height = Math.round(h*k); cv.style.height = h+"px"; } const c = cv.getContext("2d"); c.setTransform(k,0,0,k,0,0); c.clearRect(0,0,w,h); return [c,w,h]; };
let G, ST;
function render(){
  const [c,W,H] = fit($("#map"),1/1.5), small = W < 560;
  G = drawMap(c,W,H,S.zone,S.t,{lw:small ? .9 : 1.2,px:small ? 11 : 14});
  const [q,w] = fit($("#strips"),small ? .78 : .42), h = w*(small ? .78 : .42), fs = small ? 12 : 14;
  ST = strips(q,{x:2,y:26,w:w-54,h:h-50},S.zone,S.t,S.r,{fs,gap:34,split:.42,lw:small ? 1.5 : 2,mstep:small ? 3 : 1});
  key(q,2,14,fs,[[C.jam,"Aircraft jammed, "+D.names[S.zone]]]); key(q,2,ST.v.y-11,fs,[[C.ink,small ? "Brent realised vol" : "Brent realised, 5 sessions"],[C.ovx,"OVX, implied"]]);
  $("#date").textContent = fmt(S.t); $("#jv").textContent = ST.jv == null ? "too few aircraft" : pc(ST.jv,1); $("#vv").textContent = pc(ST.vol); $("#ov").textContent = pc(ST.ovx);
  $("#tr").textContent = D.transit[Math.floor(S.t)] == null ? "no data" : D.transit[Math.floor(S.t)];
  const near = D.events.map(q => [S.t-toDay(q[0]),q]).filter(q => q[0] >= 0 && q[0] < 21).pop(); $("#ev").textContent = near ? near[1][1]+(near[0] >= 1 ? ", "+Math.floor(near[0])+(near[0] < 2 ? " day" : " days")+" earlier" : "") : "";
  const e = $("#day"); e.min = S.r[0]; e.max = S.r[1]; e.value = S.t; e.setAttribute("aria-valuetext",fmt(S.t));
}
let raf = 0, prev = 0; const ask = () => { if (!raf) raf = requestAnimationFrame(tick); };
const CALM = matchMedia("(prefers-reduced-motion: reduce)"); /* then: one still frame a week, or a month, every 0.7 s */
function tick(now){ raf = 0; if (S.play) { if (CALM.matches && now-prev < 700) return ask(); const dt = Math.min(.1,(now-prev)/1000); S.t += CALM.matches ? (S.r === RANGES.all ? 30 : 7) : dt*(S.r === RANGES.all ? 45 : 14); if (S.t >= S.r[1]) { S.t = S.r[1]; play(0); } } prev = now; render(); if (S.play) ask(); }
function play(on){ S.play = on; $("#play").textContent = on ? "Pause" : "Play"; if (on) { if (S.t >= S.r[1]-1) S.t = S.r[0]; prev = performance.now(); ask(); } else S.t = Math.round(S.t); }
function setT(t){ play(0); S.t = clamp(Math.round(t),...S.r); ask(); }

/* ---------- result charts (SVG) ---------- */
const NS = "http://www.w3.org/2000/svg";
function svg(id,ratio,draw){ const el = $(id); const go = () => { const w = el.clientWidth, h = Math.round(Math.max(250,w*ratio)); el.innerHTML = ""; const s = document.createElementNS(NS,"svg"); s.setAttribute("viewBox",`0 0 ${w} ${h}`); s.setAttribute("width",w); s.setAttribute("height",h); s.setAttribute("aria-hidden","true"); el.append(s);
    const add = (n,a,t) => { const e = document.createElementNS(NS,n); for (const k in a) e.setAttribute(k,a[k]); if (t != null) e.textContent = t; s.append(e); return e; }; draw(add,w,h,s,el); }; go(); return go; }
const T = (add,x,y,s,o={}) => add("text",{x,y,fill:o.fill||C.dim,"font-size":o.px||13,"font-weight":o.w||400,"text-anchor":o.a||"start"},s);
const tip = $("#tip");
function hover(el,s,f){ s.addEventListener("pointermove",e => { const b = s.getBoundingClientRect(), m = f(e.clientX-b.left,e.clientY-b.top); if (!m) { tip.hidden = true; return; } showTip(e,m); }); s.addEventListener("pointerleave",() => tip.hidden = true); }
function showTip(e,m){ tip.innerHTML = m; tip.hidden = false; const w = tip.offsetWidth; tip.style.left = clamp(e.clientX+14,8,innerWidth-w-8)+"px"; tip.style.top = clamp(e.clientY+16,8,innerHeight-tip.offsetHeight-8)+"px"; }

function leadlag(id,L){ return svg(id,.6,(add,w,h,s,el) => { const l = 40, b = h-44, top = 16, K = L.k.length, bw = (w-l-6)/K, m = L.max, Y = v => top+(m-v)/(2*m)*(b-top), X = i => l+i*bw;
  for (const v of [-m,-m/2,0,m/2,m]) { add("line",{x1:l,x2:w-6,y1:Y(v),y2:Y(v),stroke:v ? C.grid : C.dim,"stroke-width":1}); T(add,l-8,Y(v)+4,v.toFixed(1).replace("-","\u2212"),{a:"end"}); }
  let p = ""; L.hi.forEach((v,i) => p += (i ? "L" : "M")+(X(i)+bw/2)+" "+Y(v)); for (let i = K-1; i >= 0; i--) p += "L"+(X(i)+bw/2)+" "+Y(L.lo[i]); add("path",{d:p+"Z",fill:"rgba(152,160,179,.2)"});
  L.r.forEach((v,i) => { const y = Math.min(Y(0),Y(v)), hh = Math.abs(Y(v)-Y(0)); add("rect",{x:X(i)+1,y,width:Math.max(2,bw-2),height:Math.max(1,hh),fill:L.k[i] > 0 ? C.jam : L.k[i] < 0 ? C.ovx : C.ink,rx:1.5}); });
  for (const k of [-15,-10,-5,0,5,10,15]) T(add,X(k+15)+bw/2,b+18,k ? Math.abs(k) : "same day",{a:"middle"});
  T(add,l,h-6,"\u2190 volatility moves first",{fill:C.ink}); T(add,w-6,h-6,"jamming moves first \u2192",{a:"end",fill:C.ink});
  hover(el,s,x => { const i = Math.floor((x-l)/bw); if (i < 0 || i >= K) return null; const k = L.k[i]; return `<b>${signed(L.r[i],2)}</b> correlation<br>${k ? (k > 0 ? "jamming "+k : "volatility "+(-k))+(k*k > 1 ? " sessions" : " session")+" earlier" : "same session"}<br>chance band ${signed(L.lo[i],2)} to ${signed(L.hi[i],2)}`; }); }); }
function onsets(id){ return svg(id,innerWidth < 620 ? 1.55 : .34,(add,w,h,s,el) => { const n = 3, small = innerWidth < 620, cols = small ? 1 : 3, g = small ? 0 : 34, l = 44, cw = (w-l-8-g*(cols-1))/cols, hits = [];
  const JM = .25, VM = 2, block = small ? h/3 : h;
  R.onsets.forEach((o,q) => { const x0 = l+(small ? 0 : q*(cw+g)), y0 = small ? q*block : 0, jt = y0+44, jb = y0+44+(block-86)*.46, vt = jb+22, vb = y0+block-26, bw = cw/29, X = k => x0+(k+14)*bw;
    T(add,x0,y0+14,o.label,{fill:C.ink,w:600,px:14.5}); const [yy,mm,dd] = o.t0.split("-"); T(add,x0,y0+31,+dd+" "+MON[mm-1]+" "+yy);
    for (const [t,b,mx,f] of [[jt,jb,JM,[.25]],[vt,vb,VM,[1,2]]]) { add("line",{x1:x0,x2:x0+cw,y1:b,y2:b,stroke:C.line}); for (const v of f) { const y = b-(b-t)*v/mx; add("line",{x1:x0,x2:x0+cw,y1:y,y2:y,stroke:C.grid}); if (small || !q) T(add,x0-7,y+4,pc(v),{a:"end",px:12}); } }
    o.day.forEach((k,i) => { const y = v => jb-(jb-jt)*Math.min(1,v/JM), v = o.J[i], r = o.raw[i];
      if (v != null) add("rect",{x:X(k)+.8,y:y(v),width:Math.max(1.5,bw-1.6),height:Math.max(1,jb-y(v)),fill:C.jam}); else if (r != null) add("rect",{x:X(k)+1.2,y:y(r),width:Math.max(1.5,bw-2.4),height:Math.max(1,jb-y(r)),fill:"none",stroke:C.jam,"stroke-width":1});
      const z = o.vol[i]; if (z != null) { const yy2 = vb-(vb-vt)*Math.min(1,z/VM); add("rect",{x:X(k)+.8,y:yy2,width:Math.max(1.5,bw-1.6),height:Math.max(1,vb-yy2),fill:"#c9ced9"}); if (z > VM) T(add,X(k)+bw/2,vt-4,pc(z),{a:"middle",px:12,fill:C.ink}); } });
    add("line",{x1:X(0)-.5,x2:X(0)-.5,y1:jt-6,y2:vb,stroke:C.ink,"stroke-width":1,"stroke-dasharray":"3 3",opacity:.7});
    for (const k of [-14,-7,0,7,14]) T(add,k === 14 ? x0+cw+4 : X(k)+bw/2,vb+17,k ? signed(k,0) : "day 0",{a:k === 14 ? "end" : "middle",px:12}); hits.push({x0,y0,bw,o}); });
  hover(el,s,(x,y) => { for (const {x0,y0,bw,o} of hits) { const i = Math.floor((x-x0)/bw); if (i < 0 || i > 28 || y < y0 || y > y0+block) continue; const j = o.J[i], r = o.raw[i]; return `<b>Day ${o.day[i] ? signed(o.day[i],0) : 0}</b><br>Jammed: ${j != null ? pc(j,1) : r != null ? pc(r,1)+" of very few aircraft" : "no data"}<br>Traffic: ${o.traffic[i] == null ? "no data" : pc(o.traffic[i])+" of normal"}<br>Brent volatility: ${o.vol[i] == null ? "market closed" : pc(o.vol[i])}`; } return null; }); }); }

/* ---------- start ---------- */
(async () => {
  M = await gunzip(D.M); P = new Int16Array((await gunzip(D.P)).buffer); NH = P.length/12;
  await Promise.all([400,500,600].map(w => document.fonts.load(font(20,w))));
  if (CLIP) { document.body.classList.add("clip"); const cv = $("#panel"); cv.width = cv.height = 1080; const c = cv.getContext("2d"); window.renderFrame = u => clipFrame(c,u); clipFrame(c,0); window.READY = true; return; }
  document.querySelectorAll("#zones button").forEach(b => b.onclick = () => { S.zone = b.dataset.z; document.querySelectorAll("#zones button").forEach(q => q.setAttribute("aria-pressed",q === b)); ask(); });
  document.querySelectorAll("#range button").forEach(b => b.onclick = () => { S.r = RANGES[b.dataset.r]; S.t = clamp(S.t,...S.r); document.querySelectorAll("#range button").forEach(q => q.setAttribute("aria-pressed",q === b)); ask(); });
  $("#play").onclick = () => play(!S.play); $("#day").oninput = e => setT(+e.target.value);
  const cv = $("#strips"); let down = false; const at = e => setT(ST.inv(e.clientX-cv.getBoundingClientRect().left));
  cv.addEventListener("pointerdown",e => { down = true; cv.setPointerCapture(e.pointerId); at(e); }); cv.addEventListener("pointermove",e => { if (down) at(e); }); cv.addEventListener("pointerup",() => down = false); cv.addEventListener("pointercancel",() => down = false);
  const mp = $("#map"); mp.addEventListener("pointermove",e => { const b = mp.getBoundingClientRect(), x = e.clientX-b.left, y = e.clientY-b.top; let k = null, m = G.r*G.r*1.6; for (const q of G.hx) { const d = (q.cx-x)**2+(q.cy-y)**2; if (d < m) { m = d; k = q; } }
    if (!k) { tip.hidden = true; return; } const v = M[Math.floor(S.t)*NH+k.h]; showTip(e,v === 255 ? "No aircraft" : v === 254 ? "Fewer than three aircraft" : `<b>${pc(DEC[v],DEC[v] < .1 ? 1 : 0)}</b> of aircraft degraded`); }); mp.addEventListener("pointerleave",() => tip.hidden = true);
  const re = [leadlag("#lead",R.leadlag),onsets("#ons")]; let to; addEventListener("resize",() => { clearTimeout(to); to = setTimeout(() => { for (const k in PATH) delete PATH[k]; render(); re.forEach(f => f()); },120); });
  render(); window.READY = true;
})();
