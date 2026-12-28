import { chromium } from "playwright";
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, resolve, normalize } from "node:path";
import { mkdir } from "node:fs/promises";

const root=resolve("docs"), mime={".html":"text/html; charset=utf-8",".js":"text/javascript; charset=utf-8",".json":"application/json",".csv":"text/csv; charset=utf-8"};
const server=createServer(async(req,res)=>{
  try{
    const pathname=decodeURIComponent(new URL(req.url,"http://localhost").pathname);
    const relativePath=pathname==="/" ? "/index.html" : pathname;
    const file=resolve(root,"."+relativePath);
    if(!file.startsWith(root)) throw new Error("invalid path");
    const body=await readFile(file); res.writeHead(200,{"content-type":mime[extname(file)]||"application/octet-stream"});res.end(body);
  }catch{res.writeHead(404);res.end("not found");}
});
await new Promise(resolveListen=>server.listen(4173,"127.0.0.1",resolveListen));
const browser=await chromium.launch({headless:true});
const errors=[];
try{
  await mkdir("artifacts/screenshots",{recursive:true});
  const page=await browser.newPage({viewport:{width:390,height:844},deviceScaleFactor:1,isMobile:true});
  page.on("pageerror",e=>errors.push("pageerror: "+e.message));
  page.on("console",m=>{if(m.type()==="error")errors.push("console: "+m.text());});
  const response=await page.goto("http://127.0.0.1:4173/",{waitUntil:"networkidle"});
  if(!response?.ok()) throw new Error("page HTTP response failed");
  await page.locator("#updated").filter({hasText:"数据截至"}).waitFor({timeout:15000});
  await page.locator("#dailyChart svg.candle-svg").waitFor();
  await page.locator("#weeklyChart svg.candle-svg").waitFor();
  await page.locator("#dailyAnalysis").filter({hasText:/日线/}).waitFor();
  await page.locator("#weeklyAnalysis").filter({hasText:/周线/}).waitFor();
  await page.locator("#widthChart svg.indicator-svg").waitFor();
  await page.locator("#weeklyMidChart svg.indicator-svg").waitFor();
  if(await page.locator("#metrics .metric").count()!==2) throw new Error("expected two compact quote metrics");
  if(await page.locator("#stats tbody tr").count()!==20) throw new Error("historical statistics table row count mismatch");
  if(await page.locator("#returnOverview .return-tile").count()!==4) throw new Error("expected four return horizon tiles");
  if(await page.locator("#returnOverview").evaluate(e=>e.closest("section")?.classList.contains("panel"))) throw new Error("return tiles should not have an outer card");
  if(await page.locator(".kline-section").count()!==2) throw new Error("expected separate daily and weekly K-line sections");
  if(await page.locator(".kline-section").evaluateAll(es=>es.some(e=>e.classList.contains("panel")||e.closest(".panel")))) throw new Error("K-line charts should not be wrapped in cards");
  if(await page.locator("#statsVisual .visual-card").count()!==3) throw new Error("historical visual cards missing");
  await page.screenshot({path:"artifacts/screenshots/mobile-dashboard.png",fullPage:true});
  const widths=await page.evaluate(()=>({viewport:document.documentElement.clientWidth,content:document.documentElement.scrollWidth}));
  if(widths.content>widths.viewport+2) throw new Error("mobile horizontal overflow: "+JSON.stringify(widths));
  if(errors.length) throw new Error(errors.join("\\n"));
  console.log(JSON.stringify({status:"PASS",mobile:"loaded; simultaneous daily/weekly charts; compact quote; four return horizons; historical visuals; no horizontal overflow",screenshots:["mobile-dashboard.png"]},null,2));
}finally{await browser.close();server.close();}
