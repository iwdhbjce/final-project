#!/usr/bin/env python3
"""兼容旧式 TLS 重协商的网页抓取工具（金融企业老网关）"""
import socket, ssl, sys, gzip
from urllib.parse import urljoin, urlsplit

def fetch(url, timeout=15, max_redirect=5):
    current = url
    for _ in range(max_redirect + 1):
        host, path = parse(current)
        code, headers, body = _get(host, path, timeout)
        if code in (301, 302, 303, 307, 308):
            loc = headers.get('location', '')
            if not loc:
                return code, body
            current = urljoin(current, loc)
            continue
        return code, body
    raise RuntimeError(f"重定向超过上限（{max_redirect}）：{url}")

def parse(url):
    parts = urlsplit(url)
    if parts.scheme.lower() != 'https' or not parts.hostname:
        raise ValueError(f"仅支持有效的 HTTPS URL：{url}")
    host = parts.hostname
    if parts.port not in (None, 443):
        raise ValueError(f"不支持 HTTPS 非标准端口：{url}")
    path = (parts.path or '/') + (('?' + parts.query) if parts.query else '')
    return host, path

def _dechunk(raw):
    out = bytearray()
    while raw:
        end = raw.find(b'\r\n')
        if end < 0:
            raise ValueError('Malformed chunked response')
        size_line = raw[:end].split(b';', 1)[0].strip()
        try:
            size = int(size_line, 16)
        except ValueError as exc:
            raise ValueError('Malformed chunk size') from exc
        raw = raw[end + 2:]
        if size == 0:
            return bytes(out)
        if len(raw) < size + 2 or raw[size:size + 2] != b'\r\n':
            raise ValueError('Truncated chunked response')
        out.extend(raw[:size])
        raw = raw[size + 2:]
    raise ValueError('Missing chunk terminator')

def _get(host, path, timeout):
    ctx = ssl.create_default_context()
    ctx.options |= 0x4  # SSL_OP_LEGACY_SERVER_CONNECT
    # Keep the legacy renegotiation compatibility option, but still validate
    # the certificate and hostname. A compatibility fetch must not silently
    # turn TLS into an unauthenticated connection.
    ctx.set_ciphers('DEFAULT@SECLEVEL=1')
    s = socket.create_connection((host, 443), timeout=timeout)
    ss = ctx.wrap_socket(s, server_hostname=host)
    ss.send(f'GET {path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: Mozilla/5.0 (Windows NT 10.0) Chrome/120\r\nAccept: text/html,application/json\r\nAccept-Encoding: gzip\r\nConnection: close\r\n\r\n'.encode())
    raw = b''
    while True:
        try:
            chunk = ss.recv(65536)
        except socket.timeout:
            ss.close()
            raise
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
    if 'chunked' in headers.get('transfer-encoding', '').lower():
        body = _dechunk(body)
    if 'gzip' in headers.get('content-encoding', '').lower():
        body = gzip.decompress(body)
    return code, headers, body.decode('utf-8', errors='replace')

if __name__ == '__main__':
    for u in sys.argv[1:]:
        code, body = fetch(u)
        print(f'{u} → {code} ({len(body)}B)')
