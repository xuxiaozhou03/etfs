// ETF Research Web UI: dependency-free, testable ES module.
export function parseCsv(input) {
  const rows = [];
  let row = [], field = "", quoted = false;
  const s = String(input ?? "").replace(/^\uFEFF/, "");
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (quoted) {
      if (ch === '"' && s[i + 1] === '"') { field += '"'; i++; }
      else if (ch === '"') quoted = false;
      else field += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === ",") { row.push(field); field = ""; }
    else if (ch === "\n") { row.push(field.replace(/\r$/, "")); rows.push(row); row = []; field = ""; }
    else field += ch;
  }
  if (field.length || row.length) { row.push(field.replace(/\r$/, "")); rows.push(row); }
  if (!rows.length) return [];
  const headers = rows.shift().map(x => x.trim());
  return rows.filter(r => r.some(x => x !== "")).map(r =>
    Object.fromEntries(headers.map((h, i) => [h, r[i] === "" || r[i] == null ? null : r[i]]))
  );
}

export function buildChartSvg(rows, { width = 960, height = 430, limit = 180 } = {}) {
  const data = rows.slice(-limit).map(r => ({
    date: r.trade_date || r.week_end_trade_date || r.week_label || "",
    open: r.open == null || r.open === "" ? NaN : Number(r.open),
    high: r.high == null || r.high === "" ? NaN : Number(r.high),
    low: r.low == null || r.low === "" ? NaN : Number(r.low),
    close: r.close == null || r.close === "" ? NaN : Number(r.close),
    volume: r.volume == null || r.volume === "" ? 0 : Number(r.volume),
    upper: r.boll_upper == null || r.boll_upper === "" ? NaN : Number(r.boll_upper),
    mid: r.boll_mid == null || r.boll_mid === "" ? NaN : Number(r.boll_mid),
    lower: r.boll_lower == null || r.boll_lower === "" ? NaN : Number(r.boll_lower)
  })).filter(r => Number.isFinite(r.close));
  if (!data.length) return '<div class="empty">暂无可绘制的行情数据</div>';
  const values = data.flatMap(d => [d.low,d.high,d.close,d.upper,d.mid,d.lower]).filter(Number.isFinite);
  let min=Math.min(...values), max=Math.max(...values);
  if(min===max){min-=1;max+=1;}
  const pad={l:62,r:18,t:22,b:34}, volumeHeight=76, gap=18;
  const priceHeight=height-pad.t-pad.b-volumeHeight-gap, plotWidth=width-pad.l-pad.r;
  const x=i=>pad.l+(data.length<2?plotWidth/2:i*plotWidth/(data.length-1));
  const y=v=>pad.t+(max-v)*priceHeight/(max-min);
  const volumeTop=pad.t+priceHeight+gap, maxVolume=Math.max(1,...data.map(d=>Number.isFinite(d.volume)?d.volume:0));
  const volumeY=v=>volumeTop+volumeHeight-Math.max(0,v)/maxVolume*(volumeHeight-8);
  const step=plotWidth/Math.max(1,data.length-1), bodyWidth=Math.max(2,Math.min(10,step*.68));
  const grid=Array.from({length:5},(_,i)=>{
    const v=min+(max-min)*i/4, yy=y(v);
    return '<line x1="'+pad.l+'" y1="'+yy+'" x2="'+(width-pad.r)+'" y2="'+yy+'" class="gridline"/><text x="'+(pad.l-9)+'" y="'+(yy+4)+'" text-anchor="end" class="axis">'+v.toFixed(3)+'</text>';
  }).join("");
  const ticks=[0,Math.floor((data.length-1)/2),data.length-1].filter((v,i,a)=>a.indexOf(v)===i).map(i=>'<text x="'+x(i)+'" y="'+(height-8)+'" text-anchor="middle" class="axis">'+escapeXml(data[i].date)+'</text>').join("");
  const candles=data.map((d,i)=>{
    const up=Number.isFinite(d.open)&&d.close>=d.open, cls=up?"candle-up":"candle-down";
    const open=Number.isFinite(d.open)?d.open:d.close, high=Number.isFinite(d.high)?d.high:Math.max(open,d.close), low=Number.isFinite(d.low)?d.low:Math.min(open,d.close);
    const top=Math.min(y(open),y(d.close)), bodyH=Math.max(1.2,Math.abs(y(open)-y(d.close)));
    return '<line x1="'+x(i)+'" y1="'+y(high)+'" x2="'+x(i)+'" y2="'+y(low)+'" class="'+cls+'-wick"/>'+
      '<rect x="'+(x(i)-bodyWidth/2)+'" y="'+top+'" width="'+bodyWidth+'" height="'+bodyH+'" class="'+cls+'"/>'+
      '<rect x="'+(x(i)-bodyWidth/2)+'" y="'+volumeY(d.volume)+'" width="'+bodyWidth+'" height="'+Math.max(1,volumeTop+volumeHeight-volumeY(d.volume))+'" class="'+cls+'-volume"/>';
  }).join("");
  const path=key=>{let active=false;return data.map((d,i)=>{if(!Number.isFinite(d[key])){active=false;return "";}const cmd=(active?"L":"M")+x(i).toFixed(2)+","+y(d[key]).toFixed(2);active=true;return cmd;}).filter(Boolean).join(" ");};
  const line=(key,cls)=>'<path d="'+path(key)+'" class="'+cls+'"/>';
  return '<svg class="price-svg candle-svg" role="img" aria-label="OHLC蜡烛图、BOLL通道和成交量" viewBox="0 0 '+width+' '+height+'" preserveAspectRatio="xMidYMid meet">'+grid+
    '<line x1="'+pad.l+'" y1="'+volumeTop+'" x2="'+(width-pad.r)+'" y2="'+volumeTop+'" class="volume-divider"/>'+
    '<text x="'+pad.l+'" y="'+(volumeTop+12)+'" class="axis">成交量</text>'+candles+
    line("upper","boll boll-upper")+line("mid","middle")+line("lower","boll boll-lower")+ticks+'</svg>';
}

export function buildIndicatorSvg(rows, key, label, { width=700, height=190, limit=120, normalize=false }={}) {
  const data=rows.slice(-limit).map(r=>({date:r.trade_date||r.week_end_trade_date||r.week_label||"",value:Number(r[key])})).filter(r=>Number.isFinite(r.value));
  if(data.length<2) return '<div class="empty">指标数据不足</div>';
  const base=normalize?data[0].value:1;
  const vals=data.map(d=>normalize?(d.value/base)*100:d.value);
  let min=Math.min(...vals),max=Math.max(...vals); if(min===max){min-=1;max+=1;}
  const p={l:56,r:14,t:16,b:28}, pw=width-p.l-p.r, ph=height-p.t-p.b;
  const x=i=>p.l+i*pw/(vals.length-1), y=v=>p.t+(max-v)*ph/(max-min);
  const grid=Array.from({length:4},(_,i)=>{const v=min+(max-min)*i/3,yy=y(v);return '<line x1="'+p.l+'" y1="'+yy+'" x2="'+(width-p.r)+'" y2="'+yy+'" class="gridline"/><text x="'+(p.l-8)+'" y="'+(yy+4)+'" text-anchor="end" class="axis">'+v.toFixed(normalize?1:2)+'</text>';}).join("");
  const path=vals.map((v,i)=>(i?"L":"M")+x(i).toFixed(2)+","+y(v).toFixed(2)).join(" ");
  const ticks=[0,Math.floor((data.length-1)/2),data.length-1].filter((v,i,z)=>z.indexOf(v)===i).map(i=>'<text x="'+x(i)+'" y="'+(height-7)+'" text-anchor="middle" class="axis">'+escapeXml(data[i].date)+'</text>').join("");
  return '<svg class="indicator-svg" role="img" aria-label="'+escapeXml(label)+'" viewBox="0 0 '+width+' '+height+'">'+grid+'<path d="'+path+'" class="indicator-line"/>'+ticks+'</svg>';
}

function escapeXml(v) { return String(v).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&apos;"}[c])); }
export function formatNumber(v, digits=2) { return v == null || v === "" || !Number.isFinite(Number(v)) ? "—" : Number(v).toFixed(digits); }
export function formatPct(v) { return v == null || v === "" ? "—" : formatNumber(v) + "%"; }

function el(id) { return document.getElementById(id); }
function setText(id, value) { el(id).textContent = value ?? "—"; }
function metric(label, value, sub="") {
  const box=document.createElement("div"); box.className="metric";
  const small=document.createElement("small"); small.textContent=label;
  const strong=document.createElement("strong"); strong.textContent=value;
  const note=document.createElement("small"); note.textContent=sub;
  box.append(small,strong,note); return box;
}
function renderMetrics(summary, daily) {
  const latest=daily.at(-1)||{}, previous=daily.at(-2)||{};
  const change=Number(previous.close)>0?(Number(latest.close)/Number(previous.close)-1)*100:null;
  const box=el("metrics"); box.replaceChildren(
    metric("最新价",formatNumber(latest.close,4),"收盘价 · "+(latest.trade_date||latest.date||"—")),
    metric("今日涨跌幅",change==null?"—":(change>0?"+":"")+formatPct(change),"较上一交易日收盘")
  );
  const changeNode=box.children[1]?.querySelector("strong");
  if(changeNode&&change!=null) changeNode.style.color=change>=0?"var(--green)":"var(--red)";
}

function renderReturnOverview(daily) {
  const root=el("returnOverview"), periods=[["近一周",5],["近一个月",20],["近3个月",60],["近半年",120]];
  root.innerHTML=periods.map(([label,n])=>{
    const end=daily.length-1, start=end-n;
    const first=daily[start], last=daily[end];
    const pct=first&&Number(first.close)>0?(Number(last.close)/Number(first.close)-1)*100:null;
    const width=pct==null?0:Math.min(100,Math.abs(pct)/20*100);
    return '<div class="return-tile"><small>'+label+'</small><strong style="color:'+(pct==null?'var(--muted)':pct>=0?'var(--green)':'var(--red)')+'">'+(pct==null?'—':(pct>0?'+':'')+formatPct(pct))+'</strong><div class="mini-track"><div class="mini-fill" style="width:'+width+'%;background:'+(pct==null?'var(--muted)':pct>=0?'var(--green)':'var(--red)')+'"></div></div></div>';
  }).join("");
}

function renderChartAnalysis(daily,weekly,state) {
  const c=state.current_state||{}, d=daily.at(-1)||{}, prev20=daily.at(-21)||{}, prev60=daily.at(-61)||{};
  const close=Number(d.close), mid=Number(d.boll_mid), upper=Number(d.boll_upper), lower=Number(d.boll_lower);
  const r20=Number(prev20.close)>0?(close/Number(prev20.close)-1)*100:null;
  const r60=Number(prev60.close)>0?(close/Number(prev60.close)-1)*100:null;
  let dailyText="短期方向尚不明确，等待价格与BOLL中轨给出更一致的信号。";
  if(Number.isFinite(close)&&Number.isFinite(mid)) {
    if(close>mid && r20>0) dailyText="日线短期偏强：收盘位于BOLL中轨上方，近20个交易日上涨"+formatPct(r20)+"。";
    else if(close<mid && r20<0) dailyText="日线短期偏弱：收盘位于BOLL中轨下方，近20个交易日下跌"+formatPct(Math.abs(r20))+"。";
    else if(close>mid) dailyText="日线处于修复状态：价格已回到BOLL中轨上方，但近20日涨幅尚未形成明显的趋势优势。";
    else dailyText="日线反弹力度仍有限：价格尚未站稳BOLL中轨，短期转强信号不足。";
    if(Number.isFinite(upper)&&close>=upper) dailyText+=" 当前贴近或突破上轨，短线追高风险增加。";
    else if(Number.isFinite(lower)&&close<=lower) dailyText+=" 当前贴近或跌破下轨，需留意波动放大与超跌反复。";
  }
  if(r60!=null) dailyText+=" 近60个交易日"+(r60>=0?"上涨":"下跌")+formatPct(Math.abs(r60))+"，中短周期方向"+(r20*r60>=0?"暂时一致。":"仍有分歧。");
  const weeklyState=c.weekly_state||"周线状态待确认";
  let weeklyText;
  if(weeklyState==="上升趋势") weeklyText="周线中期偏多，价格中枢呈抬升特征；若日线回落，优先观察是否守住周线中轨。";
  else if(weeklyState==="下降趋势") weeklyText="周线中期偏弱，价格中枢仍承压；日线反弹暂按弱势修复看待，尚不构成中期反转。";
  else if(weeklyState==="横盘震荡") weeklyText="周线仍处于横盘震荡，中期方向未确认；日线即使走强，也先视为区间内反弹或修复。";
  else weeklyText="周线处于趋势转换阶段，中期方向尚未确认，需等待完整周K进一步给出信号。";
  if(c.weekly_mid_slope_4w_pct!=null) weeklyText+=" 周线中轨近4周变化"+formatPct(c.weekly_mid_slope_4w_pct)+"。";
  if(weekly.at(-1)?.is_complete===false || weekly.at(-1)?.is_complete==="false") weeklyText+=" 最新一根为未完成周K，本周收盘后再确认。";
  setText("dailyAnalysis",dailyText);
  setText("weeklyAnalysis",weeklyText);
}

function renderState(state) {
  const c=state.current_state||{}, root=el("state"); root.replaceChildren();
  [c.weekly_state,c.daily_state,c.shape].filter(Boolean).forEach(t=>{const s=document.createElement("span");s.className="pill";s.textContent=t;root.append(s);});
  const visual=document.createElement("div"); visual.className="visual-card";
  visual.innerHTML='<div class="visual-kpis"><div class="visual-kpi"><small>周线中轨4周</small><strong>'+formatPct(c.weekly_mid_slope_4w_pct)+'</strong></div><div class="visual-kpi"><small>日线中轨偏离</small><strong>'+formatPct(c.close_vs_daily_mid_pct)+'</strong></div><div class="visual-kpi"><small>BOLL宽度</small><strong>'+formatPct(c.daily_boll_width_pct)+'</strong></div></div>';
  root.append(visual);
  const lines=[];
  lines.push("当前组合："+[c.weekly_state,c.daily_state,c.shape].filter(Boolean).join(" / ")+"。");
  if(c.weekly_state==="横盘震荡") lines.push("周线中轨变化处于横盘区间，暂不能仅凭日线强势认定中期趋势反转。");
  else if(c.weekly_state==="上升趋势") lines.push("周线状态偏强，日线回调需结合中轨位置判断是否属于趋势内调整。");
  else if(c.weekly_state==="下降趋势") lines.push("周线状态偏弱，日线反弹仍需等待周线改善确认。");
  else lines.push("周线处于转换或混合状态，方向确认度有限。");
  const stats=state.historical_analogs||{}, base=stats.unconditional?.non_overlapping_forward_statistics||{}, similar=stats.relaxed?.non_overlapping_forward_statistics||{};
  [5,20,60].forEach(h=>{const a=similar[String(h)],b=base[String(h)];if(a?.sample_count&&b?.sample_count)lines.push(h+"日：相似状态上涨率 "+formatPct(a.up_probability_pct)+"（n="+a.sample_count+"），无条件基准 "+formatPct(b.up_probability_pct)+"（n="+b.sample_count+"）。");});
  const strict60=stats.strict?.non_overlapping_forward_statistics?.["60"];
  if(!strict60||strict60.sample_count<10) lines.push("严格相似状态样本较少，不宜据此作强结论。");
  lines.push("以上是程序规则生成的研究提示，不是ChatGPT独立判断，也不是收益预测。");
  setText("interpretation",lines.join("\n\n"));
}
function renderStats(state) {
  const levels=state.historical_analogs||{}, names={unconditional:"无条件基准",weekly_only:"仅周线相同",relaxed:"周线+日线相同",strict:"周线+日线+形态相同"};
  const visual=el("statsVisual"), similar=levels.relaxed?.non_overlapping_forward_statistics||{}, base=levels.unconditional?.non_overlapping_forward_statistics||{};
  visual.replaceChildren();
  [5,20,60].forEach(h=>{
    const s=similar[String(h)]||{}, b=base[String(h)]||{}, pct=Number(s.up_probability_pct)||0;
    const card=document.createElement("div"); card.className="visual-card";
    card.innerHTML='<div style="display:flex;justify-content:space-between;align-items:center"><strong>未来'+h+'个交易日</strong><span class="note">相似样本 n='+(s.sample_count??0)+'</span></div>'+
      '<div class="visual-stat"><span class="note">上涨占比</span><div class="visual-track"><div class="visual-fill" style="width:'+Math.max(0,Math.min(100,pct))+'%;background:var(--green)"></div></div><strong>'+formatPct(pct)+'</strong></div>'+
      '<div class="visual-kpis"><div class="visual-kpi"><small>平均收益</small><strong>'+formatPct(s.mean_return_pct)+'</strong></div><div class="visual-kpi"><small>中位数</small><strong>'+formatPct(s.median_return_pct)+'</strong></div><div class="visual-kpi"><small>基准上涨率</small><strong>'+formatPct(b.up_probability_pct)+'</strong></div></div>'+
      '<div class="note" style="margin-top:8px">平均不利波动 '+formatPct(s.mean_mae_pct)+' · 历史样本描述，不代表未来概率</div>';
    visual.append(card);
  });
  const table=el("stats"); table.replaceChildren();
  const head=document.createElement("thead"), hr=document.createElement("tr");
  ["比较层级","期限","样本数","上涨率","平均收益","中位数","平均MAE"].forEach(v=>{const th=document.createElement("th");th.textContent=v;hr.append(th);});head.append(hr);table.append(head);
  const body=document.createElement("tbody");
  Object.entries(names).forEach(([key,name])=>[5,10,20,40,60].forEach(h=>{
    const z=levels[key]?.non_overlapping_forward_statistics?.[String(h)]||{};
    const tr=document.createElement("tr");
    [name,h+"日",z.sample_count??0,formatPct(z.up_probability_pct),formatPct(z.mean_return_pct),formatPct(z.median_return_pct),formatPct(z.mean_mae_pct)].forEach(v=>{const td=document.createElement("td");td.textContent=v;tr.append(td);});
    body.append(tr);
  }));
  table.append(body);
}
function renderChart(rows,target,limit,height) { el(target).innerHTML=buildChartSvg(rows,{limit,height}); }
function renderIndicatorCharts(daily,weekly) {
  el("widthChart").innerHTML=buildIndicatorSvg(daily,"boll_width_pct","日线BOLL通道宽度变化",{limit:180});
  el("weeklyMidChart").innerHTML=buildIndicatorSvg(weekly,"boll_mid","周线BOLL中轨走势（起点=100）",{limit:104,normalize:true});
  const latest=daily.at(-1)||{}, w=weekly.at(-1)||{};
  setText("widthReading","最新通道宽度："+formatPct(latest.boll_width_pct)+"。数值上升表示波动区间扩大，下降表示波动收缩；收缩本身不代表方向。");
  setText("midReading","周线中轨："+formatNumber(w.boll_mid,4)+"。曲线抬升代表中期平均价格中枢上移，走平代表中枢变化不明显，下降代表中枢下移。");
}
async function loadJson(name) { const r=await fetch("./data/159941_SZ/"+name); if(!r.ok) throw new Error(name+" 请求失败（HTTP "+r.status+"）"); return r.json(); }
async function loadText(name) { const r=await fetch("./data/159941_SZ/"+name); if(!r.ok) throw new Error(name+" 请求失败（HTTP "+r.status+"）"); return r.text(); }
async function start() {
  try {
    const [summary,state,dailyCsv,weeklyCsv]=await Promise.all([loadJson("summary.json"),loadJson("state_analysis.json"),loadText("daily_boll.csv"),loadText("weekly_boll.csv")]);
    const daily=parseCsv(dailyCsv), weekly=parseCsv(weeklyCsv);
    if(!daily.length||!weekly.length) throw new Error("行情CSV为空或格式不正确");
    renderMetrics(summary,daily); renderState(state); renderReturnOverview(daily); renderChartAnalysis(daily,weekly,state); renderStats(state); renderIndicatorCharts(daily,weekly);
    setText("updated","数据截至 "+(summary.data_end||"—")+" · "+(summary.daily_rows??daily.length)+" 个日线交易日");
    renderChart(daily,"dailyChart",120,300);
    renderChart(weekly,"weeklyChart",104,260);
    setText("method","BOLL 20期、2倍标准差、ddof=0；前复权（adjust=1）。周线由日K按W-FRI聚合，历史状态只使用当时可见数据。历史上涨率是样本频率，不是未来概率保证。不重叠样本减少窗口重叠，但不能消除行情序列相关性。未纳入历史溢价率。");
  } catch(err) {
    setText("updated","数据加载失败："+err.message);
    const msg=document.createElement("p");msg.className="error";msg.textContent="页面未能完整初始化。请检查数据文件是否已部署，或稍后刷新。";
    el("dailyChart").replaceChildren(msg); el("weeklyChart").replaceChildren(msg.cloneNode(true));
  }
}
if (typeof document !== "undefined") start();
