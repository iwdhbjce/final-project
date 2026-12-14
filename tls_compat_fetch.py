#!/usr/bin/env python3
"""兼容旧式 TLS 重协商的网页抓取工具（金融企业老网关）"""
import socket, ssl, sys, gzip, zlib

def fetch(url, timeout=15, max_redirect=5):
    host, path = parse(url)
    for _ in range(max_redirect):
        code, headers, body = _get(host, path, timeout)
        if code in (301, 302, 303, 307, 308):
            loc = headers.get('location', '')
            if loc.startswith('http'):
                host, path = parse(loc)
            elif loc.startswith('/'):
                path = loc
            else:
                return code, body
            continue
        return code, body
    return code, body

def parse(url):
    url = url.replace('https://', '').replace('http://', '')
    host = url.split('/')[0]
    path = '/' + url[len(host):] if '/' in url else '/'
    return host, path

def _get(host, path, timeout):
    ctx = ssl.create_default_context()
    ctx.options |= 0x4  # SSL_OP_LEGACY_SERVER_CONNECT
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    ctx.set_ciphers('DEFAULT@SECLEVEL=1')
    s = socket.create_connection((host, 443), timeout=timeout)
    ss = ctx.wrap_socket(s, server_hostname=host)
    ss.send(f'GET {path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: Mozilla/5.0 (Windows NT 10.0) Chrome/120\r\nAccept: text/html,application/json\r\nAccept-Encoding: gzip\r\nConnection: close\r\n\r\n'.encode())
    raw = b''
    while True:
        try:
            chunk = ss.recv(65536)
        except Exception:
            break
        if not chunk: break
        raw += chunk
    ss.close()
    head, _, body = raw.partition(b'\r\n\r\n')
    lines = head.decode('utf-8', errors='replace').split('\r\n')
    code = int(lines[0].split(' ')[1]) if len(lines[0].split(' ')) > 1 else 0
    headers = {}
    for l in lines[1:]:
        if ':' in l:
            k, v = l.split(':', 1)
            headers[k.strip().lower()] = v.strip()
    if 'gzip' in headers.get('content-encoding', ''):
        try: body = gzip.decompress(body)
        except Exception: pass
    return code, headers, body.decode('utf-8', errors='replace')

if __name__ == '__main__':
    for u in sys.argv[1:]:
        code, body = fetch(u)
        print(f'{u} → {code} ({len(body)}B)')
