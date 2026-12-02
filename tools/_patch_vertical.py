import re
p = r'C:\Users\57124\Desktop\fes-app\index.html'
s = open(p, encoding='utf-8').read()

def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (s.count(a), a[:80])
    s = s.replace(a, b)

# ---------- CSS: 横型タイムテーブル用を縦型用に置換 ----------
i = s.index('#ttWrap{overflow:auto')
j = s.index('.nowItem{display:flex')
new_css = r'''#ttWrap{overflow:auto;position:relative;border-radius:12px;background:var(--card);height:74vh;min-height:420px;-webkit-overflow-scrolling:touch}
#tt{position:relative}
.ttHead{position:sticky;top:0;z-index:9;display:flex;height:40px}
.ttCorner{position:sticky;left:0;z-index:10;flex:none;width:44px;background:#23382f;border-right:1px solid var(--line);border-bottom:1px solid var(--line);font-size:9px;color:var(--sub);display:flex;align-items:center;justify-content:center}
.ttStage{flex:none;width:110px;background:var(--card2);border-right:1px solid var(--line);border-bottom:1px solid var(--line);font-size:10px;font-weight:bold;display:flex;align-items:center;justify-content:center;text-align:center;line-height:1.2;cursor:pointer;padding:0 3px}
.gridLine{position:absolute;left:0;right:0;border-top:1px solid var(--line)}
.gridLine.half{border-top:1px dashed #243a31}
.colLine{position:absolute;width:0;border-left:1px solid var(--line)}
.tcWrap{position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none;z-index:6}
.timecol{position:sticky;left:0;width:44px;height:100%;background:#1c2e27;border-right:1px solid var(--line);pointer-events:auto}
.hourLabel{position:absolute;right:4px;font-size:11px;color:var(--sub)}
.act{position:absolute;border-radius:8px;padding:3px 5px;font-size:12px;overflow:hidden;color:#fff;line-height:1.2;cursor:pointer}
.act b{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:var(--cl,2);line-clamp:var(--cl,2);overflow:hidden;word-break:break-word;padding-right:18px;font-size:12px}
.act i{display:block;font-style:normal;font-size:10px;opacity:.95;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.act .sp{color:#1ed760;font-weight:bold}
.act.now{outline:3px solid #fff;box-shadow:0 0 14px #fffa;z-index:2}
.act.past{opacity:.4}
.act .star{position:absolute;right:0;top:0;width:26px;height:26px;display:flex;align-items:center;justify-content:center;font-size:16px;color:#ffffffaa}
.act.fav .star{color:#ffe14d}
.act.fam{background:repeating-linear-gradient(45deg,#555,#555 8px,#666 8px,#666 16px)!important;color:#ddd;cursor:default}
#nowLine{position:absolute;left:0;height:2px;background:#ff3b3b;z-index:7;pointer-events:none;width:100%}
#nowTag{position:sticky;left:0;display:block;width:max-content;margin-top:-8px;background:#ff3b3b;color:#fff;font-size:10px;font-weight:bold;padding:1px 5px;border-radius:0 6px 6px 0}
'''
s = s[:i] + new_css + s[j:]

# ---------- JS: 定数 ----------
rep('const LABEL=84, ROWH=78, HEADH=22;', 'const LABEL=44, COLW=110, HEADH=40, PXM=2.2;   // 時間軸の幅 / 1ステージの列幅 / ヘッダ高 / 1分あたりpx\nconst GENRE_SHORT={ELECTRONIC:"ELECTRO",TBD:"未確認"};')

# ---------- JS: renderTT を置換 ----------
a = s.index('function renderTT(){')
b = s.index('function nowAndNext(')
new_fn = r'''function renderTT(){
  renderGenreChips();
  const d=day(), tt=$("#tt"), s=d.start*60, e=d.end*60;
  const W=LABEL+STAGES.length*COLW, H=HEADH+(e-s)*PXM;
  tt.style.width=W+"px"; tt.style.height=H+"px";
  let h=`<div class="ttHead"><div class="ttCorner">HKT</div>${STAGES.map((st,i)=>`<div class="ttStage" data-stage="${i}">${st} 📍</div>`).join("")}</div>`;
  for(let m=s;m<=e;m+=30) h+=`<div class="gridLine${m%60?" half":""}" style="top:${HEADH+(m-s)*PXM}px"></div>`;
  STAGES.forEach((_,i)=>{h+=`<div class="colLine" style="left:${LABEL+i*COLW}px;top:${HEADH}px;height:${H-HEADH}px"></div>`});
  let tc="";
  for(let m=s;m<=e;m+=60) tc+=`<div class="hourLabel" style="top:${HEADH+(m-s)*PXM+2}px">${fmt(m)}</div>`;
  h+=`<div class="tcWrap"><div class="timecol">${tc}</div></div>`;
  let shown=0;
  SLOTS[d.id].forEach(x=>{
    const fam=x.g==="FAMILY";
    if(!fam&&!activeGenres.has(x.g)) return;
    if(favOnly&&(fam||!favs.has(slotKey(d.id,x)))) return;
    shown++;
    const hh=(x.b-x.a)*PXM-2, lines=hh>=112?4:hh>=86?3:2;
    const left=LABEL+x.s*COLW+2, top=HEADH+(x.a-s)*PXM+1, k=slotKey(d.id,x);
    const gl=(GENRE_SHORT[x.g]||x.g)+(x.c?" · "+x.c:"");
    h+=`<div class="act${fam?" fam":""}${favs.has(k)?" fav":""}" data-k="${k}" data-s="${x.a}" data-e="${x.b}" ${fam?"":`data-url="${esc(spotifyUrl(x))}" title="${esc(x.name)} — Spotifyで開く${x.sg.length?"（"+esc(x.sg.slice(0,3).join(", "))+"）":""}"`}
      style="left:${left}px;width:${COLW-4}px;top:${top}px;height:${hh}px;--cl:${lines};background:${GENRES[x.g]||"#555"}">
      <b>${esc(x.name)}</b><i>${fmt(x.a)}-${fmt(x.b)}${fam?"":' <span class="sp">♫</span>'}</i>${fam?"":`<i>${esc(gl)}</i><span class="star">${favs.has(k)?"★":"☆"}</span>`}</div>`;
  });
  h+=`<div id="nowLine"><span id="nowTag"></span></div>`;
  tt.innerHTML=h;
  const fn=$("#favNote");
  if(favOnly&&shown===0){
    const others=DAYS.filter(o=>o.id!==d.id&&favCount(o.id)>0).map(o=>o.label+" "+favCount(o.id)+"件");
    fn.style.display="block";
    fn.innerHTML=favCount(d.id)===0?"この日（"+d.label+"）に☆をつけたアクトはありません。"+(others.length?"<br>他の日の☆: "+others.join(" / "):"")+"<br>☆は「お気に入りのみ」をOFFにして、アクト右上の☆をタップすると付けられます。":"ジャンルの絞り込みで、☆のアクトが全て隠れています。";
  }else fn.style.display="none";
  tt.querySelectorAll(".act:not(.fam)").forEach(el=>{
    el.onclick=()=>window.open(el.dataset.url,"_blank","noopener");
    el.querySelector(".star").onclick=ev=>{
      ev.stopPropagation();
      const k=el.dataset.k; favs.has(k)?favs.delete(k):favs.add(k);
      localStorage.setItem("cf26favs",JSON.stringify([...favs]));
      if(favOnly){renderTT();return}
      el.classList.toggle("fav"); ev.currentTarget.textContent=favs.has(k)?"★":"☆"; renderGenreChips();
    };
  });
  tt.querySelectorAll(".ttStage").forEach(el=>el.onclick=()=>{goTab("map");setTimeout(()=>focusStage(+el.dataset.stage),120)});
  updateNow();
}

'''
s = s[:a] + new_fn + s[b:]

# ---------- JS: updateNow の「いま」線 ----------
rep('''  if(n===null||n<s||n>e){line.style.display="none"}
  else{
    line.style.display="block";
    line.style.left=(LABEL+(n-s)*2.4)+"px";
    line.dataset.t=fmt(n);
    if(scroll) $("#ttWrap").scrollLeft=Math.max(0,LABEL+(n-s)*2.4-$("#ttWrap").clientWidth/2);
  }''', '''  if(n===null||n<s||n>e){line.style.display="none"}
  else{
    line.style.display="block";
    const y=HEADH+(n-s)*PXM;
    line.style.top=(y-1)+"px";
    $("#nowTag").textContent=fmt(n);
    if(scroll) $("#ttWrap").scrollTop=Math.max(0,y-$("#ttWrap").clientHeight/3);
  }''')

# ---------- 日付タブ切替時のスクロール位置 ----------
rep('$("#ttWrap").scrollLeft=0;updateNow(true)', '$("#ttWrap").scrollTo(0,0);updateNow(true)')

# ---------- バナー: 固定文言（選んだタブで変わらない） ----------
rep('''  $("#dayBanner").innerHTML=hit?"":`<div class="banner">今日（香港 ${today}）は開催日ではないため、${t_ago(today)}の ${day().label} を表示しています。</div>`;
}
const t_ago=t=>t<DAYS[0].date?"開催前なので初日":"開催終了後なので最終日";''', '''  const first=DAYS[0], last=DAYS[DAYS.length-1];
  $("#dayBanner").innerHTML=hit?"":`<div class="banner">${today<first.date?`開催前のため、最初は初日（${first.label}）を表示しています。`:`開催終了後のため、最初は最終日（${last.label}）を表示しています。`}他の日は上のタブで切り替えられます。</div>`;
}''')

# ---------- 説明文 ----------
rep('ステージ名をタップ → 地図で場所を表示。<br>', 'ステージ名（上の見出し）をタップ → 地図で場所を表示。縦にスクロールで時間、横にスクロールでステージが動きます。<br>')
open(p, 'w', encoding='utf-8').write(s)
print('patched', len(s))
