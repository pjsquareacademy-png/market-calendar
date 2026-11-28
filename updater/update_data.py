"""마켓 캘린더 데이터 갱신 스크립트.

GitHub Actions에서 하루 3번 실행되어 data/data.json 을 만든다.
  - 시세: yfinance (최근 약 2년 일봉 종가)
  - 실적 발표일: yfinance Ticker.calendar
  - 뉴스: Google News RSS (한국어/영어)
  - 추가 일정: updater/static_events.json

사용법:  python updater/update_data.py [출력경로]
"""
import datetime as dt
import email.utils
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "updater", "config.json"), encoding="utf-8"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "data.json")
KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------- 시세
def fetch_quotes():
    import yfinance as yf

    start = dt.date(TODAY.year - 1, 1, 1) - dt.timedelta(days=10)
    syms = [q["sym"] for q in CFG["quotes"]]
    df = yf.download(syms, start=start.isoformat(), interval="1d", group_by="ticker",
                     auto_adjust=False, progress=False, threads=True)
    out = []
    for q in CFG["quotes"]:
        try:
            s = df[q["sym"]]["Close"].dropna()
        except Exception:
            s = None
        if s is None or s.empty:
            log("  ! 시세 없음:", q["sym"])
            continue
        mul = q.get("mul", 1)
        dp = q.get("dp", 2)
        h = [[int(i.strftime("%Y%m%d")), round(float(v) * mul, dp + 2)] for i, v in s.items()]
        item = {"id": q["sym"], "sym": q["sym"], "name": q["name"], "group": q["group"], "dp": dp, "h": h}
        if q.get("sub"):
            item["sub"] = q["sub"]
        out.append(item)
    log("시세", len(out), "/", len(syms))
    return out


# ---------------------------------------------------------------- 실적 발표일
def fetch_earnings():
    import yfinance as yf

    res = []
    for q in CFG["quotes"]:
        if not q.get("earn"):
            continue
        try:
            cal = yf.Ticker(q["sym"]).calendar or {}
            dates = cal.get("Earnings Date") or []
            dates = [d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d)[:10]) for d in dates]
            dates = [d for d in dates if d >= TODAY - dt.timedelta(days=1)]
            if not dates:
                continue
            res.append({"date": dates[0].isoformat(), "sym": q["sym"].replace(".KS", ""), "name": q["name"],
                        "time": "", "est": len(dates) > 1})
        except Exception as e:  # 종목 하나 실패해도 계속
            log("  ! 실적일 실패:", q["sym"], e)
        time.sleep(0.4)
    log("실적일", len(res))
    return res


# ---------------------------------------------------------------- 뉴스
def fetch_news():
    seen, out = set(), []
    max_age = time.time() - CFG.get("news_max_age_days", 4) * 86400
    for n in CFG["news"]:
        hl = "hl=ko&gl=KR&ceid=KR:ko" if n["lang"] == "ko" else "hl=en-US&gl=US&ceid=US:en"
        url = "https://news.google.com/rss/search?q=" + urllib.parse.quote(n["q"] + " when:3d") + "&" + hl
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 market-calendar"})
            root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
        except Exception as e:
            log("  ! 뉴스 실패:", n["q"], e)
            continue
        cnt = 0
        for it in root.iter("item"):
            title = (it.findtext("title") or "").strip()
            src = (it.findtext("source") or "").strip()
            if src and title.endswith(" - " + src):
                title = title[: -len(src) - 3]
            key = title[:40]
            if not title or key in seen:
                continue
            try:
                ts = int(email.utils.parsedate_to_datetime(it.findtext("pubDate")).timestamp())
            except Exception:
                ts = 0
            if ts and ts < max_age:
                continue
            seen.add(key)
            out.append({"t": title, "link": it.findtext("link"), "src": src, "ts": ts, "cat": n["cat"]})
            cnt += 1
            if cnt >= CFG.get("news_per_query", 10):
                break
        time.sleep(0.5)
    out.sort(key=lambda x: -x["ts"])
    log("뉴스", len(out))
    return out


def main():
    prev = {}
    if os.path.exists(OUT):
        try:
            prev = json.load(open(OUT, encoding="utf-8"))
        except Exception:
            prev = {}
    extra = json.load(open(os.path.join(ROOT, "updater", "static_events.json"), encoding="utf-8"))

    def safe(fn, key):
        try:
            v = fn()
            return v if v else prev.get(key, [])
        except Exception as e:  # 실패하면 직전 데이터를 유지
            log("  ! 실패:", key, e)
            return prev.get(key, [])

    data = {
        "updated": dt.datetime.now(KST).isoformat(timespec="seconds"),
        "quotes": safe(fetch_quotes, "quotes"),
        "earnings": safe(fetch_earnings, "earnings") + extra.get("earnings", []),
        "events": extra.get("events", []),
        "news": safe(fetch_news, "news"),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    log("저장:", OUT, os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
