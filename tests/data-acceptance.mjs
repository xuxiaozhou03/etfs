import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { parseCsv } from "../docs/app.js";

const base="docs/data/159941_SZ/";
const summary=JSON.parse(readFileSync(base+"summary.json","utf8"));
const daily=parseCsv(readFileSync(base+"daily_boll.csv","utf8"));
const weekly=parseCsv(readFileSync(base+"weekly_boll.csv","utf8"));
const num=(r,k)=>Number(r[k]);
const near=(a,b,tol=1e-7)=>Math.abs(a-b)<=tol*Math.max(1,Math.abs(a),Math.abs(b));
function validateBars(rows,dateKey,label){
  assert.ok(rows.length>100,label+" rows unexpectedly small");
  let previous="";
  for(let i=0;i<rows.length;i++){
    const r=rows[i], date=r[dateKey];
    assert.ok(date && /^\\d{4}-\\d{2}-\\d{2}$/.test(date),label+" invalid date at row "+(i+2));
    assert.ok(!previous||date>previous,label+" dates not strictly increasing at "+date);
    previous=date;
    for(const k of ["open","high","low","close","volume"]) assert.ok(Number.isFinite(num(r,k))&&num(r,k)>=0,label+" invalid "+k+" at "+date);
    assert.ok(num(r,"high")>=Math.max(num(r,"open"),num(r,"close"),num(r,"low")),label+" high/low invariant failed at "+date);
    assert.ok(num(r,"low")<=Math.min(num(r,"open"),num(r,"close")),label+" low invariant failed at "+date);
    for(const k of ["boll_mid","boll_upper","boll_lower","boll_width_pct"]){
      if(r[k]!==null) assert.ok(Number.isFinite(num(r,k)),label+" non-finite "+k+" at "+date);
    }
    if(r.boll_mid!==null){
      assert.ok(num(r,"boll_upper")>=num(r,"boll_mid")&&num(r,"boll_mid")>=num(r,"boll_lower"),label+" BOLL ordering failed at "+date);
      const width=(num(r,"boll_upper")-num(r,"boll_lower"))/num(r,"boll_mid")*100;
      assert.ok(near(width,num(r,"boll_width_pct"),1e-6),label+" BOLL width mismatch at "+date);
    }
  }
}
validateBars(daily,"trade_date","daily");
validateBars(weekly,"week_label","weekly");
assert.equal(daily.length,summary.daily_rows,"daily row count does not match summary");
assert.equal(weekly.length,summary.weekly_rows,"weekly row count does not match summary");
const last=daily.at(-1);
assert.equal(last.trade_date,summary.data_end,"daily end date does not match summary");
assert.equal(last.trade_date,summary.latest_daily.date,"latest daily date mismatch");
for(const k of ["close","boll_mid","boll_upper","boll_lower"]) assert.ok(near(num(last,k),summary.latest_daily[k]),"latest daily "+k+" mismatch");

// Independently recompute the latest daily BOLL using the stated 20-period,
// population-standard-deviation (ddof=0) convention.
const closes=daily.slice(-20).map(r=>num(r,"close"));
const mean=closes.reduce((a,b)=>a+b,0)/closes.length;
const variance=closes.reduce((a,b)=>a+(b-mean)**2,0)/closes.length;
const sd=Math.sqrt(variance);
assert.ok(near(mean,num(last,"boll_mid"),1e-7),"latest daily BOLL middle band mismatch");
assert.ok(near(mean+2*sd,num(last,"boll_upper"),1e-7),"latest daily BOLL upper band mismatch");
assert.ok(near(mean-2*sd,num(last,"boll_lower"),1e-7),"latest daily BOLL lower band mismatch");
\nconst lastWeek=weekly.at(-1);
assert.equal(lastWeek.week_end_trade_date,summary.latest_weekly.actual_week_end_trade_date,"latest weekly end date mismatch");
for(const k of ["close","boll_mid","boll_upper","boll_lower"]) assert.ok(near(num(lastWeek,k),summary.latest_weekly[k]),"latest weekly "+k+" mismatch");
const weekEnd=new Date(lastWeek.week_end_trade_date+"T00:00:00Z");
const monday=new Date(weekEnd); monday.setUTCDate(monday.getUTCDate()-((weekEnd.getUTCDay()+6)%7));
const weekStart=monday.toISOString().slice(0,10);
const dailyLastWeek=daily.filter(r=>r.trade_date>=weekStart&&r.trade_date<=lastWeek.week_end_trade_date);
assert.ok(dailyLastWeek.length>0,"latest weekly bar has no daily constituents");
assert.ok(near(num(lastWeek,"open"),num(dailyLastWeek[0],"open")),"weekly open does not match daily aggregation");
assert.ok(near(num(lastWeek,"high"),Math.max(...dailyLastWeek.map(r=>num(r,"high")))),"weekly high does not match daily aggregation");
assert.ok(near(num(lastWeek,"low"),Math.min(...dailyLastWeek.map(r=>num(r,"low")))),"weekly low does not match daily aggregation");
assert.ok(near(num(lastWeek,"close"),num(dailyLastWeek.at(-1),"close")),"weekly close does not match daily aggregation");
console.log(JSON.stringify({status:"PASS",daily_rows:daily.length,weekly_rows:weekly.length,data_start:summary.data_start,data_end:summary.data_end,latest_close:last.close,latest_week_end:lastWeek.week_end_trade_date},null,2));
