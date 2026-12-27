import assert from "node:assert/strict";
import {availableView,collectViews} from "../src/captureQueue.js";
import {chromium} from "playwright-core";
import {createServer} from "vite";
import {readFileSync} from "node:fs";

assert.ok(availableView({pose:{dir:"N"}}));
for (const view of [{regions:[{}]}, {doors:[{}]}, {lines:[{}]}, {occluded:true}, {photo:"a"}])
  assert.equal(availableView(view), false);
let time=0, deadline=0, log=[];
const cancel = new AbortController();
const options = {
  signal:cancel.signal, missing:x=>x!==2, now:()=>time,
  sleep:async ms=>{time+=ms;}, report:()=>{},
  waitUntil:()=>deadline,setDeadline:t=>{deadline=t;},
  capture:async x=>log.push([x,time]),save:async()=>log.push("saved"),
};
assert.equal(await collectViews([1,2,3],options),2);
assert.deepEqual(log,[[1,0],"saved",[3,10000],"saved"]);
await assert.rejects(collectViews([4,5],{...options,save:async()=>false}),/sospesa/);
cancel.abort();
assert.equal(await collectViews([5],options),0);

const server = await createServer({server:{host:"127.0.0.1",port:5196}});
await server.listen();
const browser=await chromium.launch({executablePath:process.env.CHROMIUM||"/usr/bin/chromium"});
try {
  const page=await browser.newPage({viewport:{width:1366,height:850}});
  page.setDefaultTimeout(7500);
  const errors=[], captured=[];
  page.on("pageerror",e=>errors.push(e.message));
  const map=JSON.parse(readFileSync("public/survey/campus_map.json"));
  const ids=["28A","30A","31A","30B","31B"].map(name=>map.buildings.find(b=>b.name===name).id);
  const views=Object.fromEntries(ids.map(id=>[id,Object.fromEntries(["N","NE","E","SE","S","SW","W"].map(dir=>[dir,"fixture.jpg"]))]));
  await page.route("**/api/**",route=>{
    const url=new URL(route.request().url());
    if(url.pathname==="/api/capture-earth-views"){
      const job=route.request().postDataJSON();
      captured.push(job);
      return route.fulfill({body:JSON.stringify({event:"captured",dir:"NW",path:"fake.jpg"})+"\n"});
    }
    const json={"/api/survey-data":{local_building_views:views},"/api/campus-map":map}[url.pathname] || {ok:true};
    return route.fulfill({json});
  });
  await page.goto(server.resolvedUrls.local[0]+"survey.html");
  for (const name of ["28A","30A","31A","30B","31B"]) {
    await page.fill("#search-input",name);
    await page.locator(".sr-item").filter({hasText:name}).first().click();
    if (name!=="31B") await page.click("#cart-toggle");
  }
  assert.ok(await page.isEnabled("#cart-toggle"));
  await page.click("#cart-all");
  assert.equal(await page.inputValue("#cart-delay"),"40");
  assert.ok(parseInt((await page.textContent("#cart-open")).split("·")[1])>=99);
  await page.click("#cart-clear");
  await page.selectOption("#cart-delay","10");
  for (const name of ["28A","30A","31A","30B"]) {
    await page.fill("#search-input",name);
    await page.locator(".sr-item").filter({hasText:name}).first().click();
    await page.click("#cart-toggle");
  }
  assert.equal(await page.textContent("#cart-start"),"Scarica (4)");
  await page.click("#cart-start");
  await page.waitForFunction(()=>document.querySelector("#cart-progress").textContent.includes("1/4"));
  await page.click("#cart-start");
  await page.waitForFunction(()=>document.querySelector("#cart-progress").textContent.includes("Interrotta"));
  assert.equal(captured.length,1);
  assert.equal(captured[0].views[0].dir,"NW");
  assert.equal(captured[0].missing_only,true);
  assert.equal(captured[0].building_id,ids[0]);
  assert.deepEqual(errors,[]);
} finally {
  await browser.close();
  await server.close();
}
