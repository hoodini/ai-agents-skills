# Builds cover-studio.html: the cover studio in the Neon Studio look (design system v5).
# One photo -> AI cutout in the browser -> the headline behind the subject, Hebrew first, every social format.
# The page is one self-contained file: fonts are embedded, no logo or likeness is.
import base64, sys
sys.stdout.reconfigure(encoding="utf-8")
def b64(p): return base64.b64encode(open(p, "rb").read()).decode()

HTML = r'''<!doctype html><html lang="en"><head><meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>YUV Cover Studio: the headline behind your subject</title>
<meta property="og:title" content="YUV Cover Studio"/>
<meta property="og:description" content="Covers for Reels, TikTok, YouTube, X and LinkedIn: the headline behind your subject, AI cutout in the browser, Hebrew first."/>
<link href="https://fonts.googleapis.com/css2?family=Assistant:wght@400;600;700&family=Inter:wght@400;500;600&family=Inter+Tight:wght@500&display=swap" rel="stylesheet">
<style>
@font-face{font-family:"AntonX";src:url(data:font/woff2;base64,__ANTON__) format("woff2");}
@font-face{font-family:"TitleHe";font-weight:700;src:url(data:font/woff2;base64,__KHE__) format("woff2");unicode-range:U+0590-05FF,U+FB1D-FB4F;}
@font-face{font-family:"TitleHe";font-weight:700;src:url(data:font/woff2;base64,__KLA__) format("woff2");unicode-range:U+0000-0040,U+005B-0060,U+007B-00FF,U+2000-206F;}
@font-face{font-family:"TitleHe";font-weight:700;src:url(data:font/woff2;base64,__ANTON__) format("woff2");unicode-range:U+0041-005A,U+0061-007A;size-adjust:69.8%;}
@font-face{font-family:"LabelX";font-weight:800;src:url(data:font/woff2;base64,__AHE__) format("woff2");unicode-range:U+0590-05FF,U+FB1D-FB4F;}
@font-face{font-family:"LabelX";font-weight:800;src:url(data:font/woff2;base64,__ALA__) format("woff2");unicode-range:U+0000-00FF,U+2000-206F;}
:root{--bg:#08080C;--panel:#14141B;--panel2:#1D1D26;--line:rgba(255,255,255,.1);--muted:#B9B9C9;--cyan:#17BCCF;--cyan2:#5DE1EE;--violet2:#7A6BFF;--neon:linear-gradient(90deg,#17BCCF,#7A6BFF);}
*{margin:0;padding:0;box-sizing:border-box;}
body{font-family:Inter,Assistant,system-ui,sans-serif;background:var(--bg);color:#fff;min-height:100vh;display:flex;overflow:hidden;}
#side{width:400px;flex:none;height:100vh;overflow-y:auto;padding:24px 20px 40px;background:var(--bg);border-right:1px solid var(--line);}
#side::-webkit-scrollbar{width:6px}#side::-webkit-scrollbar-thumb{background:var(--panel2);border-radius:99px}
#stage{flex:1;min-width:0;display:flex;align-items:center;justify-content:center;padding:28px;background:radial-gradient(60% 50% at 85% 10%,rgba(23,188,207,.12),transparent 70%),radial-gradient(90% 60% at 50% 112%,rgba(42,34,150,.6),transparent 72%),var(--bg);}
#cv{max-height:92vh;max-width:100%;border-radius:16px;outline:1px solid var(--line);}
h1{font:500 30px/.96 "Inter Tight",Inter,sans-serif;letter-spacing:-.045em;}
.sub{font-size:13px;color:var(--muted);margin:8px 0 20px;}
.tabs{display:flex;background:var(--panel);border-radius:999px;padding:4px;margin-bottom:16px;}
.tabs button{flex:1;padding:10px;border:0;border-radius:999px;cursor:pointer;font:600 13px Inter,Assistant,sans-serif;color:var(--muted);background:none;}
.tabs button.on{background:#fff;color:#0E0E14;}
.card{background:var(--panel);border-radius:16px;padding:16px;margin-bottom:12px;}
.card h3{font:600 14px Inter,Assistant,sans-serif;color:var(--cyan2);margin-bottom:12px;}
label{display:block;font-size:12px;color:var(--muted);margin:12px 0 6px;}
input[type=text],select,textarea{width:100%;padding:11px 16px;background:var(--panel2);border:1px solid var(--line);color:#fff;border-radius:999px;font:500 14px Inter,Assistant,sans-serif;}
textarea{height:170px;border-radius:16px;line-height:1.55;font-size:12px;margin-top:12px;}
:focus-visible{outline:2px solid var(--cyan2);outline-offset:2px;}
input[type=range]{-webkit-appearance:none;width:100%;height:4px;border-radius:99px;background:var(--neon);}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:18px;height:18px;border-radius:50%;background:#fff;cursor:pointer;}
.row{display:flex;gap:12px;}.row>*{flex:1;min-width:0;}
.fmt{display:flex;flex-wrap:wrap;gap:6px;}
.fmt button{padding:8px 13px;border-radius:999px;background:var(--panel2);border:1px solid transparent;font:600 12px Inter,sans-serif;cursor:pointer;color:var(--muted);}
.fmt button.on{color:#fff;border-color:var(--cyan2);}
.toggle{display:flex;align-items:center;justify-content:space-between;font-size:13px;color:#fff;padding:8px 0;}
.tg{width:42px;height:24px;border:0;border-radius:99px;background:#3A3A48;position:relative;cursor:pointer;transition:background .2s;flex:none;}
.tg::after{content:"";position:absolute;width:18px;height:18px;border-radius:50%;background:#fff;top:3px;left:3px;transition:left .2s;}
.tg.on{background:var(--cyan);}.tg.on::after{left:21px;}
.btn{width:100%;padding:14px;margin-top:10px;border:0;border-radius:999px;cursor:pointer;font:600 14px Inter,Assistant,sans-serif;color:#fff;background:var(--panel2);}
.btn:hover{background:#2A2A36;}.btn:disabled{opacity:.45;cursor:default;}
.btn.main{background:#fff;color:#0E0E14;}.btn.main:hover{background:#F3F3F7;}
.up{width:100%;border:1.5px dashed rgba(255,255,255,.25);border-radius:16px;padding:20px;text-align:center;font:500 13px Inter,Assistant,sans-serif;color:var(--muted);cursor:pointer;background:none;}
.up:hover{border-color:var(--cyan2);color:#fff;}.up b{color:#fff;display:block;margin-bottom:4px;}
#status{font-size:12px;color:var(--cyan2);min-height:16px;margin-top:8px;text-align:center;}
small{color:var(--muted);font-size:12px;display:block;margin-top:8px;line-height:1.5;}small button{all:unset;cursor:pointer;color:var(--cyan2);text-decoration:underline;}
.hide{display:none!important;}
@media(max-width:820px){body{flex-direction:column;overflow:auto;}#side{width:100%;height:auto;border-right:0;order:2;}#stage{padding:16px;order:1;}#cv{max-height:62vh;}}
@media(prefers-reduced-motion:reduce){*{transition:none!important;}}
</style></head><body>
<div id="side">
  <h1>YUV Cover Studio</h1><div class="sub">The headline goes behind your subject. Hebrew first.</div>
  <div class="tabs"><button id="tabS" class="on" onclick="tab('S')">Studio</button><button id="tabP" onclick="tab('P')">AI prompts</button></div>
  <div id="paneS">
    <div class="card"><h3>Format</h3><div class="fmt" id="fmt"></div></div>
    <div class="card"><h3>Your image</h3>
      <button class="up" onclick="$('file').click()"><b>Upload one photo</b>It stays in your browser</button>
      <input type="file" id="file" accept="image/*" class="hide" onchange="onPhoto(this)">
      <button class="btn" id="magicBtn" onclick="magic()" disabled>Cut out the subject</button>
      <div id="status" role="status"></div>
      <div class="toggle">Photo as background <button class="tg on" id="tgBG" role="switch" aria-checked="true" aria-label="Photo as background" onclick="tog(this);draw()"></button></div>
      <div class="row"><div><label for="cutH">Subject size</label><input type="range" id="cutH" min="20" max="100" value="56" oninput="draw()"></div><div><label for="cutX">Left / right</label><input type="range" id="cutX" min="-40" max="40" value="0" oninput="draw()"></div><div><label for="cutY">Lift</label><input type="range" id="cutY" min="0" max="60" value="0" oninput="draw()"></div></div>
      <label for="bgsel">Light on the stage</label>
      <select id="bgsel" onchange="draw()"><option value="both">Cyan and violet</option><option value="cyan">Cyan from the right</option><option value="violet">Violet from the left</option></select>
      <small>Already have a cutout? <button onclick="$('cutfile').click()">Upload a transparent PNG</button></small>
      <input type="file" id="cutfile" accept="image/png,image/webp" class="hide" onchange="loadCut(this)">
    </div>
    <div class="card"><h3>Headline</h3>
      <label for="pre">Setup line (small)</label><input type="text" id="pre" value="לראות את" oninput="draw()" dir="auto">
      <label for="l1">Line 1. Put *stars* around the one gradient word</label><input type="text" id="l1" value="*העולם*" oninput="draw()" dir="auto">
      <label for="l2">Line 2</label><input type="text" id="l2" value="מלמעלה" oninput="draw()" dir="auto">
      <div class="toggle">Behind the subject <button class="tg on" id="bh" role="switch" aria-checked="true" aria-label="Behind the subject" onclick="tog(this);draw()"></button></div>
      <div class="row"><div><label for="hs">Size</label><input type="range" id="hs" min="40" max="100" value="100" oninput="draw()"></div><div><label for="stretch">Taller letters</label><input type="range" id="stretch" min="100" max="160" value="100" oninput="draw()"></div><div><label for="y1">Up / down</label><input type="range" id="y1" min="4" max="75" value="20" oninput="draw()"></div></div>
      <label for="lf">Punch line in front</label><input type="text" id="lf" value="" oninput="draw()" dir="auto" placeholder="1-2 words, or empty">
      <div class="row"><div><label for="yf">Punch up / down</label><input type="range" id="yf" min="40" max="92" value="68" oninput="draw()"></div><div><label for="sf">Punch size</label><input type="range" id="sf" min="40" max="160" value="95" oninput="draw()"></div></div>
    </div>
    <div class="card"><h3>Signature</h3>
      <div class="toggle">Show series tag and signature <button class="tg on" id="tgBrand" role="switch" aria-checked="true" aria-label="Show series tag and signature" onclick="tog(this);draw()"></button></div>
      <div class="row"><div><label for="tag">Series tag</label><input type="text" id="tag" value="BLENDER" oninput="draw()" dir="auto"></div><div><label for="handle">Signature</label><input type="text" id="handle" value="YUV.AI" oninput="draw()"></div></div>
      <small><button onclick="$('logofile').click()">Add your logo</button></small>
      <input type="file" id="logofile" accept="image/*" class="hide" onchange="loadLogo(this)">
      <div class="toggle">Show the grid-safe area <button class="tg" id="tgGuide" role="switch" aria-checked="false" aria-label="Show the grid-safe area" onclick="tog(this);draw()"></button></div>
    </div>
    <button class="btn main" onclick="exportPNG()">Export PNG</button>
    <button class="btn" onclick="demo()">Load the demo</button>
  </div>
  <div id="paneP" class="hide">
    <div class="card"><h3>Scene prompt</h3>
      <label for="eng">Engine</label><select id="eng"><option>GPT Image</option><option>Nano Banana</option><option>Midjourney</option><option>Flux</option></select>
      <label for="pSeries">Shot</label><select id="pSeries"><option value="hero">Hero, low angle</option><option value="portrait">Portrait, side light</option></select>
      <label for="pSub">Subject</label><input type="text" id="pSub" value="a blue-and-gold macaw">
      <label for="pAct">Action</label><input type="text" id="pAct" value="banking hard towards the camera, wings wide open">
      <label for="pEnv">Place</label><input type="text" id="pEnv" value="a dark film studio with light haze">
      <label for="pProp">Something crossing the frame, blurred</label><input type="text" id="pProp" value="a few loose feathers">
      <button class="btn main" onclick="genPrompt()">Write the prompt</button>
      <textarea id="pOut" aria-label="Prompt"></textarea>
      <button class="btn" onclick="navigator.clipboard.writeText($('pOut').value)">Copy</button>
      <small>The scene is generated without any text. Upload it here, cut out the subject and type the headline, so the letters are always exact, in Hebrew too. For a real person, attach their own photos.</small>
    </div>
  </div>
</div>
<div id="stage"><canvas id="cv" role="img" aria-label="Cover preview"></canvas></div>

<script>
const FMTS=[["Reel / TikTok",1080,1920,"reel"],["Post 4:5",1080,1350,""],["Square",1080,1080,""],["YouTube",1280,720,""],["Link card",1200,630,""],["YT banner",2560,1440,"yt"],["X header",1500,500,""],["LinkedIn",1584,396,""],["Facebook",820,312,""]];
const cv=document.getElementById("cv"),X=cv.getContext("2d");
const S={bg:null,bgBlob:null,cut:null,logo:null,fi:0};
const $=id=>document.getElementById(id);
const heb=t=>/[֐-׿]/.test(t);
const on=el=>el.classList.contains("on");
function tog(el){el.setAttribute("aria-checked",el.classList.toggle("on"));}
function tab(t){$("paneS").classList.toggle("hide",t!="S");$("paneP").classList.toggle("hide",t!="P");$("tabS").classList.toggle("on",t=="S");$("tabP").classList.toggle("on",t=="P");}
// format pills
const fmtBox=$("fmt");FMTS.forEach((f,i)=>{const d=document.createElement("button");d.textContent=f[0];if(i==0)d.classList.add("on");
 d.onclick=()=>{S.fi=i;[...fmtBox.children].forEach(c=>c.classList.remove("on"));d.classList.add("on");setSize();draw();};fmtBox.appendChild(d);});
function setSize(){const f=FMTS[S.fi];cv.width=f[1];cv.height=f[2];}
function onPhoto(inp){const f=inp.files[0];if(!f)return;S.bgBlob=f;const img=new Image();
 img.onload=()=>{S.bg=img;S.cut=null;$("magicBtn").disabled=false;$("status").textContent="Photo loaded. Now cut out the subject.";draw();};
 img.src=URL.createObjectURL(f);}
function loadCut(inp){const f=inp.files[0];if(!f)return;const img=new Image();img.onload=()=>{S.cut=img;draw();};img.src=URL.createObjectURL(f);}
function loadLogo(inp){const f=inp.files[0];if(!f)return;const img=new Image();img.onload=()=>{S.logo=img;draw();};img.src=URL.createObjectURL(f);}
async function magic(){
 if(!S.bgBlob)return;$("magicBtn").disabled=true;
 try{
  $("status").textContent="Loading the AI model. The first time takes up to a minute.";
  const mod=await import("https://cdn.jsdelivr.net/npm/@imgly/background-removal@1.5.5/+esm");
  const out=await mod.removeBackground(S.bgBlob,{progress:(k,c,t)=>{$("status").textContent="Cutting out: "+Math.round(c/Math.max(t,1)*100)+"%";}});
  const img=new Image();img.onload=()=>{S.cut=img;$("status").textContent="Done. The headline is behind the subject.";draw();};
  img.src=URL.createObjectURL(out);
 }catch(e){$("status").textContent="The cutout failed ("+e.message+"). Upload a transparent PNG instead.";console.error(e);}
 $("magicBtn").disabled=false;}
function demo(){S.bg=null;S.cut=null;S.bgBlob=null;const img=new Image();
 $("cutH").value=42;$("cutY").value=21;$("cutX").value=0;img.onload=()=>{S.cut=img;draw();};img.src="data:image/webp;base64,__DEMO__";}
function coverFit(img,W,H){const r=Math.max(W/img.width,H/img.height);return[(W-img.width*r)/2,(H-img.height*r)/2,img.width*r,img.height*r];}
// ---- type: every line fills the column; one *word* gets the gradient
const parts=t=>t.split(/(\*[^*]+\*)/).filter(Boolean).map(p=>/^\*.+\*$/.test(p)?[p.slice(1,-1),1]:[p,0]);
const plain=t=>t.replace(/\*/g,"");
function font(t,s){return heb(t)?"700 "+s+"px TitleHe":"400 "+s+"px AntonX";}
const up=t=>t.toUpperCase();
function ink(c,t){const m=c.measureText(t);return m.actualBoundingBoxAscent+m.actualBoundingBoxDescent;}
// draws one line with its top at y, returns the height it used
function line(c,raw,y,max,colW,gradOK){const t=plain(raw);if(!t.trim())return 0;const W=cv.width,st=+$("stretch").value/100,he=heb(t);
 let s=max;c.font=font(t,s);const w=c.measureText(up(t)).width;if(w>colW)s=Math.floor(s*colW/w);c.font=font(t,s);
 c.save();c.textBaseline="alphabetic";c.textAlign="left";c.direction=he?"rtl":"ltr";
 const h=ink(c,up(t)),m=c.measureText(up(t)),asc=m.actualBoundingBoxAscent;const tot=m.width;
 c.translate(W/2,y+asc*st);c.scale(1,st);let x=he?tot/2:-tot/2;c.textAlign=he?"right":"left";
 for(const[p,g]of parts(raw)){const pw=c.measureText(up(p)).width;const l=he?x-pw:x;
  if(g&&gradOK){const G=c.createLinearGradient(l,0,l+pw,0);G.addColorStop(0,"#17BCCF");G.addColorStop(1,"#7A6BFF");c.fillStyle=G;}else c.fillStyle="#fff";
  c.fillText(up(p),x,0);x+=he?-pw:pw;}
 c.restore();return h*st;}
function title(c){const W=cv.width,H=cv.height,tall=H>=W,u=Math.min(W,H)/1080,k=+$("hs").value/100;let y=H*$("y1").value/100;
 const pre=$("pre").value,both=[$("l1").value,$("l2").value];
 if(pre.trim())y+=line(c,pre,y,(heb(pre)?118:74)*u*(tall?1:.85),W*.9,false)+34*u;
 const max=H*(tall?.27:.46)*k*(both.every(v=>v.trim())&&!tall?.62:1);let used=0;
 for(const t of both){const star=/\*[^*]+\*/.test(t);const h=line(c,t,y,max,W*.9*k,!used);if(star)used=1;if(h)y+=h+38*u;}}
function glow(x,y,r,col,al,sx=1){const W=cv.width,H=cv.height;X.save();X.translate(W*x,H*y);X.scale(sx,1);const g=X.createRadialGradient(0,0,0,0,0,H*r);g.addColorStop(0,`rgba(${col},${al})`);g.addColorStop(1,`rgba(${col},0)`);X.fillStyle=g;X.fillRect(-W*3,-H*3,W*6,H*6);X.restore();}
function draw(){
 const W=cv.width,H=cv.height,tall=H>=W,u=Math.min(W,H)/1080,L=$("bgsel").value,photo=on($("tgBG"))&&S.bg;
 X.globalAlpha=1;X.fillStyle="#08080C";X.fillRect(0,0,W,H);
 if(photo){const[x,y,w,h]=coverFit(S.bg,W,H);X.drawImage(S.bg,x,y,w,h);
  const g=X.createLinearGradient(0,H,0,0);g.addColorStop(0,"rgba(30,24,112,.92)");g.addColorStop(.26,"rgba(16,14,56,.8)");g.addColorStop(.48,"rgba(8,8,12,.5)");g.addColorStop(.7,"rgba(8,8,12,.12)");g.addColorStop(1,"rgba(8,8,12,.3)");X.fillStyle=g;X.fillRect(0,0,W,H);
  if(S.cut&&on($("bh"))){X.fillStyle="rgba(8,8,12,.38)";X.fillRect(0,0,W,H);}}
 else{const sx=W/H*1.1;if(L!="violet")glow(.84,.2,.42,"23,188,207",.24,Math.max(.7,sx));if(L!="cyan")glow(.1,.4,.4,"122,107,255",.28,Math.max(.7,sx));glow(.5,1.08,.62,"42,34,150",.85,Math.max(1,sx*1.3));}
 if(on($("bh")))title(X);
 if(S.cut){const hh=H*$("cutH").value/100,w=S.cut.width*hh/S.cut.height,lift=H*$("cutY").value/100;
  X.drawImage(S.cut,W/2-w/2+W*$("cutX").value/100,H-hh-lift,w,hh);
  if(!lift){const g=X.createLinearGradient(0,H,0,H*.76);g.addColorStop(0,"rgba(33,27,120,.95)");g.addColorStop(.5,"rgba(33,27,120,.5)");g.addColorStop(1,"rgba(33,27,120,0)");X.fillStyle=g;X.fillRect(0,0,W,H);}}
 if(!on($("bh")))title(X);
 const lf=$("lf").value;if(lf.trim())line(X,plain(lf),H*$("yf").value/100,(heb(lf)?200:130)*u*$("sf").value/100,W*.9,false);
 if(on($("tgBrand"))){const reel=FMTS[S.fi][3]=="reel",top=reel?285/1920*H+12*u:H*.055,bot=H-(reel?285/1920*H+18*u:H*.05);
  const tg=$("tag").value.trim();X.direction=heb(tg)?"rtl":"ltr";X.textBaseline="middle";
  if(tg){const fs=30*u;X.font="800 "+fs+"px LabelX";const tw=X.measureText(tg).width;X.fillStyle="rgba(20,20,27,.72)";X.strokeStyle="rgba(255,255,255,.18)";X.lineWidth=1.5;rr(X,W*.06,top,tw+fs*1.6,fs*1.95,fs*.97);X.fill();X.stroke();X.fillStyle="#fff";X.textAlign="center";X.fillText(tg,W*.06+(tw+fs*1.6)/2,top+fs);}
  const sg=$("handle").value.trim(),fs=32*u;X.direction="ltr";X.font="800 "+fs+"px LabelX";X.letterSpacing=(fs*.2)+"px";
  const sw=sg?X.measureText(sg).width-fs*.2:0,lh=64*u,lw=S.logo?S.logo.width*lh/S.logo.height:0,gap=S.logo&&sg?14*u:0;let x=W/2-(sw+lw+gap)/2;
  if(S.logo){X.drawImage(S.logo,x,bot-fs/2-lh/2,lw,lh);x+=lw+gap;}
  X.textAlign="left";X.fillStyle="#fff";if(sg)X.fillText(sg,x,bot-fs/2);X.letterSpacing="0px";}
 if(on($("tgGuide"))){X.strokeStyle="#5DE1EE";X.lineWidth=2;X.setLineDash([14,10]);const g=FMTS[S.fi][3];
  if(g=="reel")X.strokeRect(1,(H-1350*H/1920)/2,W-2,1350*H/1920);if(g=="yt")X.strokeRect((W-1546)/2,(H-423)/2,1546,423);X.setLineDash([]);}
}
function rr(c,x,y,w,h,r){c.beginPath();c.moveTo(x+r,y);c.arcTo(x+w,y,x+w,y+h,r);c.arcTo(x+w,y+h,x,y+h,r);c.arcTo(x,y+h,x,y,r);c.arcTo(x,y,x+w,y,r);c.closePath();}
function exportPNG(){const g=on($("tgGuide"));if(g)tog($("tgGuide"));draw();
 cv.toBlob(b=>{const a=document.createElement("a");a.href=URL.createObjectURL(b);
  a.download="yuv-cover-"+FMTS[S.fi][0].split(" ")[0].toLowerCase()+"-"+plain($("l2").value||$("l1").value||"x").replace(/\s+/g,"-")+".png";a.click();
  if(g)tog($("tgGuide"));draw();});}
function genPrompt(){
 const e=$("eng").value,sub=$("pSub").value,act=$("pAct").value,env=$("pEnv").value,prop=$("pProp").value;
 const light="near-black background, electric cyan rim light from one side and deep blue-violet light from behind, soft violet bokeh, neutral white key light on the subject, natural colours on the subject";
 const shot=$("pSeries").value=="hero"?`low-angle hero shot of ${sub}, ${act}, ${env}, the subject large in the lower two thirds of the frame, ${prop} crossing the foreground out of focus`:`close cinematic portrait of ${sub}, ${act}, ${env}, side key light, the subject centred in the lower two thirds of the frame, ${prop} out of focus in the foreground`;
 const core=`${shot}. ${light}. Clean empty dark space in the upper third for a headline. Photoreal, sharp subject, shallow depth of field. No text, no letters, no logos, no pink or magenta light, no gold or orange light.`;
 $("pOut").value=e=="Midjourney"?core.replace(/ No text.*$/,"")+" --no text, letters, logo, pink, magenta, gold --ar 9:16 --style raw":"Vertical 9:16 image. "+core;}
setSize();Promise.all([["700 80px TitleHe","אבג A1"],["400 80px AntonX","ABC"],["800 30px LabelX","אבג ABC"]].map(([f,t])=>document.fonts.load(f,t))).then(demo);
</script></body></html>'''

html = (HTML.replace("__ANTON__", b64("fonts/Anton-Regular.woff2"))
            .replace("__KHE__", b64("fonts/Karantina-700-hebrew.woff2"))
            .replace("__KLA__", b64("fonts/Karantina-700-latin.woff2"))
            .replace("__AHE__", b64("fonts/Assistant-800-hebrew.woff2"))
            .replace("__ALA__", b64("fonts/Assistant-800-latin.woff2"))
            .replace("__DEMO__", b64("assets/demo-cutout.webp")))
open("cover-studio.html", "w", encoding="utf-8").write(html)
print("cover-studio.html:", round(len(html)/1024), "KB")
