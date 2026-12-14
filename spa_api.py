#!/usr/bin/env python3
"""SPA 后端 API 逆向工具：支持 GET/POST/自定义头（复用旧式 TLS 兼容）"""
import socket, ssl, gzip, json, re
from urllib.parse import urljoin, urlsplit

def dechunk(raw):
    out = b''
    rest = raw
    while rest:
        line_end = rest.find(b'\r\n')
        if line_end < 0:
            out += rest
            break
        size_str = rest[:line_end].strip()
        try:
            size = int(size_str.split(b';')[0], 16)
        except Exception:
            out += rest
            break
        rest = rest[line_end + 2:]
        if size == 0:
            break
        out += rest[:size]
        rest = rest[size:]
        if rest.startswith(b'\r\n'):
            rest = rest[2:]
    return out

def _connect(host, timeout=20):
    ctx = ssl.create_default_context()
    ctx.options |= 0x4
    ctx.set_ciphers('DEFAULT@SECLEVEL=1')
    s = socket.create_connection((host, 443), timeout=timeout)
    ss = ctx.wrap_socket(s, server_hostname=host)
    return ss

def req(url, method='GET', body=None, headers=None, timeout=20, max_redirect=3):
    current = url
    parts = urlsplit(current)
    if parts.scheme.lower() != 'https' or not parts.hostname or parts.port not in (None, 443):
        raise ValueError(f'仅支持有效的 HTTPS URL：{url}')
    host = parts.hostname
    path = (parts.path or '/') + (('?' + parts.query) if parts.query else '')
    h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0) Chrome/120',
         'Accept': 'application/json, text/html, */*',
         'Accept-Encoding': 'gzip', 'Connection': 'close'}
    if headers: h.update(headers)
    if body is not None and isinstance(body, (dict, list)):
        body = json.dumps(body)
    for redirect_i in range(max_redirect + 1):
        ss = _connect(host, timeout)
        head = f'{method} {path} HTTP/1.1\r\nHost: {host}\r\n'
        for k, v in h.items():
            if isinstance(v, (dict, list)): v = json.dumps(v)
            head += f'{k}: {v}\r\n'
        if body is not None:
            if isinstance(body, str): b = body.encode()
            else: b = str(body).encode()
            head += f'Content-Length: {len(b)}\r\n\r\n'
            ss.send(head.encode() + b)
        else:
            ss.send(head.encode() + b'\r\n')
        raw = b''
        while True:
            try: chunk = ss.recv(65536)
            except socket.timeout:
                ss.close()
                raise
            if not chunk: break
            raw += chunk
        ss.close()
        head_txt, _, bbody = raw.partition(b'\r\n\r\n')
        lines = head_txt.decode('utf-8', 'replace').split('\r\n')
        code = int(lines[0].split(' ')[1]) if len(lines[0].split(' ')) > 1 else 0
        hh = {}
        for l in lines[1:]:
            if ':' in l:
                k, v = l.split(':', 1)
                hh[k.strip().lower()] = v.strip()
        if 'chunked' in hh.get('transfer-encoding', ''):
            bbody = dechunk(bbody)
        if 'gzip' in hh.get('content-encoding', '').lower():
            bbody = gzip.decompress(bbody)
        if code in (301, 302, 303, 307, 308):
            loc = hh.get('location', '')
            if not loc:
                return code, bbody.decode('utf-8', 'replace')
            current = urljoin(current, loc)
            parts = urlsplit(current)
            if parts.scheme.lower() != 'https' or not parts.hostname or parts.port not in (None, 443):
                raise ValueError(f'拒绝不安全的重定向目标：{current}')
            host = parts.hostname
            path = (parts.path or '/') + (('?' + parts.query) if parts.query else '')
            if code == 303 or (code in (301, 302) and method.upper() == 'POST'):
                method, body = 'GET', None
                h.pop('Content-Type', None)
            continue
        return code, bbody.decode('utf-8', 'replace')
    raise RuntimeError(f'重定向超过上限（{max_redirect}）：{url}')

if __name__ == '__main__':
    import sys
    url = sys.argv[1]
    code, body = req(url, sys.argv[2] if len(sys.argv) > 2 else 'GET')
    print(code, len(body))
    print(body[:2000])
