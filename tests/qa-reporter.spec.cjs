// Run from repo: node tests/qa-reporter.spec.cjs (requires local Playwright and Chromium).
const assert = require("node:assert/strict");
const fs = require("node:fs");
const http = require("node:http");
const path = require("node:path");
const {chromium}=require("playwright");
const root=path.resolve(__dirname,"..");
const actualIndex=fs.readFileSync(path.join(root,"index.html"),"utf8");
// Use real shell and reporter, replace only game boot with a deterministic iframe fixture.
const fixture=actualIndex.replace('<script type="module" src="js/game.js"></script>', '<script>localStorage.setItem("nyandor-game",JSON.stringify({now:{place:"street",door:"servants",w:1}}));const f=document.createElement("iframe");f.className="on";f.title="Street";f.srcdoc="<html><body>Street scene</body></html>";document.querySelector("#room").append(f);</script>');
const server=http.createServer((req,res)=>{
  const url=new URL(req.url,"http://localhost");
  if(url.pathname==="/"){res.setHeader("Content-Type","text/html");return res.end(fixture);}
  const file=path.join(root,url.pathname.slice(1));
  if(url.pathname==="/js/qa-reporter.js"||url.pathname==="/style.css"){res.setHeader("Content-Type",url.pathname.endsWith(".js")?"text/javascript":"text/css");return res.end(fs.readFileSync(file));}
  res.statusCode=404;res.end();
});
(async()=>{
  await new Promise(ok=>server.listen(0,"127.0.0.1",ok));
  const base="http://127.0.0.1:"+server.address().port;
  let browser;
  try{
    browser=await chromium.launch({...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),headless:true,args:["--no-sandbox"]});
    const page=await browser.newPage({viewport:{width:1280,height:720},acceptDownloads:true});
    const errors=[];page.on("pageerror",e=>errors.push(e.message));
    await page.goto(base);
    assert.equal(await page.locator("#templu-qa-root").count(),0,"normal play remains unchanged");
    await page.goto(base+"/?qa=1");
    const ui=page.locator("#templu-qa-root");
    await ui.getByRole("button",{name:"Report a problem"}).click();
    const png=await page.evaluate(()=>{let c=document.createElement("canvas");c.width=800;c.height=450;let g=c.getContext("2d");g.fillStyle="#005577";g.fillRect(0,0,800,450);return c.toDataURL().split(",")[1];});
    await ui.locator("#file").setInputFiles({name:"scene.png",mimeType:"image/png",buffer:Buffer.from(png,"base64")});
    const im=ui.locator("#image");await im.waitFor({state:"visible"});await im.scrollIntoViewIfNeeded();const b=await im.boundingBox();
    await page.mouse.click(b.x+b.width*.3,b.y+b.height*.4);
    await ui.locator("#note").fill("Clipping at the doorway");
    await ui.getByRole("button",{name:"Save QA ticket"}).click();
    await ui.getByText("QA-001 saved.",{exact:false}).waitFor();
    assert.equal(await ui.locator(".pin:not(.draft)").count(),1);
    await im.scrollIntoViewIfNeeded();const b2=await im.boundingBox();await page.mouse.click(b2.x+b2.width*.7,b2.y+b2.height*.6);
    await ui.locator("#note").fill("Second problem");
    await ui.getByRole("button",{name:"Save QA ticket"}).click();
    await ui.getByText("QA-002 saved.",{exact:false}).waitFor();
    assert.equal(await ui.locator(".pin:not(.draft)").count(),2);
    const [download]=await Promise.all([page.waitForEvent("download"),ui.getByRole("button",{name:"Export JSON"}).click()]);
    const data=JSON.parse(fs.readFileSync(await download.path(),"utf8"));
    assert.equal(data.tickets.length,2);assert.equal(data.tickets[0].ticket_id,"QA-001");
    assert.equal(data.tickets[0].context.room,"street");assert.equal(data.tickets[0].context.world,1);
    assert(Math.abs(data.tickets[0].point.x-.3)<.03);assert(Math.abs(data.tickets[1].point.y-.6)<.03);
    assert(data.tickets.every(t=>t.screenshot.data.startsWith("data:image/jpeg")));
    await ui.getByRole("button",{name:"Back to game"}).click();await ui.locator("#panel").waitFor({state:"hidden"});
    await page.reload();await ui.getByRole("button",{name:"Report a problem"}).click();await ui.getByText("QA queue (2)").waitFor();
    await page.setViewportSize({width:375,height:667});
    const dims=await ui.locator("#panel").evaluate(e=>({width:e.clientWidth,scroll:e.scrollWidth}));assert(dims.scroll<=dims.width+1,"mobile panel overflow");
    assert.deepEqual(errors,[]);
    console.log("PASS opt-in isolation, upload, 2 pins, JSON evidence/coordinates, persistence, resume, mobile viewport, no JS errors");
  }finally{await browser?.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
