# -*- coding: utf-8 -*-
"""
38 家企业清单（V1.1 定稿，见 PRD 3.1.5）
企业清单是人工维护资产：careers_url 需经联网核验后录入（首批 3 家已核验，见 careers_urls_verification.md）
"""

COMPANIES = [
    # 头部券商 9
    {"name": "中金公司", "category": "券商", "careers_url": "https://cicc.zhiye.com", "verified": True},
    {"name": "中信证券", "category": "券商", "careers_url": "https://job.citics.com", "verified": False},
    {"name": "华泰证券", "category": "券商", "careers_url": "https://job.htsc.com.cn", "verified": True},
    {"name": "国泰海通", "category": "券商", "careers_url": "https://hr.gtht.com", "verified": True},
    {"name": "中信建投", "category": "券商", "careers_url": "https://job.csc108.com", "verified": False},
    {"name": "招商证券", "category": "券商", "careers_url": "https://career.cmschina.com", "verified": False},
    {"name": "广发证券", "category": "券商", "careers_url": "https://job.gf.com.cn", "verified": False},
    {"name": "东方证券", "category": "券商", "careers_url": "https://join.dfzq.com.cn", "verified": False},
    # 四大 4
    {"name": "普华永道", "category": "事务所", "careers_url": "https://www.pwccn.com/careers", "verified": False},
    {"name": "德勤", "category": "事务所", "careers_url": "https://www2.deloitte.com/cn/zh/careers.html", "verified": True},
    {"name": "安永", "category": "事务所", "careers_url": "https://www.ey.com/zh_cn/careers", "verified": False},
    {"name": "毕马威", "category": "事务所", "careers_url": "https://kpmg.com/cn/zh/careers.html", "verified": False},
    # 八大 8
    {"name": "立信", "category": "事务所", "careers_url": "https://www.bdo.com.cn", "verified": False},
    {"name": "天健", "category": "事务所", "careers_url": "https://www.pccpa.cn", "verified": False},
    {"name": "信永中和", "category": "事务所", "careers_url": "https://www.shinewing.com.cn", "verified": False},
    {"name": "大华", "category": "事务所", "careers_url": "https://www.dahua.com.cn", "verified": False},
    {"name": "大信", "category": "事务所", "careers_url": "https://www.daxin.com.cn", "verified": False},
    {"name": "致同", "category": "事务所", "careers_url": "https://www.grantthornton.cn", "verified": False},
    {"name": "天职国际", "category": "事务所", "careers_url": "https://www.tzcpa.com", "verified": False},
    {"name": "容诚", "category": "事务所", "careers_url": "https://www.rongcheng.com.cn", "verified": False},
    # 咨询 3
    {"name": "麦肯锡", "category": "咨询", "careers_url": "https://www.mckinsey.com/careers", "verified": False},
    {"name": "波士顿咨询", "category": "咨询", "careers_url": "https://www.bcg.com/careers", "verified": False},
    {"name": "贝恩", "category": "咨询", "careers_url": "https://www.bain.com/careers", "verified": False},
    # 快消 5（暑期实习项目为主，见 PRD 3.1.5b 白名单）
    {"name": "宝洁", "category": "快消", "careers_url": "https://www.pg.com.cn/careers", "verified": False},
    {"name": "联合利华", "category": "快消", "careers_url": "https://careers.unilever.com", "verified": False},
    {"name": "玛氏", "category": "快消", "careers_url": "https://jobs.mars.com", "verified": False},
    {"name": "欧莱雅", "category": "快消", "careers_url": "https://www.loreal.com/careers", "verified": False},
    {"name": "雀巢", "category": "快消", "careers_url": "https://www.nestle.com.cn/jobs", "verified": False},
    # 银行 6
    {"name": "工商银行", "category": "银行", "careers_url": "https://job.icbc.com.cn", "verified": False},
    {"name": "建设银行", "category": "银行", "careers_url": "https://job.ccb.com", "verified": False},
    {"name": "中国银行", "category": "银行", "careers_url": "https://job.boc.cn", "verified": False},
    {"name": "招商银行", "category": "银行", "careers_url": "https://career.cmbchina.com", "verified": False},
    {"name": "浦发银行", "category": "银行", "careers_url": "https://career.spdb.com.cn", "verified": False},
    {"name": "兴业银行", "category": "银行", "careers_url": "https://job.cib.com.cn", "verified": False},
    # 公募/保险资管 3
    {"name": "易方达基金", "category": "资管", "careers_url": "https://join.efunds.com.cn", "verified": False},
    {"name": "华夏基金", "category": "资管", "careers_url": "https://chinaamc.com/join-us", "verified": False},
    {"name": "泰康资产", "category": "资管", "careers_url": "https://job.taikangamc.com.cn", "verified": False},
    # ============ V2 扩展赛道（2026-12-07 官网探测可达核验） ============
    # 互联网科技 13（门户快照可达；腾讯经 careers API 直查验证）
    {"name": "腾讯", "category": "互联网", "careers_url": "https://careers.tencent.com", "verified": True},
    {"name": "字节跳动", "category": "互联网", "careers_url": "https://jobs.bytedance.com", "verified": True},
    {"name": "阿里巴巴", "category": "互联网", "careers_url": "https://talent-holding.alibaba.com", "verified": True},
    {"name": "美团", "category": "互联网", "careers_url": "https://zhaopin.meituan.com", "verified": True},
    {"name": "京东", "category": "互联网", "careers_url": "https://campus.jd.com", "verified": True},
    {"name": "网易", "category": "互联网", "careers_url": "https://campus.163.com", "verified": True},
    {"name": "华为", "category": "互联网", "careers_url": "https://career.huawei.com", "verified": True},
    {"name": "快手", "category": "互联网", "careers_url": "https://zhaopin.kuaishou.com", "verified": True},
    {"name": "小红书", "category": "互联网", "careers_url": "https://job.xiaohongshu.com", "verified": True},
    {"name": "哔哩哔哩", "category": "互联网", "careers_url": "https://campus.bilibili.com", "verified": True},
    {"name": "滴滴", "category": "互联网", "careers_url": "https://talent.didiglobal.com", "verified": True},
    {"name": "携程", "category": "互联网", "careers_url": "https://job.ctrip.com", "verified": True},
    {"name": "贝壳找房", "category": "互联网", "careers_url": "https://campus.ke.com", "verified": True},
    # 国企央企 1
    {"name": "中国移动", "category": "国企", "careers_url": "https://job.10086.cn", "verified": True},
    # 地方银行城商行 3
    {"name": "北京银行", "category": "银行", "careers_url": "https://www.bankofbeijing.com.cn", "verified": True},
    {"name": "宁波银行", "category": "银行", "careers_url": "https://zhaopin.nbcb.com.cn", "verified": True},
    {"name": "南京银行", "category": "银行", "careers_url": "https://job.njcb.com.cn", "verified": True},
    # ============ V2 第二轮扩展（2026-12-07 二次探测） ============
    # 国企央企 5
    {"name": "招商局集团", "category": "国企", "careers_url": "https://cmhk.zhiye.com", "verified": True},
    {"name": "国家能源集团", "category": "国企", "careers_url": "https://zhaopin.chnenergy.com.cn", "verified": True},
    {"name": "中国铁塔", "category": "国企", "careers_url": "https://zhaopin.chinatowercom.cn", "verified": True},
    {"name": "南方电网", "category": "国企", "careers_url": "https://zhaopin.csg.cn", "verified": True},
    {"name": "中国石化", "category": "国企", "careers_url": "https://job.sinopec.com", "verified": True},
    # 银行 2
    {"name": "交通银行", "category": "银行", "careers_url": "https://job.bankcomm.com", "verified": True},
    {"name": "中国民生银行", "category": "银行", "careers_url": "https://career.cmbc.com.cn", "verified": True},
    # 互联网/新经济 2
    {"name": "米哈游", "category": "互联网", "careers_url": "https://jobs.mihoyo.com", "verified": True},
    {"name": "顺丰", "category": "物流", "careers_url": "https://campus.sf-express.com", "verified": True},
    # ============ V2 第三轮扩展（2026-12-07 三次探测，+10 家） ============
    {"name": "平安集团", "category": "保险", "careers_url": "https://campus.pingan.com", "verified": True},
    {"name": "比亚迪", "category": "制造业", "careers_url": "https://job.byd.com", "verified": True},
    {"name": "蔚来", "category": "制造业", "careers_url": "https://campus.nio.com", "verified": True},
    {"name": "小米", "category": "互联网", "careers_url": "https://hr.xiaomi.com", "verified": True},
    {"name": "OPPO", "category": "互联网", "careers_url": "https://careers.oppo.com", "verified": True},
    {"name": "海康威视", "category": "互联网", "careers_url": "https://campushr.hikvision.com", "verified": True},
    {"name": "蒙牛", "category": "快消", "careers_url": "https://mengniu.zhiye.com", "verified": True},
    {"name": "青岛啤酒", "category": "快消", "careers_url": "https://tsingtao.zhiye.com", "verified": True},
    {"name": "苏州银行", "category": "银行", "careers_url": "https://suzhoubank.zhiye.com", "verified": True},
    {"name": "国家管网", "category": "国企", "careers_url": "https://zhaopin.pipechina.com.cn", "verified": True},
    # ============ V2 第四轮扩展（2026-12-07 四次探测，+8 家） ============
    {"name": "大疆", "category": "互联网", "careers_url": "https://we.dji.com", "verified": True},
    {"name": "爱奇艺", "category": "互联网", "careers_url": "https://campus.iqiyi.com", "verified": True},
    {"name": "得物", "category": "互联网", "careers_url": "https://careers.dewu.com", "verified": True},
    {"name": "科大讯飞", "category": "互联网", "careers_url": "https://iflytek.zhiye.com", "verified": True},
    {"name": "名创优品", "category": "快消", "careers_url": "https://miniso.zhiye.com", "verified": True},
    {"name": "迈瑞医疗", "category": "制造业", "careers_url": "https://mindray.zhiye.com", "verified": True},
    {"name": "中海地产", "category": "地产", "careers_url": "https://cohl.zhiye.com", "verified": True},
    {"name": "中交集团", "category": "国企", "careers_url": "https://zhaopin.ccccltd.cn", "verified": True},
    # ============ V2 第五轮扩展（2026-12-07 五次探测，+6 家；顺丰划入新设物流类） ============
    {"name": "中通快递", "category": "物流", "careers_url": "https://zhaopin.zto.com", "verified": True},
    {"name": "德邦快递", "category": "物流", "careers_url": "https://deppon.zhiye.com", "verified": True},
    {"name": "良品铺子", "category": "快消", "careers_url": "https://lppz.zhiye.com", "verified": True},
    {"name": "国信证券", "category": "券商", "careers_url": "https://zhaopin.guosen.com.cn", "verified": True},
    {"name": "奇瑞汽车", "category": "制造业", "careers_url": "https://chery.zhiye.com", "verified": True},
    {"name": "长安汽车", "category": "制造业", "careers_url": "https://changan.zhiye.com", "verified": True},
    # ============ V2 六轮深挖：主官网链接提取路径（2026-12-07，+17 家，新设地产类） ============
    {"name": "洋河股份", "category": "快消", "careers_url": "https://chinayanghe.zhiye.com", "verified": True},
    {"name": "云南白药", "category": "制造业", "careers_url": "https://wecruit.hotjob.cn/SU6136b970bef57c3b638162c4/pb/social.html", "verified": True},
    {"name": "永辉超市", "category": "快消", "careers_url": "https://www.yonghui.cn/html/web/rencaizhongxin/zhiyefazhan/index.html", "verified": True},
    {"name": "长城汽车", "category": "制造业", "careers_url": "https://zhaopin.gwm.cn", "verified": True},
    {"name": "理想汽车", "category": "制造业", "careers_url": "https://www.lixiang.com/employ.html", "verified": True},
    {"name": "小鹏汽车", "category": "制造业", "careers_url": "https://xiaopeng.jobs.feishu.cn/index", "verified": True},
    {"name": "荣耀", "category": "互联网", "careers_url": "https://www.honor.com/cn/career/", "verified": True},
    {"name": "美的集团", "category": "制造业", "careers_url": "https://www.midea.com/en/careers", "verified": True},
    {"name": "龙湖集团", "category": "地产", "careers_url": "https://www.longfor.com/join/job.html", "verified": True},
    {"name": "保利发展", "category": "地产", "careers_url": "https://www.poly.com.cn/poly/rlzy/rczp/A044008002Gone1.html", "verified": True},
    {"name": "中国人寿", "category": "保险", "careers_url": "https://chinalife.zhiye.com", "verified": True},
    {"name": "人保集团", "category": "保险", "careers_url": "https://picc.zhiye.com", "verified": True},
    {"name": "太平洋保险", "category": "保险", "careers_url": "https://www.cpic.com.cn/aboutUs/rlzy/ygzp/", "verified": True},
    {"name": "杭州银行", "category": "银行", "careers_url": "https://myjob.hzbank.com.cn/hzzp-apply/", "verified": True},
    {"name": "同花顺", "category": "互联网", "careers_url": "https://job.10jqka.com.cn", "verified": True},
    {"name": "药明康德", "category": "制造业", "careers_url": "https://www.wuxiappteccareers.com", "verified": True},
    {"name": "李宁", "category": "快消", "careers_url": "https://lining.hotjob.cn", "verified": True},
    # ============ V2 七轮：搜索引擎交叉验证路径（2026-12-07，+7 家） ============
    {"name": "五粮液", "category": "快消", "careers_url": "https://www.wuliangye.com.cn/zhaopin/", "verified": True},
    {"name": "蚂蚁集团", "category": "互联网", "careers_url": "https://talent.antgroup.com", "verified": True},
    {"name": "邮储银行", "category": "银行", "careers_url": "https://www.psbc.com/cn/", "verified": True},
    {"name": "华润置地", "category": "地产", "careers_url": "https://runjob.crc.com.cn", "verified": True},
    {"name": "招商蛇口", "category": "地产", "careers_url": "https://cmsk1979.zhiye.com", "verified": True},
    {"name": "泰康人寿", "category": "保险", "careers_url": "https://www.taikanglife.com", "verified": True},
    {"name": "申万宏源", "category": "券商", "careers_url": "https://www.swhysc.com", "verified": True},
]


CATEGORIES = ["券商", "事务所", "咨询", "快消", "银行", "资管", "互联网", "国企", "保险", "制造业", "物流", "地产"]

if __name__ == "__main__":
    assert len(COMPANIES) == 111, f"企业数应为 64，当前 {len(COMPANIES)}"
    from collections import Counter
    print("分类分布:", dict(Counter(c["category"] for c in COMPANIES)))
    print("已核验 careers_url:", sum(1 for c in COMPANIES if c["verified"]))
