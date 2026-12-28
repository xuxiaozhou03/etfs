import { readFileSync, existsSync } from "node:fs";
import { resolve } from "node:path";
const root=process.cwd();
const required=["docs/index.html","docs/app.js","docs/data/159941_SZ/summary.json","docs/data/159941_SZ/state_analysis.json","docs/data/159941_SZ/daily_boll.csv","docs/data/159941_SZ/weekly_boll.csv"];
for(const file of required) if(!existsSync(resolve(root,file))) throw new Error("Missing build input: "+file);
const html=readFileSync(resolve(root,"docs/index.html"),"utf8");
const app=readFileSync(resolve(root,"docs/app.js"),"utf8");
if(!html.includes('src="./app.js"')) throw new Error("index.html does not load docs/app.js");
if(/chart\.js|cdn\.jsdelivr|unpkg\.com/i.test(html+app)) throw new Error("External chart/CDN dependency detected");
if(!app.includes("candle-up") || !app.includes("candle-down") || !app.includes("volume-divider")) throw new Error("OHLC candlestick renderer is missing");
const summary=JSON.parse(readFileSync(resolve(root,required[2]),"utf8"));
const state=JSON.parse(readFileSync(resolve(root,required[3]),"utf8"));
if(!summary.latest_daily || !summary.latest_weekly || !state.current_state || !state.historical_analogs) throw new Error("Research JSON schema validation failed");
for(const file of required.slice(4)) {
  const csv=readFileSync(resolve(root,file),"utf8").replace(/^\uFEFF/,"");
  const header=csv.split(/\r?\n/,1)[0];
  if(!header.includes("open") || !header.includes("high") || !header.includes("low") || !header.includes("close") || !header.includes("volume") || !header.includes("boll_mid") || !header.includes("boll_upper") || !header.includes("boll_lower")) throw new Error("Invalid CSV header: "+file);
}
console.log("Web build validation passed: static assets, JSON schema, CSV headers, and zero CDN chart dependencies.");

import { execFileSync } from "node:child_process";
execFileSync(process.execPath,["tests/data-acceptance.mjs"],{stdio:"inherit"});
