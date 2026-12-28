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
  assert.match(svg,/class="close-line"/);
});
test("chart renderer handles empty rows", () => assert.match(buildChartSvg([]),/暂无可绘制/));
test("formatters handle null and numbers", () => {
  assert.equal(formatNumber(null),"—");
  assert.equal(formatNumber("1.234",2),"1.23");
  assert.equal(formatPct(-1.2),"-1.20%");
});
