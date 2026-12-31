# -*- coding: utf-8 -*-
"""
每日岗位挖掘更新（CI 版，供 GitHub Actions 调用）
流程：并发渲染企业招聘页（async，4 路并发）→ 提取在招岗位 → 严格清洗 → 对比更新岗位级快照（保守策略）
数据真实性红线：抓不到就保持原样，不删除数据，新增需通过严清洗（≥3 个岗位）。
"""
import asyncio, json, re, sqlite3, sys, time

DB = "jobs.db"
TODAY = time.strftime("%Y-%m-%d")
CONC = 4  # 并发页签数（GitHub 2 核 runner 安全值）

FUNC = re.compile(r'工程师|专员|经理|助理|顾问|分析师|管培生|培训生|审计|研究|设计|运营|策划|销售|客服|法务|会计|人力|投资|银行|信贷|风险|合规|产品|数据|算法|技术|行政|财务|市场|营销|咨询|研发|测试|开发|岗|员|医生|编辑|外贸|税务|总监|负责人|交易员|核保|商务|采购|招商|职能|管培|营销员|研究员')
MGMT = re.compile(r'财务|审计|税务|会计|人力|行政|市场|营销|销售|运营|投资|银行|信贷|风险|合规|咨询|法务|供应链|物流|外贸|管培|商务|招商|采购|金融|职能|组训|理财|财富|客户|渠道|品牌|推广|内容|电商|直播|项目运营|增长')
TECH = re.compile(r'工程师|算法|研发|开发|测试|硬件|软件|前端|后端|AI|大数据|仿真|传感|系统|技术类|工艺|制造')
IMPURE = re.compile(r'岗位职责|岗位要求|岗位介绍|产品介绍|职能简介|职能分类|在线客服|未来技术|全球AIoT|全球市场|多元岗位|详情$|一站式|职通|一键|招聘|体系|子公司|类别|岗位类别|每人|香港特别|股份|研究院|故事|精粹|准则|员工|投资者|硕士|博士|大学|学院|及递|党委|监察部|95548|投资需谨慎|公司债券|大赛|荣获|成功发行|专属|内推码|伙伴|经验者优先|怎能|奥里给|超级棒|挖掘|轮岗机制|海外营销中心|中国投资有限责任|监督管理委员会|成员企业|入职\d+年|文化$|尖子班|全放送|海量|亿件|参与|支持：|破浪|深耕|个岗位$|专项$|手机银行|自助银行|理财产品查询|校招咨询')


def clean(j):
    j = j.strip()
    has_id = bool(re.search(r'\(J\d{4,}\)', j))
    if not (4 <= len(j) <= 40):
        return None
    if IMPURE.search(j):
        return None
    if not has_id and j.count('的') >= 1:
        return None
    if not FUNC.search(j):
        return None
    return j


def extract_from_text(text):
    out, seen = [], set()
    for line in re.split(r'\n|\||\t', text or ''):
        c = clean(line.strip())
        if c and c not in seen:
            seen.add(c)
            out.append(c)
        if len(out) >= 30:
            break
    return out


async def scan_one(context, item):
    comp, url = item["company"], item["url"]
    jobs = []
    try:
        pg = await context.new_page()
        try:
            await pg.route("**/*", lambda r: asyncio.ensure_future(
                r.abort() if r.request.resource_type in ("image", "media", "font") else r.continue_()))
        except Exception:
            pass
        await pg.goto(url, timeout=20000, wait_until="domcontentloaded")
        await pg.wait_for_timeout(5000)
        jobs = extract_from_text(await pg.evaluate("document.body.innerText"))
        if len(jobs) < 3:
            links = await pg.evaluate("""() => {
                const out = [];
                for (const a of document.querySelectorAll('a')) {
                    const t = (a.textContent||'').trim();
                    if (/校园|校招|职位|岗位|campus|jobs|position/i.test(t) && a.href && a.href.startsWith('http')) out.push(a.href);
                }
                return [...new Set(out)].slice(0, 2);
            }""")
            for link in links:
                if len(jobs) >= 3:
                    break
                try:
                    await pg.goto(link, timeout=18000, wait_until="domcontentloaded")
                    await pg.wait_for_timeout(5500)
                    more = extract_from_text(await pg.evaluate("document.body.innerText"))
                    if len(more) > len(jobs):
                        jobs = more
                except Exception:
                    pass
        await pg.close()
    except Exception:
        pass
    return comp, jobs


async def scan_all(targets):
    from playwright.async_api import async_playwright
    results = {}
    sem = asyncio.Semaphore(CONC)
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"])
        done = [0]

        async def worker(item):
            async with sem:
                ctx = await browser.new_context(viewport={"width": 1400, "height": 900})
                try:
                    comp, jobs = await scan_one(ctx, item)
                    if jobs:
                        results[comp] = jobs
                finally:
                    await ctx.close()
                done[0] += 1
                if done[0] % 40 == 0:
                    print(f"  进度 {done[0]}/{len(targets)}", flush=True)

        await asyncio.gather(*[worker(t) for t in targets])
        await browser.close()
    return results


def update_db(results, pos_comps):
    con = sqlite3.connect(DB)
    updated, added, unchanged = 0, 0, 0
    for comp, jobs in results.items():
        final = list(dict.fromkeys(jobs))
        if len(final) < 3:
            continue
        row = con.execute("select job_id, title, requirement from jobs where company=? limit 1", (comp,)).fetchone()
        if not row:
            continue
        job_id, title, req = row
        if comp in pos_comps:
            m = re.search(r'在招岗位快照（(.+?)），共\s*(\d+)', req or '')
            old = set(x.strip() for x in m.group(1).rstrip('等').split('、')) if m else set()
            new_items = [j for j in final if j not in old]
            if not new_items and m:
                unchanged += 1
                continue
            base_title = re.sub(r'（在招：.*$', '', title).strip()
            show = '、'.join(final[:5]) + ('等' if len(final) > 5 else '')
            new_title = base_title if len(base_title) + len(show) > 55 else f'{base_title}（在招：{show}）'
            jlist = '、'.join(final[:8])
            suffix = '等' if len(final) > 8 else ''
            mark = f'{TODAY} 复核更新' if new_items else f'{TODAY} 复核一致'
            new_req = f'{comp}官方招聘系统在招岗位快照（{jlist}{suffix}，共 {len(final)} 个，{mark}）：岗位批次与截止时间以「直达官网网申」当前页面为准。'
            con.execute("update jobs set title=?, requirement=? where job_id=?", (new_title, new_req, job_id))
            updated += 1
        else:
            mg = [j for j in final if MGMT.search(j) and not (TECH.search(j) and not re.search(r'\(J\d{4,}\)', j))]
            if len(mg) < 3:
                continue
            base_title = re.sub(r'（在招：.*$', '', title).strip()
            show = '、'.join(mg[:5]) + ('等' if len(mg) > 5 else '')
            new_title = base_title if len(base_title) + len(show) > 55 else f'{base_title}（在招：{show}）'
            jlist = '、'.join(mg[:8])
            suffix = '等' if len(mg) > 8 else ''
            new_req = f'{comp}官方招聘系统在招岗位快照（{jlist}{suffix}，共 {len(mg)} 个，{TODAY} 抓取）：岗位批次与截止时间以「直达官网网申」当前页面为准。'
            con.execute("update jobs set title=?, requirement=? where job_id=?", (new_title, new_req, job_id))
            added += 1
    con.commit()
    con.close()
    print(f"挖掘完成：更新 {updated} 家（一致 {unchanged}）| 新增岗位级 {added} 家", flush=True)


if __name__ == "__main__":
    con = sqlite3.connect(DB)
    rows = con.execute("select distinct company, apply_url from jobs where apply_url like 'http%' order by company").fetchall()
    pos_comps = set(r[0] for r in con.execute("select distinct company from jobs where requirement like '%在招岗位快照%'"))
    con.close()
    targets = [{"company": c, "url": u} for c, u in rows if u.startswith('http')]
    print(f"[{TODAY}] 开始每日岗位挖掘（{len(targets)} 家，{CONC} 路并发）", flush=True)
    results = asyncio.run(scan_all(targets))
    print(f"抓到岗位清单 {len(results)} 家", flush=True)
    update_db(results, pos_comps)
    import subprocess
    subprocess.run([sys.executable, "build_html.py"], check=True)
    print("每日挖掘完成", flush=True)
