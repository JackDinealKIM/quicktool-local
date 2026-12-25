#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""퀵툴즈 로컬(quicktool.kr/local) IndexNow 핑 스크립트.

사이트를 배포한 뒤(또는 전체 재제출이 필요할 때) 사이트맵의 URL을
IndexNow(https://api.indexnow.org/IndexNow)와 네이버 IndexNow 엔드포인트
(https://searchadvisor.naver.com/indexnow)에 제출한다.

키 파일
  - quicktool.kr(루트 저장소 daily-tools)의 키 파일을 쓴다.
  - 현재 키: 212581e5f248ce05fee1743f68af8782
    → https://quicktool.kr/212581e5f248ce05fee1743f68af8782.txt (HTTP 200)
  - /local/ 은 quicktool.kr 같은 호스트의 하위 경로라서 루트 키 파일 하나로 검증된다.

사용 예 (저장소 루트 또는 어디서나)
  python3 scripts/ping_indexnow.py
      → 라이브 sitemap.xml의 모든 URL을 제출
  python3 scripts/ping_indexnow.py --url https://quicktool.kr/local/guri/
      → 특정 URL만 제출 (여러 번 --url 가능)
  python3 scripts/ping_indexnow.py --local
      → 라이브 sitemap 대신 저장소의 sitemap.xml 사용
  python3 scripts/ping_indexnow.py --dry-run
      → 제출하지 않고 키·키파일·URL 목록만 확인

주의
  - DNS(local → jackdinealkim.github.io)와 HTTPS 인증서가 붙기 전에는
    키 파일 URL 확인 단계에서 멈춘다. DNS 연결 뒤에 실행할 것.
  - 응답 코드: 200(제출 완료) · 202(키 검증 대기, 접수됨) = 성공
    400/403(키·형식 오류) · 422(호스트 불일치) · 429(요청 과다) = 실패
"""
import argparse
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

SITE = "https://quicktool.kr/local"
HOST = "https://quicktool.kr"
KEY = "212581e5f248ce05fee1743f68af8782"
ENDPOINTS = [
    ("indexnow", "https://api.indexnow.org/IndexNow"),
    ("naver", "https://searchadvisor.naver.com/indexnow"),
]
REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
KEY_RE = re.compile(r"^[0-9a-f]{32}$")


def find_key():
    """저장소 루트에서 {32자리 hex}.txt 키 파일을 찾는다."""
    return KEY, "/workspace/deploy/daily-tools/" + KEY + ".txt"


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "local-indexnow/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def sitemap_urls(local=False, path=""):
    if path:
        xml = pathlib.Path(path).read_text(encoding="utf-8")
    elif local:
        xml = pathlib.Path("/workspace/deploy/daily-tools/local/sitemap.xml").read_text(encoding="utf-8")
    else:
        _, xml = fetch(SITE + "/sitemap.xml")
        xml = xml.decode("utf-8")
    urls = re.findall(r"<loc>\s*([^<]+?)\s*</loc>", xml)
    return [u.strip() for u in urls if u.strip()]


def post(endpoint, payload):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json; charset=utf-8",
                 "User-Agent": "local-indexnow/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read().decode("utf-8", "replace").strip()
            return r.status, body
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace").strip()
        return e.code, body


def main():
    ap = argparse.ArgumentParser(description="quicktool.kr/local IndexNow 핑")
    ap.add_argument("--url", action="append", default=[], help="제출할 URL (반복 가능)")
    ap.add_argument("--local", action="store_true", help="라이브 대신 로컬 sitemap.xml 사용")
    ap.add_argument("--sitemap", default="", help="sitemap.xml 경로 직접 지정")
    ap.add_argument("--dry-run", action="store_true", help="제출하지 않고 확인만")
    ap.add_argument("--endpoint", choices=["all", "indexnow", "naver"], default="all")
    args = ap.parse_args()

    key, key_path = find_key()
    key_location = f"{HOST}/{key}.txt"
    print(f"key          : {key}")
    print(f"key file     : {KEY} (quicktool.kr 루트)")
    print(f"keyLocation  : {key_location}")

    # 라이브 키 파일 확인
    try:
        st, body = fetch(key_location)
        ok = st == 200 and body.decode("utf-8").strip() == key
        print(f"key live     : HTTP {st} / content {'OK' if ok else 'MISMATCH'}")
        if not ok:
            print("키 파일이 라이브에 아직 반영되지 않았습니다. 배포 반영을 먼저 확인하세요.")
            if not args.dry_run:
                return 2
    except Exception as e:  # noqa: BLE001
        print(f"key live     : 조회 실패 — {e}")
        if not args.dry_run:
            return 2

    urls = args.url if args.url else sitemap_urls(args.local, args.sitemap)
    # 호스트가 quicktool.kr/local이 아닌 URL은 제출하지 않는다
    bad = [u for u in urls if not u.startswith(SITE + "/")]
    if bad:
        raise SystemExit(f"quicktool.kr/local 밖의 URL이 있습니다: {bad}")
    urls = list(dict.fromkeys(urls))
    print(f"urls         : {len(urls)}개")
    for u in urls:
        print("  -", u)

    payload = {"host": "quicktool.kr", "key": key, "keyLocation": key_location, "urlList": urls}
    if args.dry_run:
        print("dry-run — 제출하지 않음")
        return 0

    targets = ENDPOINTS if args.endpoint == "all" else [e for e in ENDPOINTS if e[0] == args.endpoint]
    failed = False
    for name, ep in targets:
        code, body = post(ep, payload)
        ok = code in (200, 202)
        print(f"[{name}] POST {ep} → HTTP {code} {'OK' if ok else 'FAIL'}"
              + (f" ({body[:200]})" if body else ""))
        if not ok:
            failed = True
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
