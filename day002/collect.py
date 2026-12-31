"""JVN iPedia から直近7日間の脆弱性情報を集めて、data.json に保存する。

使い方: python3 day002/collect.py
"""

import json
import os
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

API_URL = "https://jvndb.jvn.jp/myjvn"
OUTPUT = Path(__file__).with_name("data.json")
PAGE_SIZE = 50  # 1回に受け取れる件数の上限（APIの決まり）
WAIT_SECONDS = 2  # 相手のサーバーに負担をかけないための待ち時間
JAPAN = timezone(timedelta(hours=9))

# XMLのタグに付いている長い名前（名前空間）の短い呼び名
NS = {
    "rss": "http://purl.org/rss/1.0/",
    "dcterms": "http://purl.org/dc/terms/",
    "sec": "http://jvn.jp/rss/mod_sec/3.0/",
    "status": "http://jvndb.jvn.jp/myjvn/Status",
}


def fetch_page(start):
    """start件目から最大50件を受け取る。"""
    params = {
        "method": "getVulnOverviewList",
        "feed": "hnd",
        "lang": "ja",
        "startItem": start,
        "maxCountItem": PAGE_SIZE,
        "rangeDatePublished": "w",  # 直近7日間に更新されたもの
        "rangeDatePublic": "n",
        "rangeDateFirstPublished": "n",
    }
    url = API_URL + "?" + urllib.parse.urlencode(params)

    # 一時的な失敗にそなえて、3回まで試す
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                root = ET.fromstring(response.read())
            break
        except (OSError, ET.ParseError) as error:
            print(f"{start}件目からの取得に失敗（{attempt}回目）: {error}")
            if attempt == 3:
                raise
            time.sleep(5 * attempt)

    status = root.find("status:Status", NS)
    if status is None or status.get("retCd") != "0":
        message = "返事の形が違います" if status is None else status.get("errMsg")
        raise RuntimeError(f"JVN iPedia がエラーを返しました: {message}")
    return root, int(status.get("totalRes"))


def pick_cvss(item):
    """点数（CVSS）と危険度を取り出す。複数あるときは、新しい基準のものを使う。"""
    ratings = [c for c in item.findall("sec:cvss", NS) if c.get("score")]
    if not ratings:
        return None, "unknown"
    newest = max(ratings, key=lambda c: float(c.get("version") or 0))
    severity = (newest.get("severity") or "").lower()
    if severity not in ("critical", "high", "medium", "low"):
        severity = "unknown"
    return float(newest.get("score")), severity


def read_item(item):
    """XMLの1件分から、画面で使う項目だけを取り出す。"""

    def text(tag):
        return (item.findtext(tag, default="", namespaces=NS) or "").strip()

    score, severity = pick_cvss(item)

    products = []
    for cpe in item.findall("sec:cpe", NS):
        name = f"{cpe.get('vendor', '')} {cpe.get('product', '')}".strip()
        if name and name not in products:
            products.append(name)

    return {
        "id": text("sec:identifier"),
        "title": text("rss:title"),
        "link": text("rss:link"),
        "summary": text("rss:description"),
        "products": products,
        "score": score,
        "severity": severity,
        "updated": text("dcterms:modified"),
    }


def collect():
    """全ページを順番に受け取り、1つのリストにまとめる。"""
    found = {}  # 番号をキーにして、同じ情報の重なりを防ぐ
    start = 1
    while True:
        root, total = fetch_page(start)
        for element in root.findall("rss:item", NS):
            item = read_item(element)
            if item["id"]:
                found[item["id"]] = item
        start += PAGE_SIZE
        if start > total:
            break
        time.sleep(WAIT_SECONDS)
    return sorted(found.values(), key=lambda item: item["updated"], reverse=True)


def main():
    items = collect()  # ここで失敗したら下へ進まないので、前回の data.json が残る
    data = {
        "collectedAt": datetime.now(JAPAN).isoformat(timespec="seconds"),
        "items": items,
    }
    # 別のファイルに書き終えてから入れかえる（書きかけのファイルを残さないため）
    temporary = OUTPUT.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(temporary, OUTPUT)
    print(f"{len(items)}件を保存しました")


if __name__ == "__main__":
    main()
