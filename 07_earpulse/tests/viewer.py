"""Test the packaged HTML entirely from file:// in a clean headless browser."""
from pathlib import Path
import tempfile,sys,os,csv,subprocess,ctypes as ct
import numpy as np
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]) if len(sys.argv)>1 else None
if out:out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    dylib=tmp+'/ep.so'
    subprocess.run(['cc','-std=c11','-O2','-shared','-fPIC','-o',dylib,'snn.c','host.c'],cwd=root/'firmware',check=True)
    lib=ct.CDLL(dylib);lib.replay.argtypes=[ct.c_void_p,ct.c_size_t,ct.c_int,ct.c_void_p];lib.replay.restype=None
    errors=[]
    chrome=os.environ.get('CHROME_BIN','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    browser=pw.chromium.launch(headless=True,executable_path=chrome if Path(chrome).is_file() else None)
    p=browser.new_page(viewport={'width':1340,'height':980})
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.set_default_timeout(3500)
    p.goto((root/'EarPulse.html').as_uri(),wait_until='load')
    assert not errors,errors
    def shot(n):
        if out:p.screenshot(path=str(out/(n+'.png')),full_page=True)
    def choose(v):p.select_option('#scenario',index=v)
    def rate():return p.inner_text('#rate')
    def match():
        frames=np.array(p.evaluate('result'),float);assert frames.shape==(960,10)
        x=np.ascontiguousarray(frames[:,1:5],dtype=np.int16);r=np.zeros((960,14),dtype=np.uint8)
        lib.replay(x.ctypes.data,960,int(not p.locator('#useRef').is_checked()),r.ctypes.data)
        assert np.array_equal(frames[:,5:9],r[:,[0,2,5,6]]),'Native C and Wasm disagree'
    def check():
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),p.viewport_size
        assert not errors,errors
    shot('pulse')
    for i in range(5):
        choose(i);match();check();print('Scenario',i,rate(),flush=True)
        if i==0:assert rate()=='72 bpm'
        if i==2:assert abs(int(rate().split()[0])-84)<=2 and 'False estimate' in p.inner_text('#reason')
        if i>=3:assert rate()=='— bpm'
    choose(1);p.uncheck('#useRef');match()
    with p.expect_download() as download:p.click('#saveCsv')
    download.value.save_as(tmp+'/record.csv')
    assert len(list(csv.reader(open(tmp+'/record.csv'))))==961
    adc=np.array(p.evaluate('result'),float)[:,1:5].astype('<i2')
    adc.tofile(tmp+'/fixture.bin')
    p.set_input_files('#recording',tmp+'/fixture.bin')
    p.get_by_text('Loaded 960 frames.',exact=False).wait_for()
    assert p.is_disabled('#dc') and np.array_equal(adc,np.asarray(p.evaluate('result'))[:,1:5])
    match()
    p.set_input_files('#recording',tmp+'/record.csv')
    p.get_by_text('File rejected.',exact=False).wait_for()
    assert not p.is_disabled('#dc')
    p.click('[data-page=board]');p.click('#boardSelect button:text-is("Link")')
    assert '1.87M' in p.inner_text('#detailTitle')
    p.click('#assemblySelect button:text-is("Solar build")')
    assert '2.49M' in p.inner_text('#detailTitle')
    shot('board')
    p.click('#xy g[data-ref="U1"]');assert 'Omit' in p.inner_text('#fit')
    p.click('#boardSelect button:text-is("Eye")');p.click('#flip');assert 'SFH' in p.inner_text('#detailTitle')
    p.click('[data-page=power]');check();shot('power')
    assert '0.338 mW' in p.inner_text('#solarResult')
    p.check('#high');assert '0.618 mW' in p.inner_text('#solarResult')
    assert '6.80 pF' in p.inner_text('#trimOut')
    p.fill('#peak','14.20');assert '6.80 pF' not in p.inner_text('#trimOut')
    p.select_option('#source',value='gap');assert '750' in p.inner_text('#sourceDescription')
    p.click('[data-page=build]');check();shot('assembly')
    for i,tag in enumerate(['Tag_NFC','Tag_PV','Clip_5mm']):
        p.locator('#type button').nth(i).click()
        p.wait_for_function('document.getElementById("tagview").naturalWidth>100')
        assert p.get_attribute('#cad','href').endswith(tag+'.step')
        check()
    for w in [320,385,768,1280]:
        p.set_viewport_size({'width':w,'height':920});p.emulate_media(color_scheme='dark' if w in (385,1280) else 'light')
        for k in ['pulse','board','power','build']:
            p.click('[data-page='+k+']');check()
            if w==385:shot('mobile-'+k)
    browser.close()
    print('PASS. 6720 ADC frames equivalent between native C and Wasm, export, capture reload and rejection, variants, net selection, supply, tuning, 3 mechanical assemblies and 4 viewport widths.')
