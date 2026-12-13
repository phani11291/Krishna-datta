"""Share the local evaluation app through a free, temporary Cloudflare URL.

Use the project virtual-environment Python. Ctrl+C stops only children started
by this launcher. Existing Ollama services and ticket databases are retained.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def healthy(url):
    try:
        with urlopen(url, timeout=2) as response:
            return response.status == 200
    except (URLError, TimeoutError):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cloudflared', default=shutil.which('cloudflared'))
    parser.add_argument('--port', type=int, default=8507)
    parser.add_argument('--state-dir', type=Path, default=ROOT/'.public-demo')
    args = parser.parse_args()
    if not args.cloudflared or not Path(args.cloudflared).is_file():
        parser.error('Supply --cloudflared with the official cloudflared executable path.')
    if not 1024 <= args.port <= 65535:
        parser.error('Choose a port between 1024 and 65535.')
    with socket.socket() as check:
        check.bind(('127.0.0.1', args.port))
    state_dir = args.state_dir.resolve()
    state_dir.mkdir(parents=True, exist_ok=True)
    database = ROOT/'data'/'evaluation-public.db'
    environment = {k:v for k,v in os.environ.items()
                   if not k.startswith(('LLM_', 'OLLAMA_', 'OPENAI_', 'ANTHROPIC_', 'LANGSMITH_', 'LANGCHAIN_'))
                   and k not in {'PYTHONPATH','PYTHONHOME','VIRTUAL_ENV','DATABASE_PATH','KNOWLEDGE_PATH'}}
    environment.update(LLM_PROVIDER='ollama', OLLAMA_MODEL='qwen2.5:3b',
                       OLLAMA_BASE_URL='http://127.0.0.1:11434', OLLAMA_HOST='127.0.0.1:11434',
                       DATABASE_PATH=str(database), PYTHONUTF8='1', PYTHONNOUSERSITE='1')
    children = []
    handles = []
    receipt = {'database':str(database), 'local_url':f'http://127.0.0.1:{args.port}',
               'public_url':None, 'status':'starting', 'launcher_pid':os.getpid(), 'children':[]}

    def save():
        (state_dir/'session.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')

    def launch(label, command):
        output=(state_dir/f'{label}.log').open('w',encoding='utf-8')
        handles.append(output)
        child=subprocess.Popen(command,cwd=ROOT,env=environment,stdout=output,stderr=subprocess.STDOUT,
                               creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        children.append(child)
        receipt['children'].append({'label':label,'pid':child.pid})
        save()
        return child

    def stop(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    try:
        if not healthy('http://127.0.0.1:11434/api/tags'):
            ollama=shutil.which('ollama')
            if not ollama:
                raise RuntimeError('Start Ollama and install qwen2.5:3b first.')
            launch('ollama',[ollama,'serve'])
            deadline=time.monotonic()+60
            while not healthy('http://127.0.0.1:11434/api/tags'):
                if time.monotonic()>deadline:
                    raise RuntimeError('Ollama did not become ready.')
                time.sleep(.5)
        print('Checking the real-model agent and all three tools using a temporary test database...',flush=True)
        subprocess.run([sys.executable,'-X','utf8','scripts/smoke_test_agent.py'],cwd=ROOT,env=environment,check=True,timeout=300)
        subprocess.run([sys.executable,'scripts/seed_database.py'],cwd=ROOT,env=environment,check=True,timeout=60)
        app=launch('streamlit',[sys.executable,'-m','streamlit','run','app.py',
                               '--server.address=127.0.0.1',f'--server.port={args.port}',
                               '--server.headless=true','--server.enableAgentApi=false',
                               '--browser.gatherUsageStats=false'])
        deadline=time.monotonic()+90
        while not healthy(receipt['local_url']+'/_stcore/health'):
            if app.poll() is not None or time.monotonic()>deadline:
                raise RuntimeError('Orbit failed to start. Inspect streamlit.log.')
            time.sleep(.5)
        print('Local app ready. Starting temporary public tunnel...',flush=True)
        tunnel=launch('cloudflared',[str(Path(args.cloudflared).resolve()),'tunnel','--no-autoupdate',
                                    '--protocol','http2','--url',receipt['local_url']])
        deadline=time.monotonic()+120
        while not receipt['public_url']:
            log=(state_dir/'cloudflared.log').read_text(encoding='utf-8',errors='replace')
            match=re.search(r'https://[a-z0-9-]+\.trycloudflare\.com',log)
            if match:
                receipt.update(public_url=match[0],status='tunnel-created')
                save()
                print('PUBLIC URL: '+receipt['public_url'],flush=True)
                print('Keep this launcher, Ollama and the computer running. Ctrl+C stops sharing.',flush=True)
                break
            if tunnel.poll() is not None or time.monotonic()>deadline:
                raise RuntimeError('Tunnel did not start. Inspect cloudflared.log.')
            time.sleep(.5)
        while True:
            if any(child.poll() is not None for child in children):
                raise RuntimeError('A required child process exited; inspect the session logs.')
            time.sleep(1)
    except KeyboardInterrupt:
        print('Stopping public sharing...',flush=True)
    finally:
        for child in reversed(children):
            if child.poll() is None:
                child.terminate()
        for child in reversed(children):
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)
        for handle in handles:
            handle.close()
        receipt['status']='stopped'
        save()


if __name__ == '__main__':
    main()
