"""Run the built offline demo against a temporary local API in headless Chromium."""
import os, shutil, socket, subprocess, sys, time, urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parents[1]
configured_browser=os.getenv("NEXUS_BROWSER")
options=[configured_browser] if configured_browser else [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    shutil.which("chromium"), shutil.which("google-chrome"), shutil.which("msedge"),
]
edge=next((Path(candidate) for candidate in options if candidate and Path(candidate).is_file()), None)
if edge is None: raise SystemExit("Set NEXUS_BROWSER to the path of a Chromium browser")
if not (root / "frontend" / "dist" / "index.html").is_file():
    raise SystemExit("Build the frontend first: npm run build from frontend/")
with socket.socket() as probe:
    probe.bind(("127.0.0.1",0))
    port=probe.getsockname()[1]
js="""
const click=(label,fn)=>wait(()=>[...document.querySelectorAll('button')].find(b=>b.textContent.trim()===label&&!b.disabled),b=>{b.click();if(fn)fn();});
function wait(get,use){let n=0;const id=setInterval(()=>{const x=get();if(x){clearInterval(id);use(x);}else if(++n>400){clearInterval(id);}},20);}
wait(()=>document.querySelector('#operator'),input=>{
 Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(input,'local-test-only');
 input.dispatchEvent(new Event('input',{bubbles:true}));
 click('Load repositories',()=>click('Run offline CSV demo',()=>
   wait(()=>document.body.textContent.includes('Reference fix verified'),()=>
     click('Validate pagination candidate',()=>click('Approve exact patch',()=>click('Prepare local handoff'))))));
});
"""
with TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    env={**os.environ,"NEXUS_DB_PATH":str(Path(folder,"smoke.sqlite3")),"NEXUS_LOCAL_TOKEN":"local-test-only","NEXUS_REPOSITORIES":"{}","NEXUS_ENABLE_OFFLINE_DEMO":"1"}
    boot="from app import app; from fastapi.staticfiles import StaticFiles; from fastapi.responses import HTMLResponse; from pathlib import Path; import uvicorn; dist=Path('../../frontend/dist'); app.get('/')(lambda: HTMLResponse((dist/'index.html').read_text(encoding='utf-8').replace('</body>', '<script>'+"+repr(js)+"+'</script></body>'))); app.mount('/', StaticFiles(directory=dist, html=True), name='web'); uvicorn.run(app, host='127.0.0.1', port="+str(port)+")"
    server=subprocess.Popen([sys.executable,"-c",boot],cwd=root/"backend"/"api",env=env)
    try:
        base=f"http://127.0.0.1:{port}"
        for _ in range(55):
            try:
                with urllib.request.urlopen(base+"/api/health",timeout=.5) as response:
                    assert response.status==200
                break
            except OSError:
                if server.poll() is not None: raise
                time.sleep(.2)
        else: raise SystemExit("Server unavailable")
        for width in (1280,390):
            result=subprocess.run([edge,"--headless=new","--disable-gpu","--disable-background-networking","--no-first-run",f"--user-data-dir={folder}/edge-{width}",f"--window-size={width},800","--virtual-time-budget=12000","--dump-dom",base],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=45)
            assert result.returncode==0,result.stderr[-400:]
            for text in ("Reference fix verified","Broken baseline: 1 of 2 passed","Reference fix: 2 of 2 passed","Identical tests in both runs.", "Candidate verified", "Handoff ready. Nothing pushed to GitHub."):
                assert text in result.stdout, (text,result.stdout[-1300:])
            print(f"Offline CSV and approved pagination handoff rendered at requested {width}px",flush=True)
    finally:
        server.terminate()
        server.wait(timeout=10)
