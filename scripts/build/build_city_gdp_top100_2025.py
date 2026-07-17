#!/usr/bin/env python3
"""Freeze the 2025 GDP TOP100 city set and attach stable city coordinates.

GDP values and published ranks are transcribed from the 2026-06-23 ranking
image linked by Sina Finance. Administrative codes and city-centre coordinates
are resolved from Aliyun DataV's China administrative-boundary mirror, then
frozen in-repository so runtime behavior never depends on that service.
"""

from __future__ import annotations

import json
from pathlib import Path

import requests


REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT = REPO_ROOT / "data/economy/city-gdp-top100-2025.json"
GDP_SOURCE_URL = "https://finance.sina.com.cn/roll/2026-06-23/doc-inieitqz9871771.shtml"
GDP_IMAGE_URL = "https://n.sinaimg.cn/spider20260623/194/w1080h3114/20260623/f978-c473ecc8927715866c8b653eebefb701.png"
BOUNDARY_ROOT = "https://geo.datav.aliyun.com/areas_v3/bound"

# city | province short name | GDP (100m CNY) | rank printed in source
ROWS = """
上海|上海|56708.7|1
北京|北京|52073.4|2
深圳|广东|38731.8|3
重庆|重庆|33757.9|4
广州|广东|32039.5|5
苏州|江苏|27695.1|6
成都|四川|24763.6|7
杭州|浙江|23011.0|8
武汉|湖北|22147.4|9
南京|江苏|19428.8|10
宁波|浙江|18715.7|11
天津|天津|18539.8|12
青岛|山东|17560.7|13
无锡|江苏|16773.9|14
长沙|湖南|15737.8|15
郑州|河南|15244.6|16
福州|福建|15112.3|17
济南|山东|14210.0|18
合肥|安徽|14210.0|18
西安|陕西|13902.7|20
泉州|福建|13778.3|21
佛山|广东|13157.4|22
南通|江苏|12801.5|23
东莞|广东|12760.2|24
烟台|山东|11351.0|25
常州|江苏|11158.7|26
唐山|河北|10450.2|27
温州|浙江|10213.9|28
大连|辽宁|10002.1|29
徐州|江苏|9957.2|30
沈阳|辽宁|9100.3|31
厦门|福建|8980.4|32
绍兴|浙江|8932.1|33
石家庄|河北|8651.7|34
昆明|云南|8637.5|35
潍坊|山东|8587.4|36
南昌|江西|8141.7|37
扬州|江苏|8056.8|38
盐城|江苏|8045.3|39
长春|吉林|8005.6|40
嘉兴|浙江|7851.1|41
榆林|陕西|7501.1|42
金华|浙江|7313.5|43
泰州|江苏|7255.6|44
台州|浙江|7005.9|45
临沂|山东|6862.2|46
宜昌|湖北|6464.4|47
惠州|广东|6363.7|48
南宁|广西|6212.5|49
哈尔滨|黑龙江|6188.5|50
洛阳|河南|6164.5|51
漳州|福建|6154.1|52
济宁|山东|6128.0|53
鄂尔多斯|内蒙古|6122.2|54
襄阳|湖北|6113.9|55
贵阳|贵州|6038.2|56
镇江|江苏|5736.8|57
淮安|江苏|5630.1|58
芜湖|安徽|5402.7|59
岳阳|湖南|5386.9|60
太原|山西|5382.5|61
赣州|江西|5221.3|62
遵义|贵州|5206.1|63
南阳|河南|5167.9|64
淄博|山东|5088.9|65
宿迁|江苏|5026.6|66
保定|河北|5002.5|67
菏泽|山东|4937.4|68
沧州|河北|4930.9|69
邯郸|河北|4920.1|70
连云港|江苏|4830.9|71
常德|湖南|4770.9|72
包头|内蒙古|4711.9|73
衡阳|湖南|4689.6|74
乌鲁木齐|新疆|4658.2|75
绵阳|四川|4600.7|76
珠海|广东|4573.1|77
东营|山东|4502.7|78
湖州|浙江|4452.9|79
江门|广东|4293.9|80
呼和浩特|内蒙古|4278.3|81
中山|广东|4260.6|82
宁德|福建|4251.7|83
九江|江西|4246.5|84
滁州|安徽|4221.1|85
德州|山东|4214.6|86
宜宾|四川|4134.7|87
茂名|广东|4106.4|88
株洲|湖南|4063.5|89
廊坊|河北|4040.5|90
湛江|广东|3952.9|91
上饶|江西|3935.9|92
宜春|江西|3930.2|93
兰州|甘肃|3903.6|94
威海|山东|3896.1|95
周口|河南|3810.8|96
泰安|山东|3803.5|97
曲靖|云南|3777.6|98
阜阳|安徽|3777.6|98
荆州|湖北|3712.3|100
""".strip().splitlines()

PROVINCE_ALIASES = {
    "广西": "广西壮族自治区",
    "内蒙古": "内蒙古自治区",
    "新疆": "新疆维吾尔自治区",
}
MUNICIPALITIES = {"北京", "天津", "上海", "重庆"}


def fetch_json(url: str) -> dict:
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    return response.json()


def normalized_name(name: str) -> str:
    for suffix in ("特别行政区", "自治州", "地区", "盟", "市", "省"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return name


def build_location_index() -> dict[tuple[str, str], dict]:
    root = fetch_json(f"{BOUNDARY_ROOT}/100000_full.json")
    provinces = {feature["properties"]["name"]: feature["properties"] for feature in root["features"]}
    needed = {line.split("|")[1] for line in ROWS}
    locations: dict[tuple[str, str], dict] = {}

    for province_short in sorted(needed):
        official = PROVINCE_ALIASES.get(province_short, f"{province_short}市" if province_short in MUNICIPALITIES else f"{province_short}省")
        province = provinces[official]
        if province_short in MUNICIPALITIES:
            locations[(province_short, province_short)] = province
            continue
        children = fetch_json(f"{BOUNDARY_ROOT}/{province['adcode']}_full.json")
        for feature in children["features"]:
            props = feature["properties"]
            locations[(province_short, normalized_name(props["name"]))] = props
    return locations


def main() -> int:
    locations = build_location_index()
    records = []
    for ordinal, line in enumerate(ROWS, start=1):
        city, province, gdp, published_rank = line.split("|")
        location = locations.get((province, city))
        if not location:
            raise RuntimeError(f"administrative location not found: {province}/{city}")
        longitude, latitude = location["center"]
        records.append({
            "city_id": str(location["adcode"]),
            "city_name_zh": city,
            "province_name_zh": province,
            "gdp_rank_2025": ordinal,
            "published_rank_2025": int(published_rank),
            "gdp_2025_100m_cny": float(gdp),
            "latitude": latitude,
            "longitude": longitude,
        })

    assert len(records) == 100
    assert len({row["city_id"] for row in records}) == 100
    payload = {
        "schema_version": "1.0.0",
        "freeze_date": "2026-07-17",
        "status": "retained_history_not_used_by_weather_build",
        "ranking_rule": "2025 nominal GDP descending; stable ordinal 1-100; source display ranks retained for ties",
        "scope": "中国大陆地级及以上城市，含直辖市，不含港澳台",
        "gdp_source": {
            "publisher": "新浪财经转载城市进化论整理表",
            "article_url": GDP_SOURCE_URL,
            "table_image_url": GDP_IMAGE_URL,
            "underlying_authorities": "各地统计部门公开数据",
            "limitation": "该表是公开汇总清单，不是国家统计局发布的统一TOP100表；GDP只用于冻结城市集合。",
        },
        "coordinate_source": {
            "publisher": "Aliyun DataV administrative boundary mirror",
            "url": f"{BOUNDARY_ROOT}/100000_full.json",
            "usage": "administrative code and frozen city-centre coordinate only",
        },
        "records": records,
    }
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(REPO_ROOT)} with {len(records)} cities")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
