from pathlib import Path
import json,sys,subprocess
from playwright.sync_api import sync_playwright
import imageio_ffmpeg


cases=[
('Compare revenue by state in 2025',[52,39,58],1),
('२०२४ में पंजाब का राजस्व कितना था?',[42],1),
('பஞ்சாப் வருவாய் 2025',[58],1),
('పంజాబ్ ఆదాయం 2024',[42],1),
('পাঞ্জাব রাজস্ব ২০২৩',[36],1),
('पंजाबचा महसूल 2024 किती',[42],1),
('Punjab ki kamai 2025 mein kitni thi?', [58],1),
('Kerala orders in 2025',[119],2),
('Punjab revenue trend',[36,42,58],1),
('Punjab revenue change from 2024 to 2025',[42,58],1),
('Assam revenue 2026',[],0),('Bihar revenue 2025',[],0),('Punjab profit 2024',[],0),
('Punjab revenue 2023 and 2028',[],0),('Punjab export revenue 2024',[],0),
('Kerala orders Q2 2024',[],0),('Punjab revenue 2024 USD',[],0),('Punjab revenue and orders',[],0)]
def check(page):
    results=[]
    for q,v,p in cases:
        d=page.evaluate('q=>{run(q);return resolve(q).rows?.map(r=>[r.value,r.page])||[]}',q)
        actual=page.locator('#answer').inner_text()
        assert d==[[x,p] for x in v] and (actual=='not found')==(not v),(q,d,actual)
        if v:
            for i in range(len(v)):
                page.locator('#refs button').nth(i).click()
                assert f'p. {p}' in page.locator('#source').inner_text()
                assert page.locator('#paper img').evaluate('e=>e.complete && e.naturalWidth>0')
        results.append(dict(query=q,expected=v,answer=actual,citations=d))
    Path('results/smoke.json').write_text(json.dumps(results,indent=2))
    for i in range(1,101):
        q={22:'Revenue 2025',17:'Revenue 2024 and 2025',9:'Revenue 2024 and 2025',19:'Revenue 2024 and 2025',51:'Punjab and Kerala revenue',53:'Punjab and Kerala revenue',56:'Revenue 2025',95:'Punjab revenue 2024'}.get(i,'Punjab revenue' if i in [23,25,26] else 'Revenue')
        page.evaluate('q=>run(q)',q)
        page.select_option('#mode',str(i))
        content=page.locator('#visual').inner_html()
        assert content and 'NaN' not in content and 'Infinity' not in content,i
        assert ('unavailable' not in page.inner_text('#why'))==page.evaluate('i=>implemented.includes(i)',i),i
    print('18 cases and 100 view routes passed',page.evaluate('implemented.length'))
def record(page):
    Path('private').mkdir(exist_ok=True)
    video=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','image2pipe','-framerate','5','-i','-','-pix_fmt','yuv420p','-c:v','libx264','-movflags','+faststart','walkthrough.mp4'],stdin=subprocess.PIPE)
    def frame(seconds=5):
        page.wait_for_timeout(180)
        png=page.screenshot()
        video.stdin.write(png*int(seconds*5))
    page.reload()
    page.add_style_tag(content='footer{position:fixed;bottom:0;left:0;background:#123638;color:white;width:100%;padding:20px 6%;font-size:21px;margin:0}main{padding-top:24px}article{padding:18px}#paper{max-width:410px}nav{margin-bottom:15px}')
    def caption(s):
        page.locator('footer').evaluate('(e,s)=>e.textContent=s',s)
    caption('Three synthetic reports. Which state earned the most in 2025?   •   Local PDF text demo')
    frame()
    page.screenshot(path='private/preview.png')
    page.locator('#refs button').first.click()
    caption('Each number opens its own highlighted source. PDF page 1 is printed page 9.')
    frame()
    for i,s in [(1,'Ask in Hindi. The glossary maps the state, metric and digits to the English record.'),(2,'Switch to orders. The evidence comes from the printed label on a bar chart.'),(3,'Compare Punjab across three reports. Every point has a page citation.')]:
        page.locator('nav button').nth(i).click();caption(s);frame(6)
    page.locator('#refs button').first.click()
    caption('Select the earliest value to inspect the 2023 report and its exclusions.')
    frame()
    page.select_option('#mode','4');caption('Switch from a line to a heatmap without changing the evidence.');frame()
    page.locator('nav button').nth(4).click();caption('No report covers 2026. The answer is exactly “not found”, with no citation.');frame()
    page.reload()
    page.evaluate("""()=>{document.querySelector('main').innerHTML='<small>FINQA   /   883 QUESTIONS ACROSS 299 PAGES</small><h1 style="margin-top:24px">Keep column names and check nearby evidence.</h1><article><h2>All gold evidence retrieved in five results</h2><p>Rows without headers</p><div style="width:31.8%;background:#46618a;color:white;padding:18px">31.8%</div><p>Rows with headers</p><div style="width:41.7%;background:#08776c;color:white;padding:18px">41.7%</div><p>Headers plus same-page support</p><div style="width:44.7%;background:#08776c;color:white;padding:18px">44.7%</div><p>114 more questions with complete evidence in the top five. BM25 over supplied text and tables.</p><p>Retrieval only. Patram inference and fine-tuning are pending gated model access.</p></article>'}""")
    frame(8)
    video.stdin.close()
    assert video.wait()==0
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    page=browser.new_page(viewport={'width':1360,'height':900})
    page.on('pageerror',lambda e:print(e))
    page.goto(Path('demo.html').resolve().as_uri())
    check(page)
    if '--record' in sys.argv:record(page)
    browser.close()
