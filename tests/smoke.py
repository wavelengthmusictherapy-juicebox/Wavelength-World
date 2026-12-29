import os, subprocess, sys, tempfile, time, urllib.request, urllib.error, json, pathlib
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parents[1];port=18765;base=f'http://127.0.0.1:{port}'
with tempfile.TemporaryDirectory() as tmp:
 env={**os.environ,'WW_DB':tmp+'/test.sqlite3','WW_THERAPIST_EMAIL':'demo@example.invalid','WW_THERAPIST_PASSWORD':'test-only-demo-12345'}
 p=subprocess.Popen([sys.executable,str(root/'server.py'),'--port',str(port)],env=env,stdout=subprocess.DEVNULL)
 try:
  for i in range(40):
   try:urllib.request.urlopen(base);break
   except Exception:time.sleep(.1)
  with sync_playwright() as w:
   for name,browser_type,kwargs in [('Chromium',w.chromium,{'executable_path':'/usr/bin/chromium','args':['--no-sandbox']}),('WebKit',w.webkit,{})]:
    try:browser=browser_type.launch(**kwargs)
    except Exception as e:print(name,'UNAVAILABLE:',str(e).splitlines()[0]);continue
    page=browser.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(base);page.get_by_role('heading',name='Melodopolis').wait_for();page.get_by_text('Original game included').first.wait_for();assert page.get_by_text('Original game included').count()==2
    page.locator('#nickname').fill('Demo Explorer');page.locator('#save').click();page.reload();assert page.locator('#nickname').input_value()=='Demo Explorer'
    page.locator('#dest').select_option('body-blast');page.locator('#open').click();page.wait_for_url('**/games/body-blast');assert 'BODY BLAST' in page.title().upper();page.go_back();page.locator('#dest').select_option('rock-band-revival');page.locator('#open').click();page.wait_for_url('**/games/rock-band-revival');assert 'Rock Band Revival' in page.title();page.go_back()
    assert page.request.get(base+'/therapesia').status==401
    assert page.request.get(base+'/private/therapesia.html').status==404
    assert page.request.post(base+'/api/login',data={'email':'demo@example.invalid','password':'wrong'}).status==403
    page.locator('#therapynav').click();page.locator('[name=email]').fill('demo@example.invalid');page.locator('[name=password]').fill('wrong');page.get_by_role('button',name='Sign in').click();page.get_by_text('Invalid credentials').wait_for();page.locator('[name=password]').fill('test-only-demo-12345');page.get_by_role('button',name='Sign in').click();page.get_by_text('Signed in as therapist.').wait_for();assert page.request.get(base+'/therapesia').status==200
    page.get_by_role('link',name='Enter Therapesia').click();page.wait_for_url('**/therapesia');assert 'Therapesia' in page.title();page.go_back();page.locator('#therapynav').click();page.get_by_role('button',name='Sign out').click();page.get_by_text('Sign in to open the practitioner island.').wait_for();assert page.request.get(base+'/therapesia').status==401
    assert not errors, errors;print(name,'PASS: world, avatar persistence, two game launches, island gate, origin protection, invalid credentials, login, logout; no JS errors');browser.close()
 finally:p.terminate();p.wait()
