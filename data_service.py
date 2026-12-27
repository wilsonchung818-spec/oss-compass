"""Non-blocking public snapshot transport with a bundled fallback."""
from __future__ import annotations
import base64
import json
import threading
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
RAW = 'https://raw.githubusercontent.com/wilsonchung818-spec/oss-compass/main/data/dashboard.json'
API = 'https://api.github.com/repos/wilsonchung818-spec/oss-compass/contents/data/dashboard.json'
_lock = threading.Lock()
_state = {'data': None, 'error': '', 'running': False, 'attempt': 0.0}

def validate(data):
    if not isinstance(data, dict) or not isinstance(data.get('repos'), list) or not data['repos']:
        raise ValueError('快照中缺少有效项目列表')
    if not all(isinstance(r, dict) and isinstance(r.get('name'), str) and isinstance(r.get('stars'), (int, float)) for r in data['repos']):
        raise ValueError('快照项目格式不正确')
    return data

def _get(url, timeout=8):
    req = Request(url, headers={'User-Agent': 'OSS-Compass/2.0', 'Accept': 'application/vnd.github+json'})
    with urlopen(req, timeout=timeout) as response:
        return json.load(response)

def _refresh():
    error = ''
    data = None
    try:
        try:
            data = validate(_get(RAW))
        except Exception:
            payload = _get(API, timeout=6)
            if payload.get('encoding') != 'base64':
                raise ValueError('备用数据接口未返回完整文件')
            data = validate(json.loads(base64.b64decode(payload['content'])))
    except Exception as exc:
        error = f'{type(exc).__name__}：在线快照暂时无法读取，保留现有数据。'
    with _lock:
        if data and (not _state['data'] or data.get('generatedAt', '') >= _state['data'].get('generatedAt', '')):
            _state['data'] = data
        _state.update(error=error, running=False)

def snapshot(force=False):
    """Returns immediately from disk/memory; network work runs in one daemon thread."""
    try:
        local = validate(json.loads((ROOT / 'data/dashboard.json').read_text(encoding='utf-8')))
    except (OSError, ValueError):
        local = None
    with _lock:
        current = _state['data']
        if local and (not current or local.get('generatedAt', '') > current.get('generatedAt', '')):
            _state['data'] = local
        if not _state['running'] and (force or time.monotonic() - _state['attempt'] >= 300):
            _state.update(running=True, attempt=time.monotonic())
            threading.Thread(target=_refresh, daemon=True, name='compass-snapshot').start()
        result = _state['data']
        if result:
            explanations = {r['name'].casefold(): r for r in (local or {}).get('repos', [])}
            result = {**result, 'repos': [
                {**r,
                 'introduction': r.get('introduction') or explanations.get(r['name'].casefold(), {}).get('introduction') or r.get('description') or '项目尚未提供可用描述。',
                 'useCases': r.get('useCases') or explanations.get(r['name'].casefold(), {}).get('useCases') or '用途资料不足，建议先查看 README 与示例。',
                 'explanationSource': r.get('explanationSource') or explanations.get(r['name'].casefold(), {}).get('explanationSource') or '项目原描述；用途尚待确认'}
                for r in result['repos']
            ]}
        return result, {'error': _state['error'], 'running': _state['running']}

def filter_repos(repos, period='daily', category='all', language='', query='', saved=None, only_new=False, now=None):
    from datetime import datetime, timezone
    now = now or datetime.now(timezone.utc)
    q = query.casefold().strip()
    result = []
    for r in repos:
        if category != 'all' and r.get('group') != category:
            continue
        if language and r.get('language') != language:
            continue
        if saved is not None and r['name'] not in saved:
            continue
        if q and q not in ' '.join([r['name'], r.get('description') or '', r.get('introduction') or '', r.get('useCases') or '', ' '.join(r.get('topics') or [])]).casefold():
            continue
        if only_new:
            try:
                age = (now - datetime.fromisoformat(r['createdAt'].replace('Z', '+00:00'))).total_seconds()
                if not 0 <= age <= 30 * 86400:
                    continue
            except (KeyError, ValueError, TypeError):
                continue
        if period != 'total' and r.get('growth', {}).get(period, {}).get('value') is None:
            continue
        result.append(r)
    return sorted(result, key=lambda r: (r['stars'] if period == 'total' else r['growth'][period]['value'], r['stars']), reverse=True)
