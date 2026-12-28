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
  await page.locator("#chart svg.candle-svg").waitFor();
  await page.locator("#widthChart svg.indicator-svg").waitFor();
  await page.locator("#weeklyMidChart svg.indicator-svg").waitFor();
  if(await page.locator("#metrics .metric").count()!==4) throw new Error("expected four summary metrics");
  if(await page.locator("#stats tbody tr").count()!==20) throw new Error("historical statistics table row count mismatch");
  await page.locator("#returnOverview .return-bar").first().waitFor();\n  if(await page.locator("#statsVisual .visual-card").count()!==3) throw new Error("historical visual cards missing");\n  await page.screenshot({path:"artifacts/screenshots/mobile-daily.png",fullPage:true});
  await page.getByRole("button",{name:"周线"}).click();
  await page.waitForTimeout(150);
  if(!(await page.locator("#weeklyBtn").evaluate(e=>e.classList.contains("active")))) throw new Error("weekly tab did not activate");
  await page.screenshot({path:"artifacts/screenshots/mobile-weekly.png",fullPage:true});
  await page.getByRole("button",{name:"日线"}).click();
  const mobile=await browser.newPage({viewport:{width:390,height:844},deviceScaleFactor:1,isMobile:true});
  mobile.on("pageerror",e=>errors.push("mobile pageerror: "+e.message));
  await mobile.goto("http://127.0.0.1:4173/",{waitUntil:"networkidle"});
  await mobile.locator("#updated").filter({hasText:"数据截至"}).waitFor({timeout:15000});
  const widths=await mobile.evaluate(()=>({viewport:document.documentElement.clientWidth,content:document.documentElement.scrollWidth}));
  if(widths.content>widths.viewport+2) throw new Error("mobile horizontal overflow: "+JSON.stringify(widths));
  await mobile.screenshot({path:"artifacts/screenshots/mobile-daily.png",fullPage:true});
  if(errors.length) throw new Error(errors.join("\\n"));
  console.log(JSON.stringify({status:"PASS",mobile:"loaded; daily/weekly toggle; visual summaries; historical charts; no horizontal overflow",screenshots:["mobile-daily.png","mobile-weekly.png"]},null,2));
}finally{await browser.close();server.close();}
