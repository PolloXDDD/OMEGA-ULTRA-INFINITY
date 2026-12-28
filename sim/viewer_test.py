#!/usr/bin/env python3
"""Offline browser check of the portable, generated physical inspector."""
import csv, hashlib, json, os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path('figures/omega.html').resolve()
records=list(csv.DictReader(open('reports/taps.csv')))
geometry=json.loads(Path('reports/geometry.json').read_text())['streams'][0]
first_x=geometry['first_center_nm'][0]/1000
pitch_x=geometry['pitch_x_nm']/1000
sha=hashlib.sha256(next(Path('gds').glob('*.gds')).read_bytes()).hexdigest()
work=Path('build/screens')
work.mkdir(parents=True,exist_ok=True)
checks=[]
with sync_playwright() as api:
    browser=api.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),headless=True)
    for width,height in [(1380,940),(390,844)]:
        ctx=browser.new_context(viewport={'width':width,'height':height},offline=True)
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.set_content(root.read_text(),wait_until='load')
        page.wait_for_function('document.querySelector("#variable").textContent==="x[475]"',timeout=12000)
        assert page.locator('html').get_attribute('lang')=='en'
        assert page.locator('#fullsha').text_content()==sha
        assert '80 vias' in page.locator('#amount').inner_text()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(work/f'viewer_{width}.png'),full_page=True)
        page.locator('#plane').click()
        page.locator('#m5').uncheck()
        for r,c in [(999,999),(0,0),(326,71),(500,1)]:
            for key,x in [('ri',r),('ci',c)]:
                page.locator('#'+key).fill(str(x))
                page.locator('#'+key).press('Enter')
                page.wait_for_function(f'document.querySelector("#{key[0]}s").value==="{x}"')
            assert page.locator('#ff').inner_text()==records[r]['ff']
            assert page.locator('#bank').inner_text()=='Bank '+records[r]['bank']
            y=float(records[r]['M4_y_nm'])/1000
            expect=f'{first_x+pitch_x*c:.3f} µm  ×  {y:.3f} µm'
            assert page.locator('#coord').text_content()==expect
        page.locator('#scene').press('ArrowUp')
        page.wait_for_function('document.querySelector("#variable").textContent==="x[501]"')
        page.screenshot(path=str(work/f'plane_{width}.png'),full_page=True)
        page.locator('#reset').click()
        page.wait_for_function('document.querySelector("#variable").textContent==="x[475]"')
        assert page.locator('#m5').is_checked()
        assert not errors,errors
        checks.append(dict(width=width,height=height,checked_rows=[475,999,0,326,500,501],
                    reset=True,external_network=False,errors=errors))
        ctx.close()
    print('Browser checks passed',browser.version)
    result=dict(browser='Chromium '+browser.version,html_sha256=hashlib.sha256(root.read_bytes()).hexdigest(),
                gds_sha256=sha,checks=checks)
    Path('reports/viewer_test.json').write_text(json.dumps(result,indent=2)+'\n')
    browser.close()
