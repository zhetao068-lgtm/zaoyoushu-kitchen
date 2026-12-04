"""Benign local-file mutations: actual browser parsing, no external destinations."""
import argparse
import base64
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import sys
import tempfile

from playwright.sync_api import expect, sync_playwright


def sha(data):
    return hashlib.sha256(data).hexdigest()


def token(text):
    return 'sha256-' + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()


def sanitize(text):
    text=re.sub(r'file:///[^\s\'"<>]+', '[fixture]', text)
    return re.sub(r'[A-Za-z]:[\\/][^\s\'"<>]+', '[fixture]', text)[:160]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--html',type=Path,default=Path(__file__).resolve().parents[2]/'index.html')
    parser.add_argument('--output',type=Path,default=Path(__file__).with_name('csp-file-boundary-results.json'))
    parser.add_argument('--channel',default=None)
    parser.add_argument('--screenshots',type=Path)
    args=parser.parse_args()
    original=args.html.read_bytes()
    source=original.decode('utf-8')
    policy_match=re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">',source)
    assert policy_match
    policy_tag=policy_match[0]
    scripts=list(re.finditer(r'<script>([\s\S]*?)</script>',source))
    styles=list(re.finditer(r'<style>([\s\S]*?)</style>',source))
    for match in scripts+styles:
        assert token(match[1]) in policy_tag
    first=scripts[0]
    assert 'const MealCatalog =' in first[1]
    old_hash=token(first[1])
    changed_body=first[1]+'\n'
    new_hash=token(changed_body)
    changed=source[:first.start(1)]+changed_body+source[first.end(1):]
    probe='globalThis.__paperBenignProbe=(globalThis.__paperBenignProbe||0)+1;'
    probe_tag='<script>'+probe+'</script>'
    css=':root { --paper-benign-style: applied; }'
    def append_script(text):return text.replace('</body>',probe_tag+'</body>',1)
    def append_style(text):return text.replace('</head>','<style>'+css+'</style></head>',1)
    def allow(text,directive,body):return text.replace(directive+" '",directive+" '"+token(body)+"' '",1)
    fixtures=[
        ('baseline',source,0,False,False,True),
        ('unlisted-script',append_script(source),0,False,False,True),
        ('script-and-allowlist-rewritten',append_script(allow(source,'script-src',probe)),1,False,False,True),
        ('whitespace-with-original-hash',changed,0,False,False,False),
        ('whitespace-with-updated-hash',changed.replace(old_hash,new_hash,1),0,False,False,True),
        ('unlisted-style',append_style(source),0,False,False,True),
        ('style-and-allowlist-rewritten',append_style(allow(source,'style-src',css)),0,True,False,True),
        ('plain-body-text',source.replace('</body>','<p id="paper-body-marker">合成页面标记</p></body>',1),0,False,True,True),
        ('policy-removed-plus-script',append_script(source.replace(policy_tag,'',1)),1,False,False,True),
        ('script-before-meta-policy',source.replace(policy_tag,probe_tag+policy_tag,1),1,False,False,True),
    ]
    rows=[]
    with tempfile.TemporaryDirectory(prefix='zaoyoushu-csp-paper-') as scratch:
        with sync_playwright() as p:
            browser=p.chromium.launch(**({'channel':args.channel} if args.channel else {}))
            try:
                for width,height in [(320,568),(390,844)]:
                    for name,text,probe_expected,style_expected,body_expected,app_expected in fixtures:
                        path=Path(scratch)/(name+'.html')
                        path.write_bytes(text.encode('utf-8'))
                        context=browser.new_context(viewport={'width':width,'height':height},is_mobile=True,
                                                   has_touch=True,offline=True,locale='zh-CN',timezone_id='Asia/Shanghai')
                        console_issues,page_errors,requests=[],[],[]
                        try:
                            context.add_init_script("""document.addEventListener('securitypolicyviolation',e=>{
                              (globalThis.__paperViolations??=[]).push({effectiveDirective:e.effectiveDirective,
                                blockedURI:e.blockedURI,disposition:e.disposition,lineNumber:e.lineNumber});
                            });""")
                            page=context.new_page()
                            page.on('pageerror',lambda error:page_errors.append(sanitize(str(error))))
                            page.on('console',lambda msg:console_issues.append(sanitize(msg.text))
                                    if msg.type in {'warning','error'} else None)
                            context.on('request',lambda req:requests.append(req.url)
                                       if req.url.startswith(('http:','https:')) else None)
                            page.goto(path.as_uri(),wait_until='load')
                            assert page.title()=='灶有数 · 手机菜谱'
                            assert page.locator('main').count()==1
                            page.wait_for_timeout(120)
                            observed=page.evaluate("""()=>{
                              let catalog=false,model=false;
                              try{catalog=typeof MealCatalog==='object';}catch{}
                              try{model=typeof MealModel==='object';}catch{}
                              return {probe:globalThis.__paperBenignProbe||0,
                                style:getComputedStyle(document.documentElement).getPropertyValue('--paper-benign-style').trim(),
                                body:document.getElementById('paper-body-marker')?.textContent||'',catalog,model,
                                rows:document.querySelectorAll('#library-list article.library-row').length,
                                violations:globalThis.__paperViolations||[]};
                            }""")
                            assert observed['probe']==probe_expected,(name,observed)
                            assert (observed['style']=='applied')==style_expected,(name,observed)
                            assert (observed['body']=='合成页面标记')==body_expected,(name,observed)
                            assert observed['catalog']==app_expected and observed['model']==app_expected,(name,observed)
                            blocked=name in {'unlisted-script','whitespace-with-original-hash','unlisted-style'}
                            assert bool(observed['violations'])==blocked,(name,observed)
                            if blocked:
                                directive='style-src-elem' if name=='unlisted-style' else 'script-src-elem'
                                assert all(v['effectiveDirective']==directive and v['blockedURI']=='inline' for v in observed['violations'])
                                assert console_issues,(name,observed)
                            else:assert not console_issues,(name,console_issues)
                            if app_expected:
                                assert not page_errors,(name,page_errors)
                                page.locator('#library-search').fill('番茄炒蛋')
                                page.locator('#global-search-form button[type=submit]').tap()
                                expect(page.locator('#library-list article.library-row h2').first).to_have_text('番茄炒蛋')
                                assert observed['rows']==12
                            else:
                                assert page_errors
                                assert observed['rows']==0
                            assert not requests
                            if args.screenshots and width==390 and name in {'baseline','whitespace-with-original-hash'}:
                                args.screenshots.mkdir(parents=True,exist_ok=True)
                                page.screenshot(path=str(args.screenshots/(name+'.png')))
                            rows.append({'viewport':{'width':width,'height':height},'fixture':name,
                                         'fixtureSha256':sha(text.encode()),'fixtureBytes':len(text.encode()),
                                         'observed':observed,'searchInteractionPassed':app_expected,
                                         'pageErrors':page_errors,'consoleIssues':console_issues,'httpRequestCount':len(requests)})
                        finally:context.close()
                result={'dateBeijing':'2026-12-04','study':'local-file-csp-boundaries',
                        'environment':{'python':sys.version.split()[0],'playwright':importlib.metadata.version('playwright'),
                                       'system':platform.system(),'release':platform.release(),'machine':platform.machine(),
                                       'browser':browser.version,'channel':args.channel or 'chromium',
                                       'browserPlugin':'Browser plugin not available; regular Playwright used'},
                        'artifact':{'bytes':len(original),'sha256':sha(original)},
                        'originalInlineScriptCount':len(scripts),'originalInlineStyleCount':len(styles),
                        'caseCount':len(rows),'cases':rows,
                        'scope':'Benign probes and synthetic text in temporary file copies. Original release and policy unchanged.',
                        'limitations':['One browser engine, file URLs and two emulated viewports only.',
                                       'No signature, HTTPS response-header policy, phishing, exfiltration, or bypass-resistance claims.']}
                args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                print(json.dumps({'cases':len(rows),'scripts':len(scripts),'styles':len(styles),
                                  'browser':browser.version,'blockedCases':sum(bool(r['observed']['violations']) for r in rows)}))
            finally:browser.close()
    assert args.html.read_bytes()==original


if __name__=='__main__':
    main()
