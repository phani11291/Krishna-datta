"""Verify tunnel discovery and that credentials never enter launch arguments."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

spec = importlib.util.spec_from_file_location(
    'public_demo', Path(__file__).resolve().parents[1] / 'scripts' / 'public_demo.py')
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


@pytest.mark.parametrize('suffix', ['app', 'dev'])
def test_discovers_started_ngrok_tunnel(suffix):
    url = f'https://example.ngrok-free.{suffix}'
    log = 'partial JSON\n' + json.dumps({'msg': 'started tunnel', 'url': url})
    assert demo.tunnel_url('ngrok', log) == url


@pytest.mark.parametrize('event', [
    {'msg': 'failed', 'url': 'https://example.ngrok-free.app'},
    {'msg': 'started tunnel', 'url': 'http://example.ngrok-free.app'},
    {'msg': 'started tunnel', 'url': 'https://example.ngrok-free.app.evil.com'},
    {'msg': 'started tunnel', 'url': None},
])
def test_rejects_unusable_ngrok_urls(event):
    assert demo.tunnel_url('ngrok', json.dumps(event)) is None


def test_ngrok_disables_request_inspection_and_uses_private_config_path(tmp_path):
    args = SimpleNamespace(provider='ngrok', ngrok=str(tmp_path / 'ngrok.exe'),
                           ngrok_config=tmp_path / 'private config.yml')
    command = demo.tunnel_command(args, 'http://127.0.0.1:8508')
    assert '--inspect=false' in command
    assert command[-2:] == ['--config', str(args.ngrok_config.resolve())]
    assert not any('authtoken' in value for value in command)


def test_cloudflare_discovery_remains_supported():
    assert demo.tunnel_url('cloudflare', 'Visit https://one-two.trycloudflare.com') == 'https://one-two.trycloudflare.com'
