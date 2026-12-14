#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
岗位链接每日复核脚本（本地 / GitHub Actions 云端均可运行）：
1. 遍历 jobs.db 全部岗位的网申链接（apply_url），逐条重新探测可达性
2. 更新 link_valid 与 last_check（复核日期），不删除、不新增岗位（不虚构数据）
3. 重建 index.html —— 页面每张卡片显示「最近复核：日期 · 可达/暂不可达」

判定规则与调研阶段一致：HTTP 200 + 响应体 >400B + 标题无 404/错误字样。
SPA 兜底页仅代表门户可达，岗位是否仍在挂以人工点开官网为准（页面已有提示）。
"""
import sqlite3, re, sys, datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from tls_compat_fetch import fetch

ROOT = Path(__file__).resolve().parent
DB = ROOT / "jobs.db"
TODAY = datetime.date.today().isoformat()

BAD_TITLE = re.compile(r'404|not\s*found|错误|无法访问|页面不存在|系统繁忙', re.I)

UA_PC = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
UA_MAC = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/17'

def _probe_noverify(url, timeout=15):
    """SSL 证书校验失败时的回退探测：跳过证书校验直接判定可达性（安永等站点证书配置问题但可访问）"""
    import socket, ssl
    from urllib.parse import urlsplit
    p = urlsplit(url)
    host, path = p.hostname, p.path or "/"
    if p.query: path += "?" + p.query
    ctx = ssl._create_unverified_context()
    cookies = {}
    for _ in range(4):  # 跟随同站重定向并维持 Cookie（如安永 302 自跳需会话）
        ss = socket.create_connection((host, 443), timeout=timeout)
        ss = ctx.wrap_socket(ss, server_hostname=host)
        head = f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: {UA_MAC}\r\nAccept: text/html\r\nConnection: close\r\n"
        if cookies:
            head += "Cookie: " + "; ".join(f"{k}={v}" for k, v in cookies.items()) + "\r\n"
        ss.send((head + "\r\n").encode())
        raw = b""
        while True:
            try: c = ss.recv(65536)
            except Exception: break
            if not c: break
            raw += c
        ss.close()
        htxt, _, body = raw.partition(b"\r\n\r\n")
        lines = htxt.decode("utf8", "replace").split("\r\n")
        code = int(lines[0].split(" ")[1]) if len(lines[0].split(" ")) > 1 else 0
        loc = next((l.split(":", 1)[1].strip() for l in lines if l.lower().startswith("location")), "")
        for l in lines:
            if l.lower().startswith("set-cookie"):
                kv = l.split(":", 1)[1].split(";")[0].strip()
                k, _, v = kv.partition("=")
                cookies[k] = v
        if code in (301, 302, 303, 307, 308) and loc:
            if loc.startswith("/"):
                path = loc
            elif "/" in loc.replace("https://", "").replace("http://", ""):
                u = loc.replace("https://", "").replace("http://", "")
                host = u.split("/")[0]
                path = u[len(host):] or "/"
            continue
        break
    btext = body.decode("utf8", "replace")
    return code, btext

def probe(url):
    """返回 (ok: bool, note: str)。多级重试：URL https 升级 → 默认 UA → Mac UA（部分 WAF 只拦特定 UA）"""
    if not url:
        return False, "无链接"
    from spa_api import req as _req
    candidates = []
    if url.startswith("http://"):
        candidates.append(url.replace("http://", "https://", 1))  # 先试 https 升级
    candidates.append(url)
    last = ""
    code, body = 0, ""
    for u in candidates:
        for ua_tag, use_mac in (("", False), ("MacUA", True)):
            try:
                if use_mac:
                    code, body = _req(u, timeout=12, headers={"User-Agent": UA_MAC})
                else:
                    code, body = fetch(u, timeout=12)
            except Exception as e:
                last = type(e).__name__ + ": " + str(e)[:60]
                # SSL 证书校验失败：跳过校验重试（站点证书配置问题但可访问，如安永）
                if "CERTIFICATE_VERIFY_FAILED" in str(e) or "SSL" in type(e).__name__:
                    try:
                        code, body = _probe_noverify(u, timeout=15)
                        if code == 200 and len(body) > 400:
                            tm = re.search(r'<title[^>]*>(.*?)</title>', body, re.I | re.S)
                            if not (tm and BAD_TITLE.search(tm.group(1))):
                                return True, "OK（跳过证书校验）"
                    except Exception as e2:
                        last = type(e2).__name__
                # https→http 降级重定向被拒时，直接探测重定向目标
                if "拒绝不安全的重定向目标" in str(e):
                    m = re.search(r"(http://[^'\"\s]+)", str(e))
                    if m:
                        try:
                            host = m.group(1).replace("http://", "").split("/")[0]
                            path = m.group(1).replace("http://", "")[len(host):] or "/"
                            code, _, body, _ = _moka_fetch(host, path, {})
                            if code == 200 and len(body) > 400:
                                tm = re.search(r'<title[^>]*>(.*?)</title>', body, re.I | re.S)
                                if not (tm and BAD_TITLE.search(tm.group(1))):
                                    return True, "OK（重定向目标）"
                        except Exception as e2:
                            last = type(e2).__name__
                continue
        if code == 200 and len(body) > 400:
            m = re.search(r'<title[^>]*>(.*?)</title>', body, re.I | re.S)
            if m and BAD_TITLE.search(m.group(1)):
                last = "404/错误页"
                continue
            return True, "OK" + (f"（{ua_tag}）" if ua_tag else "")
        last = f"HTTP {code}" if code != 200 else "响应过小"
    return False, last

def _moka_fetch(host, path, cookies, ua=UA_MAC):
    """带 Cookie 会话的单次请求（Moka 302 自跳时无会话会循环重定向）"""
    from spa_api import _connect, dechunk
    import gzip
    ss = _connect(host, 20)
    head = f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: {ua}\r\nAccept: text/html,application/json\r\nAccept-Encoding: gzip\r\nConnection: close\r\n"
    if cookies:
        head += "Cookie: " + "; ".join(f"{k}={v}" for k, v in cookies.items()) + "\r\n"
    ss.send(head.encode() + b"\r\n")
    raw = b""
    while True:
        try:
            c = ss.recv(65536)
        except Exception:
            break
        if not c:
            break
        raw += c
    ss.close()
    htxt, _, bbody = raw.partition(b"\r\n\r\n")
    lines = htxt.decode("utf8", "replace").split("\r\n")
    code = int(lines[0].split(" ")[1]) if len(lines[0].split(" ")) > 1 else 0
    loc = next((l.split(":", 1)[1].strip() for l in lines if l.lower().startswith("location")), None)
    for l in lines:
        if l.lower().startswith("set-cookie"):
            kv = l.split(":", 1)[1].split(";")[0].strip()
            k, _, v = kv.partition("=")
            cookies[k] = v
    if "chunked" in htxt.decode("utf8", "replace").lower():
        bbody = dechunk(bbody)
    try:
        bbody = gzip.decompress(bbody)
    except Exception:
        pass
    return code, loc, bbody.decode("utf8", "replace"), cookies

def probe_with_session(url):
    """Moka 类站点：302 自跳时携带 Set-Cookie 重试（无会话会无限重定向）"""
    if "mokahr.com" not in url:
        return probe(url)
    u = url.replace("https://", "").replace("http://", "")
    host = u.split("/")[0]
    path = u[len(host):] or "/"
    cookies = {}
    for _ in range(2):
        try:
            code, loc, body, cookies = _moka_fetch(host, path, cookies)
        except Exception as e:
            return False, type(e).__name__
        if code == 200 and len(body) > 400:
            return True, "OK（Cookie 会话）"
    return False, "会话重试失败"

def main():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    columns = {row[1] for row in con.execute("PRAGMA table_info(jobs)")}
    if "last_check" not in columns:
        con.execute("ALTER TABLE jobs ADD COLUMN last_check TEXT")
    if "check_note" not in columns:
        con.execute("ALTER TABLE jobs ADD COLUMN check_note TEXT")
    rows = con.execute("SELECT job_id, apply_url, source_url, check_note FROM jobs").fetchall()
    # 网申链接 + 来源链接都复核；同 URL 去重探测
    urls = {}
    for r in rows:
        for col in ("apply_url", "source_url"):
            u = r[col]
            if u and u not in urls:
                urls[u] = None
    print(f"待复核链接 {len(urls)} 个，开始并行探测（20 线程）…", flush=True)
    with ThreadPoolExecutor(max_workers=20) as ex:
        results = dict(zip(urls.keys(), ex.map(probe_with_session, urls.keys())))
    ok_n = sum(1 for v in results.values() if v[0])
    print(f"探测完成：可达 {ok_n} / {len(results)}（{TODAY}）", flush=True)

    # link_valid 严格表示 apply_url 的探测结果；来源页状态只作为说明，不能让坏投递链接看起来可用。
    # 自动探测信息单独标记，保留 check_note 中的人工岗位核验与搜索证据。
    def compose_note(existing, apply_ok, apply_note, source_ok, source_note):
        note = existing or ""
        note = re.sub(r"(?m)^自动链接探测：.*(?:\n|$)", "", note).strip()
        auto = (
            f"自动链接探测：{TODAY}；网申入口{'可达' if apply_ok else '暂不可达'}（{apply_note}）；"
            f"来源页{'可达' if source_ok else '暂不可达'}（{source_note}）"
        )
        return f"{note}\n{auto}" if note else auto

    for r in rows:
        apply_ok, apply_note = results.get(r["apply_url"], (False, "未探测"))
        source_ok, source_note = results.get(r["source_url"], (False, "未探测"))
        note = compose_note(r["check_note"] if "check_note" in r.keys() else "",
                            apply_ok, apply_note, source_ok, source_note)
        con.execute("UPDATE jobs SET link_valid=?, last_check=?, check_note=? WHERE job_id=?",
                    (1 if apply_ok else 0, TODAY, note, r["job_id"]))
    con.commit()
    con.close()
    print("jobs.db 复核完成", flush=True)

    # 重建网页
    import subprocess
    subprocess.run([sys.executable, str(ROOT / "build_html.py")], check=True, cwd=ROOT)
    print("index.html 已重建（卡片含最近复核信息）", flush=True)

if __name__ == "__main__":
    main()
