# -*- coding: utf-8 -*-
"""把 jobs.db 导出为 JSON，注入 index_template.html 生成单文件交互网页 index.html"""
import json, sqlite3, io
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "jobs.db"
TEMPLATE_PATH = ROOT / "index_template.html"
OUTPUT_PATH = ROOT / "index.html"

def safe_web_url(value):
    """Only expose ordinary web URLs as clickable destinations."""
    if not value:
        return ""
    try:
        parts = urlsplit(value.strip())
        if parts.scheme.lower() in ("http", "https") and parts.hostname:
            return value.strip()
    except ValueError:
        pass
    return ""

def json_for_script(value):
    """Serialize JSON safely inside an inline script element."""
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":"))
            .replace("<", "\\u003c")
            .replace(">", "\\u003e")
            .replace("&", "\\u0026")
            .replace("\u2028", "\\u2028")
            .replace("\u2029", "\\u2029"))

if not DB_PATH.is_file():
    raise FileNotFoundError(f"数据库不存在：{DB_PATH}")
if not TEMPLATE_PATH.is_file():
    raise FileNotFoundError(f"网页模板不存在：{TEMPLATE_PATH}")

con = sqlite3.connect(DB_PATH)
con.row_factory = sqlite3.Row
rows = con.execute("SELECT * FROM jobs ORDER BY deadline IS NULL, deadline, company").fetchall()
data = []
for r in rows:
    data.append({
        "id": r["job_id"], "company": r["company"], "cat": r["company_category"],
        "jtype": r["job_type"],
        "title": r["title"],
        "tags": json.loads(r["func_tags"]),
        "cities": json.loads(r["cities"]),
        "provs": json.loads(r["provinces"]),
        "cityStr": r["city_str"],
        "dl": r["deadline"], "pub": r["published"],
        "req": r["requirement"], "url": safe_web_url(r["apply_url"]), "src": safe_web_url(r["source_url"]),
        "ext": r["extracted_at"],
        "chk": r["last_check"] if "last_check" in r.keys() else "",
        "ok": 1 if r["link_valid"] == 1 else 0,
        "note": r["check_note"] if "check_note" in r.keys() else ""})
LATEST_REVIEW = con.execute("select max(last_check) from jobs where last_check is not null").fetchone()[0] or "2026-12-07"
con.close()

SNAP_CANDIDATE = max((r["ext"] for r in data if r["ext"]), default="2026-12-07")
SNAP = SNAP_CANDIDATE if re.fullmatch(r"\d{4}-\d{2}-\d{2}", SNAP_CANDIDATE or "") else "2026-12-07"
tpl = TEMPLATE_PATH.read_text(encoding="utf-8")
html = tpl.replace("__JOBS_JSON__", json_for_script(data))
html = html.replace("__SNAPSHOT__", SNAP)
html = html.replace("__REVIEW__", LATEST_REVIEW)

# 省份→该省全部地级市（完整行政区划对照，让全国性岗位可按任意城市筛选；
# 城市旁的本地岗位条数由前端从 JOBS 实时统计。直辖市不设城市层）
FULL_CITIES = {
"浙江":["杭州","宁波","温州","嘉兴","湖州","绍兴","金华","衢州","舟山","台州","丽水"],
"江苏":["南京","无锡","徐州","常州","苏州","南通","连云港","淮安","盐城","扬州","镇江","泰州","宿迁"],
"广东":["广州","深圳","珠海","汕头","佛山","韶关","湛江","肇庆","江门","茂名","惠州","梅州","汕尾","河源","阳江","清远","东莞","中山","潮州","揭阳","云浮"],
"山东":["济南","青岛","淄博","枣庄","东营","烟台","潍坊","济宁","泰安","威海","日照","临沂","德州","聊城","滨州","菏泽"],
"四川":["成都","自贡","攀枝花","泸州","德阳","绵阳","广元","遂宁","内江","乐山","南充","眉山","宜宾","广安","达州","雅安","巴中","资阳","阿坝","甘孜","凉山"],
"河南":["郑州","开封","洛阳","平顶山","安阳","鹤壁","新乡","焦作","濮阳","许昌","漯河","三门峡","南阳","商丘","信阳","周口","驻马店"],
"湖北":["武汉","黄石","十堰","宜昌","襄阳","鄂州","荆门","孝感","荆州","黄冈","咸宁","随州","恩施"],
"湖南":["长沙","株洲","湘潭","衡阳","邵阳","岳阳","常德","张家界","益阳","郴州","永州","怀化","娄底","湘西"],
"河北":["石家庄","唐山","秦皇岛","邯郸","邢台","保定","张家口","承德","沧州","廊坊","衡水"],
"福建":["福州","厦门","莆田","三明","泉州","漳州","南平","龙岩","宁德"],
"安徽":["合肥","芜湖","蚌埠","淮南","马鞍山","淮北","铜陵","安庆","黄山","滁州","阜阳","宿州","六安","亳州","池州","宣城"],
"江西":["南昌","景德镇","萍乡","九江","新余","鹰潭","赣州","吉安","宜春","抚州","上饶"],
"辽宁":["沈阳","大连","鞍山","抚顺","本溪","丹东","锦州","营口","阜新","辽阳","盘锦","铁岭","朝阳","葫芦岛"],
"吉林":["长春","吉林","四平","辽源","通化","白山","松原","白城","延边"],
"黑龙江":["哈尔滨","齐齐哈尔","鸡西","鹤岗","双鸭山","大庆","伊春","佳木斯","七台河","牡丹江","黑河","绥化","大兴安岭"],
"山西":["太原","大同","阳泉","长治","晋城","朔州","晋中","运城","忻州","临汾","吕梁"],
"陕西":["西安","铜川","宝鸡","咸阳","渭南","延安","汉中","榆林","安康","商洛"],
"甘肃":["兰州","嘉峪关","金昌","白银","天水","武威","张掖","平凉","酒泉","庆阳","定西","陇南","临夏","甘南"],
"云南":["昆明","曲靖","玉溪","保山","昭通","丽江","普洱","临沧","楚雄","红河","文山","西双版纳","大理","德宏","怒江","迪庆"],
"贵州":["贵阳","六盘水","遵义","安顺","毕节","铜仁","黔西南","黔东南","黔南"],
"广西":["南宁","柳州","桂林","梧州","北海","防城港","钦州","贵港","玉林","百色","贺州","河池","来宾","崇左"],
"海南":["海口","三亚","三沙","儋州"],
"内蒙古":["呼和浩特","包头","乌海","赤峰","通辽","鄂尔多斯","呼伦贝尔","巴彦淖尔","乌兰察布","兴安","锡林郭勒","阿拉善"],
"新疆":["乌鲁木齐","克拉玛依","吐鲁番","哈密","昌吉","博尔塔拉","巴音郭楞","阿克苏","克孜勒苏","喀什","和田","伊犁","塔城","阿勒泰"],
"宁夏":["银川","石嘴山","吴忠","固原","中卫"],
"青海":["西宁","海东","海北","黄南","果洛","玉树","海西"],
"西藏":["拉萨","日喀则","昌都","林芝","山南","那曲","阿里"],
}
html = html.replace("__PROV_CITIES__", json_for_script(FULL_CITIES))
OUTPUT_PATH.write_text(html, encoding="utf-8")
print(f"index.html 生成完成：内嵌 {len(data)} 条岗位，快照日 {SNAP}，文件大小 {len(html)} 字节")
