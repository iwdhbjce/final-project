"""Convert selected company-level portal records into evidence-backed role snapshots."""
import json
import sqlite3
from pathlib import Path

DB = Path(__file__).with_name("jobs.db")
TODAY = "2026-12-15"

def seq(values):
    return json.dumps(values, ensure_ascii=False)

conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row
cur = conn.cursor()

def upsert_snapshot(company, title, *, job_type="校招", func="", tags=None,
                    city="全国", province="", published=None, deadline=None,
                    requirement="", apply_url=None, source_url=None, status="展示中",
                    check_note="", note_status="未能从公开页面确认当前招聘状态"):
    base = cur.execute("SELECT * FROM jobs WHERE company=? ORDER BY CASE WHEN requirement LIKE '%具体岗位、批次与截止时间请点击%' THEN 0 ELSE 1 END, job_id LIMIT 1", (company,)).fetchone()
    if not base:
        raise ValueError(f"No generic portal row for {company}")
    if isinstance(city, str):
        citylist = [] if city in ("全国", "") or (province and city == province) else [city]
        citystr = city
    else:
        citylist = list(city)
        citystr = "、".join(citylist) if citylist else "全国"
    provlist = [province] if province else []
    note = f"公开招聘页面岗位快照，核查日期 {TODAY}；{note_status}。" + (" " + check_note if check_note else "")
    source_url = source_url or base["source_url"]
    apply_url = apply_url or base["apply_url"]
    values = {
        "job_type": job_type, "title": title, "func_raw": func,
        "func_tags": seq(tags or []), "cities_raw": citystr,
        "cities": seq(citylist), "provinces": seq(provlist), "city_str": citystr,
        "published": published, "deadline": deadline, "requirement": requirement,
        "apply_url": apply_url, "source_url": source_url, "link_valid": 1,
        "status": status, "extracted_at": TODAY, "extract_mode": "official-public-search",
        "last_check": TODAY, "check_note": note,
    }
    # Reuse the generic entry row for the first confirmed role, then insert additional role rows.
    already = cur.execute("SELECT job_id FROM jobs WHERE company=? AND title=?", (company, title)).fetchone()
    if already:
        cur.execute("UPDATE jobs SET " + ",".join(f"{k}=?" for k in values) + " WHERE job_id=?", (*values.values(), already[0]))
    else:
        target = cur.execute("SELECT job_id FROM jobs WHERE company=? AND requirement LIKE '%具体岗位、批次与截止时间请点击%' ORDER BY job_id LIMIT 1", (company,)).fetchone()
        if target:
            cur.execute("UPDATE jobs SET " + ",".join(f"{k}=?" for k in values) + " WHERE job_id=?", (*values.values(), target[0]))
        else:
            cols = [r[1] for r in cur.execute("PRAGMA table_info(jobs)")]
            data = dict(base)
            data.update(values)
            data.pop("job_id", None)
            cur.execute("INSERT INTO jobs (" + ",".join(data) + ") VALUES (" + ",".join("?" for _ in data) + ")", tuple(data[c] for c in data))

# Uniqlo official Beisen role detail: 2027 UMC, published 2026-08-13, nationwide.
upsert_snapshot("优衣库", "2027迅销集团优衣库UMC经营管理培训生", func="零售经营管理", tags=["管培生", "零售", "门店运营"], city="全国", published="2026-08-13",
    requirement="专业不限，本科及以上；2026-01-01至2027-06-30毕业。英语须CET4≥425或页面列明的等效成绩；接受中国大陆全国调动；OFFER前须完成累计80小时店铺实践。发展目标为店长及零售经营人才。招聘是否仍开放以官方职位页为准。",
    apply_url="https://uniqlo.zhiye.com/campus/detail?jobAdId=b4f2dd8d-3a74-4f0f-b4a9-d0cc4398db96", source_url="https://uniqlo.zhiye.com/campus/detail?jobAdId=b4f2dd8d-3a74-4f0f-b4a9-d0cc4398db96",
    check_note="官方北森职位详情列明毕业范围、英语要求、全国调动、80小时店铺实践和2027年7月预计入职；未在页面摘要中确认截止日。")

# HEYTEA official recruitment list showed student operations internship and student part-time roles.
upsert_snapshot("喜茶", "喜茶营运实习生（浙江省）", job_type="实习", func="门店运营", tags=["门店运营", "实习生"], city="浙江", province="浙江", 
    requirement="官方职位摘要：2026/2027届全日制大专及以上，可全职到岗；适应轮班；有服务行业实习经验或热爱服务行业者优先。职责包括门店服务、完成门店运营工作及轮岗学习管理技能。职位是否仍开放需在官方招聘系统复核。",
    apply_url="https://heytea.zhiye.com/jobs", source_url="https://heytea.zhiye.com/jobs",
    check_note="官方招聘系统搜索摘要列出此岗位及学历、届别、全职到岗要求；抓取摘要未提供具体发布日期和截止日。")
upsert_snapshot("喜茶", "学生兼职（昆山招商花园城购物中心店）", job_type="兼职", func="门店服务", tags=["门店运营", "兼职"], city="昆山", province="江苏",
    published="2026-06-14", requirement="官方职位摘要：面向18岁以上全日制职高/中专/大专及以上在读学生，需学生证或在读证明；适应轮班；需提供食品类健康证。职责包括顾客服务、门店清洁及多岗位轮换。发布日期为2026-06-14；当前是否仍在招需官网复核。",
    apply_url="https://heytea.zhiye.com/jobs", source_url="https://heytea.zhiye.com/jobs",
    check_note="官方招聘系统公开职位摘要。")

# TigerMed official campus posting (2027 recruitment), exact title, Shanghai, published 2026-06-17.
upsert_snapshot("泰格医药", "BD实习生-上海（2027校招）", job_type="实习", func="商务拓展", tags=["商务", "医药", "实习生"], city="上海", province="上海", published="2026-06-17",
    requirement="本科及以上，医学/药学/护理等相关专业；工作包括业务推广、项目洽谈、客户联络、目标客户维护、合同跟进及跨部门协作；要求沟通协调能力、办公软件能力及英语读写口语能力。此岗位页面为历史公开职位，当前是否开放未确认。",
    apply_url="https://tigermed.zhiye.com/campus/detail?jobAdId=2d810829-afff-4df0-9172-cc9429a1583b", source_url="https://tigermed.zhiye.com/campus/detail?jobAdId=2d810829-afff-4df0-9172-cc9429a1583b",
    check_note="官方北森校园招聘职位详情，发布日期2026-06-17。")

# Guoyuan Securities official current listing explicitly labels these 2027 roles as hiring.
for city, prov, degree in [("北京", "北京", "硕士研究生及以上"), ("安庆", "安徽", "本科及以上")]:
    upsert_snapshot("国元证券", f"2027届秋季校招财富管理管培生（买方投顾方向）（{city}）", job_type="校招", func="财富管理", tags=["财富管理", "管培生", "金融"], city=city, province=prov, published="2026-09-29", status="在招",
        requirement=f"官方岗位列表显示在招；{degree}，金融/经济/数学/统计等相关专业优先。职责包括落实买方投顾理念、了解客户资产配置需求、提供资产配置方案并组织投资策略活动。相关证券/基金资格证书优先；具备沟通协作和合规意识。页面未列截止日，投递前复核。",
        apply_url="https://gyzq.zhiye.com/5/jobs", source_url="https://gyzq.zhiye.com/5/jobs",
        note_status="官方列表显示在招（核查日2026-12-15）", check_note="官方北森职位列表明确显示2027届秋招、岗位人数与在招状态；北京列在招3人，安庆列在招2人。")

# Maxscend official 2027 campus role postings. Current status was not exposed by indexed role details.
for title, city, prov, pub, url, requirement in [
    ("〖27届校招〗器件工程师", "无锡", "江苏", "2026-09-18", "https://maxscend.zhiye.com/campus/detail?jobAdId=79e76a3c-5558-43ab-b775-ceddb5adaa79", "硕士及以上，微电子/电子科学与技术/电子信息/物理等专业；参与CMOS、HBT器件TCAD仿真、器件结构开发、测试数据分析及工艺优化；熟悉版图和TCAD仿真工具，掌握JMP或Python等数据工具。"),
    ("〖27届校招〗数字设计工程师", "成都", "四川", "2026-08-08", "https://maxscend.zhiye.com/campus/detail?jobAdId=bb9294bb-9462-4b15-91ec-ceafd27d82b7", "硕士学历，计算机/电子/微电子/通信等专业；工作涉及AIoT芯片架构、RTL设计、低功耗设计、DFT/EDA流程及FPGA原型验证；要求掌握数字电路设计验证、芯片设计流程及C/C++和脚本语言。"),
    ("〖27届校招〗芯片产品工程师", "无锡", "江苏", "2026-08-08", "https://maxscend.zhiye.com/campus/detail?jobAdId=643ac91a-83fe-464f-ba1a-e08d38e82d1b", "硕士及以上，通信/电子/微波等专业，物理或微电子优先；工作涉及RF芯片产品立项、规格定义、器件验证、量产导入、测试规范及客户应用支持；要求射频电路基础及相关测试测量能力。"),
]:
    upsert_snapshot("卓胜微", title, job_type="校招", func="芯片研发", tags=["集成电路", "半导体", "研发"], city=city, province=prov, published=pub,
        requirement=requirement + " 职位发布日期已列明；截至核查日公开搜索摘要未确认当前招聘状态，请以官方职位页为准。",
        apply_url=url, source_url=url, check_note="官方北森27届校园招聘职位详情；搜索索引日期晚于发布日期，但页面摘要未给出当前状态或截止日。")

# Sohu official 2027 campus role detail pages show the application deadline has passed.
sohu = [
    ("〖2027〗运营专员", "https://campus.sohu.com/jobs/2027-campus-operations-specialist-39ee961b/", "产品日常运营、用户反馈、创作者拓展维护及活动运营；本科及以上，内容运营实习经历和数据分析能力优先。"),
    ("〖2027〗用户运营专员", "https://campus.sohu.com/jobs/2027-campus-user-operations-specialist-a1473484/", "负责项目运营执行、用户增长、内容征集与创作者维护、数据复盘；本科及以上，具备内容处理、项目协调和数据意识。"),
    ("〖2027〗新媒体运营专员", "https://campus.sohu.com/jobs/2027-campus-new-media-operations-specialist-9670e269/", "负责泛娱乐账号运营、内容策划制作、短视频出镜和粉丝互动；本科及以上，需具备文案、剪辑及创意能力并提交作品。"),
    ("〖2027〗产品运营", "https://campus.sohu.com/jobs/2027-campus-product-operations-271a0a12/", "参与AIGC内容质量建设、提示词优化、内容场景运营和数据复盘；本科及以上，社科/经管/数据科学优先，需对AI及内容生态有兴趣。"),
    ("〖2027〗产品经理", "https://campus.sohu.com/jobs/2027-campus-product-manager-f9d8ca45/", "负责产品规划、需求分析、PRD、跨团队推动、用户体验和数据指标；本科及以上，有互联网产品实习经验优先。"),
]
for i, (title, url, requirement) in enumerate(sohu):
    upsert_snapshot("搜狐", title, job_type="校招", func="产品/内容运营", tags=["互联网", "运营", "产品"], city="北京", province="北京", published="2026-08-14", deadline="2026-10-31",
        requirement=requirement + " 官方职位详情载明申请截止2026-10-31，已过期，仅作历史岗位样本，不能视为仍在招聘。",
        apply_url=url, source_url=url, status="展示中", note_status="历史岗位，截止日期已过",
        check_note="搜狐官方校园招聘职位详情；所有此批岗位详情标注申请截止2026-10-31。")

# Remove inflated status claim from Unilever's prior company-level record; official current page is only a general careers landing page.
cur.execute("UPDATE jobs SET title=?, requirement=?, last_check=?, check_note=? WHERE job_id=5126",
    ("联合利华中国招聘入口（UFLP状态待核实）", "联合利华中国官方招聘主页可查询职位和加入人才库；本次公开核查未找到能确认仍开放的2027 UFLP中国岗位详情。请以官方职位列表实际结果为准。", TODAY,
     "2026-12-15官方中国招聘页面为综合入口，未列出可核实的2027 UFLP中国具体岗位；原‘网申中’状态已去除。"))

conn.commit()
print("Updated role snapshots; total jobs:", cur.execute("SELECT COUNT(*) FROM jobs").fetchone()[0])
print("Still generic portal entries:", cur.execute("SELECT COUNT(*) FROM jobs WHERE requirement LIKE '%具体岗位、批次与截止时间请点击%' ").fetchone()[0])
print("Role rows added/updated for: 喜茶、优衣库、泰格医药、国元证券、卓胜微、搜狐；联合利华状态说明修正")
conn.close()
