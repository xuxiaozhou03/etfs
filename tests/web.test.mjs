import test from "node:test";
import assert from "node:assert/strict";
import { parseCsv, buildChartSvg, formatNumber, formatPct } from "../docs/app.js";

test("CSV parser handles BOM, quoted commas, escaped quotes and empty fields", () => {
  const rows=parseCsv('\uFEFFdate,close,note,empty\n2026-01-01,1.25,"a,b",\n2026-01-02,1.3,"say ""ok""",x\n');
  assert.equal(rows.length,2);
  assert.equal(rows[0].note,"a,b");
  assert.equal(rows[0].empty,null);
  assert.equal(rows[1].note,'say "ok"');
});
test("chart renderer returns a useful SVG and escapes labels", () => {
  const svg=buildChartSvg([{trade_date:'2026-01-01 <x>',close:'1.2',boll_upper:'1.4',boll_mid:'1.2',boll_lower:'1.0'}]);
  assert.match(svg,/<svg/);
  assert.match(svg,/2026-01-01 &lt;x&gt;/);
  assert.match(svg,/candle-svg/);
  assert.match(svg,/candle-up|candle-down/);
});
test("chart renderer handles empty rows", () => assert.match(buildChartSvg([]),/暂无可绘制/));
test("formatters handle null and numbers", () => {
  assert.equal(formatNumber(null),"—");
  assert.equal(formatNumber("1.234",2),"1.23");
  assert.equal(formatPct(-1.2),"-1.20%");
});

test("candlestick renderer draws OHLC bodies, wicks, volume and BOLL", () => {
  const svg=buildChartSvg([
    {trade_date:"2026-01-01",open:"1.0",high:"1.3",low:"0.9",close:"1.2",volume:"100",boll_upper:"1.4",boll_mid:"1.1",boll_lower:"0.8"},
    {trade_date:"2026-01-02",open:"1.2",high:"1.25",low:"1.0",close:"1.05",volume:"80",boll_upper:"1.4",boll_mid:"1.1",boll_lower:"0.8"}
  ]);
  assert.match(svg,/OHLC蜡烛图/);
  assert.match(svg,/candle-up/);
  assert.match(svg,/candle-down/);
  assert.match(svg,/成交量/);
  assert.match(svg,/boll-upper/);
  assert.match(svg,/boll-lower/);
});
test("candlestick renderer tolerates missing OHLC and volume values", () => {
  const svg=buildChartSvg([{trade_date:"2026-01-01",close:"1.2",boll_mid:"1.1"}]);
  assert.match(svg,/<svg/);
});

test("indicator chart renders BOLL width", async () => {
  const { buildIndicatorSvg } = await import("../docs/app.js");
  const svg=buildIndicatorSvg([{trade_date:"2026-01-01",boll_width_pct:"12"},{trade_date:"2026-01-02",boll_width_pct:"14"}],"boll_width_pct","BOLL宽度");
  assert.match(svg,/indicator-svg/);
  assert.match(svg,/BOLL宽度/);
});
