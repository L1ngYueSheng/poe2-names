#!/usr/bin/env python3
"""抓 poe2db.tw 简/繁/英 autocomplete JSON，按英文 slug 对齐生成 data.json。"""
import json, re, time, urllib.request, urllib.error
from datetime import datetime, timezone
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (poe2-names-site; personal tool)"}
ROOT = Path(__file__).resolve().parent.parent

# desc -> 大分类；不在表里的 desc 归入「其他」，明显无关的排除
BUCKETS = {
    "技能宝石": "技能", "辅助宝石": "辅助", "传奇": "传奇",
    "可堆叠通货": "通货", "命运卡": "命运卡", "天赋": "天赋",
    "星团珠宝": "珠宝", "永恒珠宝": "珠宝", "Keywords": "关键词",
    "地图碎片": "碎片", "孕育石": "通货", "裂隙石": "通货",
}
EXCLUDE = {"怪物", "使命", "佣兵", "赏金目标", "成就", "Incursion Room",
           "Item Classes", "宝石标签", "内脏", "灵柩", "罪恶枷锁", "契约",
           "赏金猎人工具", "赏金猎人装备", "升华试炼", "Bloodline",
           "Pantheon", "宝库钥匙", "Wiki", ""}
BASE_HINTS = ("甲", "盔", "盾", "链", "靴", "套", "戒", "剑", "斧", "杖",
              "弓", "锤", "爪", "细剑", "匕首", "箭袋", "腰带", "药剂",
              "酊剂", "地图", "Chest")

def get(url):
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            if attempt == 1:
                raise
            time.sleep(2)

def main():
    # 1. 从简中首页找 header js，再从中解析三份 autocomplete 文件名（带 hash，会变）
    home = get("https://poe2db.tw/cn/")
    m = re.search(r'https://cdn\.poe2db\.tw/js/poedb_header\.[^"]+\.js', home)
    if not m:
        raise SystemExit("找不到 poedb_header.js，站点结构可能变了")
    time.sleep(0.6)
    header = get(m.group(0))
    files = {}
    for lang in ("cn", "tw", "us"):
        mm = re.search(rf"'autocomplete_{lang}\.json':\s*'(autocomplete_{lang}\.[^']+\.json)'", header)
        if not mm:
            raise SystemExit(f"header js 里找不到 autocomplete_{lang} 文件名")
        files[lang] = mm.group(1)

    data = {}
    for lang, fn in files.items():
        time.sleep(0.6)
        data[lang] = json.loads(get(f"https://cdn.poe2db.tw/json/{fn}"))
        print(lang, len(data[lang]))

    tw = {x["value"]: x for x in data["tw"]}
    us = {x["value"]: x for x in data["us"]}
    rows, seen = [], set()
    for x in data["cn"]:
        slug, desc = x["value"], x.get("desc", "")
        if slug in seen or desc in EXCLUDE or slug not in tw:
            continue
        cn_name, tw_name = x["label"].strip(), tw[slug]["label"].strip()
        if not cn_name or not tw_name:
            continue
        seen.add(slug)
        cat = BUCKETS.get(desc)
        if cat is None:
            cat = "装备底子" if any(h in desc for h in BASE_HINTS) else "其他"
        en = us.get(slug, {}).get("label", "").strip() or slug.replace("_", " ")
        rows.append({"cn": cn_name, "tw": tw_name, "en": en, "cat": cat, "slug": slug})
    rows.sort(key=lambda r: (r["cat"], r["cn"]))
    out = {"updated": datetime.now(timezone.utc).isoformat(),
           "source": "poe2db.tw", "count": len(rows), "items": rows}
    (ROOT / "data.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    from collections import Counter
    print("total", len(rows), Counter(r["cat"] for r in rows))

if __name__ == "__main__":
    main()
