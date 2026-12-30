#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Get UID _ TREND 1.0
Lay UID bai dang Facebook (reel / video / post / photo) -> post UID, page UID,
video id, ad library link.

Chay GUI:   python hguid.py
Chay CLI:   python hguid.py --cli "https://www.facebook.com/reel/123" --cookie "c_user=..; xs=.."
"""
import os
import re
import sys
import csv
import json
import time
import base64
import random
import argparse
import threading
import queue as _queue
import webbrowser
from urllib.parse import urlparse, quote

APP_NAME = "Get UID _ TREND"
APP_VER = "1.7"

# Nen tang dang chay. Phan GUI (Tkinter), boc ID va cookie chay nhu nhau ca hai noi;
# chi phan TU CAP NHAT la khac han, vi macOS dong goi thanh .app bundle chu khong
# phai mot file .exe doi cho duoc.
LA_MAC = sys.platform == "darwin"
LA_WIN = os.name == "nt"

# Ky hieu "chep" hien trong o Post ID. Da do tren Treeview Windows 21/12/2025:
# U+29C9 hien ro va dung nghia (hai hinh vuong chong nhau).
# ⛔ Dung U+2750 — no ve ra dung mot o vuong, nguoi dung tuong loi font.
ICON_COPY = "\u29c9"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
UA_MOBILE = ("Mozilla/5.0 (Linux; Android 13; SM-G991B) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")


# --------------------------------------------------------------------------
# config
# --------------------------------------------------------------------------
def config_dir():
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        p = os.path.join(base, "HGUidTool")
    else:
        p = os.path.join(os.path.expanduser("~"), ".hguid")
    try:
        os.makedirs(p, exist_ok=True)
    except Exception:
        p = os.path.expanduser("~")
    return p


CFG_PATH = os.path.join(config_dir(), "config.json")


def cfg_load():
    try:
        with open(CFG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def cfg_save(d):
    try:
        with open(CFG_PATH, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# --------------------------------------------------------------------------
# 1. parse link
# --------------------------------------------------------------------------
URL_PATTERNS = [
    (r"/reels?/(\d{6,25})",                      "reel"),
    (r"/videos?/(?:[^/?#]+/)?(\d{6,25})",        "video"),
    (r"[?&]v=(\d{6,25})",                        "video"),
    (r"/watch/?\?v=(\d{6,25})",                  "video"),
    (r"/posts/(?:pfbid)?([0-9A-Za-z]{6,40})",    "post"),
    (r"/permalink/(\d{6,25})",                   "post"),
    (r"[?&]story_fbid=(\d{6,25})",               "post"),
    (r"fb\.watch/([0-9A-Za-z]{4,30})",              "share"),
    (r"/share/p/([0-9A-Za-z]{6,40})",            "share"),
    (r"/share/(?:r|v)/([0-9A-Za-z]{6,40})",      "share"),
    (r"/photo(?:\.php)?/?\?fbid=(\d{6,25})",     "photo"),
    (r"/photos?/(?:[^/?#]+/)?(\d{6,25})",        "photo"),
]


def clean_url(u):
    u = (u or "").strip().strip('"').strip("'")
    if not u:
        return ""
    if u.startswith("//"):
        u = "https:" + u
    elif not u.startswith(("http://", "https://")):
        u = "https://" + u
    return u


def parse_link(url):
    """-> (kind, object_id)"""
    for pat, kind in URL_PATTERNS:
        m = re.search(pat, url)
        if m:
            return kind, m.group(1)
    return None, None


# --------------------------------------------------------------------------
# 2. extract ids from html
# --------------------------------------------------------------------------
ID_KEYS = [
    "video_id", "videoId", "videoID",
    "post_id", "postId", "postID",
    "story_fbid", "top_level_post_id",
    "owning_profile_id", "content_owner_id",
    "page_id", "pageID",
    "actor_id", "user_id", "profile_id", "profileId",
    # `userID` (chu D hoa) = ID THAT cua trang khi link la ten tuy chinh.
    "userID",
    # Nhom duoi day deu la ID cua NGUOI DANG DANG NHAP — do that 21/12/2025 tren
    # nhieu trang khac nhau, tat ca cung tra ve mot so. Boc ra KHONG phai de dung,
    # ma de LOAI TRU trong `build()`.
    "viewerID", "qeid", "accountId", "ACCOUNT_ID", "USER_ID", "actorID", "actorId",
    "delegate_page_id", "source_id",
    "media_id", "fbid",
    "ad_archive_id", "adArchiveID", "adArchiveId",
    "feedback_id", "share_fbid", "reel_id",
    "shortcode",
]
_ID_SET = set(ID_KEYS)
_KEY_ALT = "|".join(re.escape(k) for k in sorted(ID_KEYS, key=len, reverse=True))

# "key":"123"  |  "key":123  |  \"key\":\"123\"  (escaped inside JS string)
RE_ID = re.compile(r'\\?"(?:' + _KEY_ALT + r')\\?"\s*:\s*\\?"?(\d{5,30})')
# "key":{"id":"123"}  /  "key":{"value":"123"}
RE_ID_OBJ = re.compile(r'\\?"(?:' + _KEY_ALT + r')\\?"\s*:\s*\{\s*\\?"(?:id|value|video_id|post_id)\\?"\s*:\s*\\?"?(\d{5,30})')

RE_CANONICAL = re.compile(r'<link[^>]+rel="canonical"[^>]+href="([^"]+)"', re.I)
RE_OGURL = re.compile(r'<meta[^>]+property="og:url"[^>]+content="([^"]+)"', re.I)
RE_OGTITLE = re.compile(r'<meta[^>]+property="og:title"[^>]+content="([^"]*)"', re.I)
RE_FBCONTENT = re.compile(r'<meta[^>]+property="al:android:url"[^>]+content="([^"]+)"', re.I)

LOGIN_MARKS = (
    "log in to facebook",
    "đăng nhập facebook",
    "dang nhap facebook",
    "login_form",
    "login_form_popup",
    "<title>log in",
    "you must log in to continue",
    "bạn phải đăng nhập",
)


def add_id(out, key, val):
    if not val:
        return
    val = str(val).strip()
    if not re.fullmatch(r"[0-9A-Za-z_\-]{3,60}", val):
        return
    lst = out.setdefault(key, [])
    if val not in lst and len(lst) < 12:
        lst.append(val)


def walk_json(obj, out, depth=0):
    if depth > 60:
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in _ID_SET:
                if isinstance(v, int):
                    add_id(out, k, str(v))
                elif isinstance(v, str) and re.fullmatch(r"\d{5,30}", v):
                    add_id(out, k, v)
                elif isinstance(v, dict):
                    for kk in ("id", "value", "video_id", "post_id", "fbid"):
                        iv = v.get(kk)
                        if isinstance(iv, int):
                            add_id(out, k, str(iv))
                        elif isinstance(iv, str) and re.fullmatch(r"\d{5,30}", iv):
                            add_id(out, k, iv)
                            break
            walk_json(v, out, depth + 1)
    elif isinstance(obj, list):
        for v in obj:
            walk_json(v, out, depth + 1)


def _json_blobs(html):
    """Boc cac khoi JSON lon nhung trong <script> de parse that."""
    blobs = []
    for m in re.finditer(r"<script[^>]*>(.*?)</script>", html, re.S | re.I):
        s = m.group(1)
        if len(s) < 200:
            continue
        i = 0
        n = len(s)
        while i < n:
            c = s[i]
            if c in "{[":
                depth = 0
                j = i
                in_str = False
                esc = False
                while j < n:
                    ch = s[j]
                    if in_str:
                        if esc:
                            esc = False
                        elif ch == "\\":
                            esc = True
                        elif ch == '"':
                            in_str = False
                    else:
                        if ch == '"':
                            in_str = True
                        elif ch in "{[":
                            depth += 1
                        elif ch in "}]":
                            depth -= 1
                            if depth == 0:
                                break
                    j += 1
                if j - i > 120:
                    blobs.append(s[i:j + 1])
                i = j + 1
            else:
                i += 1
    return blobs


def decode_feedback(fid):
    """feedback_id (base64) -> so id"""
    try:
        pad = fid + "=" * (-len(fid) % 4)
        raw = base64.b64decode(pad, validate=False).decode("utf-8", "ignore")
    except Exception:
        return None
    m = re.search(r"(\d{6,25})", raw)
    return m.group(1) if m else None


def is_login_wall(html):
    if not html or len(html) < 500:
        return True
    low = html[:60000].lower()
    has_ids = bool(RE_ID.search(html))
    if has_ids:
        return False
    for mark in LOGIN_MARKS:
        if mark in low:
            return True
    if '"require"' in html or "serverjs" in low:
        return False
    return len(html) < 60000


def extract(html, base_url=""):
    """-> dict(key -> [ids])"""
    out = {}
    if not html:
        return out

    for m in RE_ID.finditer(html):
        key = None
        seg = m.group(0)
        # ⚠️ ĐỪNG đổi thành `\\?"(...)\\?"` cho khớp RE_ID ở trên. Nhìn thì là sửa
        # một thiếu sót thật (khoá ghi dạng escaped `\"page_id\":\"123\"` bị bỏ qua
        # im lặng), nhưng ĐÃ THỬ ngày 21/12/2025 và nó gây hồi quy nặng: mở thêm
        # hàng loạt ID vào tập ứng viên khiến `rank_post_ids` chọn sai Post ID —
        # reel ra `122115263780366171` thay vì `1128579363552114` (số chủ đã xác
        # nhận dán được vào trình quảng cáo). Muốn sửa thì phải chỉnh bộ xếp hạng
        # trước và đo lại trên link thật, đừng đổi riêng dòng này.
        km = re.search(r'"(' + _KEY_ALT + r')"', seg)
        if km:
            key = km.group(1)
        if key:
            add_id(out, key, m.group(1))

    for m in RE_ID_OBJ.finditer(html):
        km = re.search(r'"(' + _KEY_ALT + r')"', m.group(0))
        if km:
            add_id(out, km.group(1), m.group(1))

    for blob in _json_blobs(html):
        try:
            walk_json(json.loads(blob), out)
        except Exception:
            continue

    for rx in (RE_CANONICAL, RE_OGURL, RE_FBCONTENT):
        for m in rx.finditer(html):
            u = m.group(1).replace("\\/", "/").replace("&amp;", "&")
            kind, oid = parse_link(u)
            if oid:
                if kind in ("reel", "video"):
                    add_id(out, "video_id", oid)
                elif kind == "post":
                    add_id(out, "post_id", oid)
                elif kind == "photo":
                    add_id(out, "fbid", oid)

    for fb in list(out.get("feedback_id", [])):
        d = decode_feedback(fb)
        if d:
            add_id(out, "post_id", d)

    return out


def og_title(html):
    m = RE_OGTITLE.search(html or "")
    if not m:
        return ""
    t = m.group(1).replace("&amp;", "&").replace("&#039;", "'").replace("&quot;", '"')
    return t.strip()[:120]


# --------------------------------------------------------------------------
# 3. build uid
# --------------------------------------------------------------------------
def _first(ids, *names):
    for n in names:
        v = ids.get(n)
        if v:
            return v[0]
    return None


# Diem uu tien cua tung key khi doan "dau la ID bai viet".
# Ad Library can POST ID THUAN (khong co dau _), khac voi UID {page}_{post}.
POST_KEY_SCORE = {
    "top_level_post_id": 100,
    "post_id": 96,
    "postId": 94,
    "postID": 94,
    "story_fbid": 90,
    "share_fbid": 88,
    "reel_id": 80,
    "video_id": 76,
    "videoId": 76,
    "videoID": 76,
    "media_id": 60,
    "fbid": 56,
}

# Khoa thuc su mang ID BAI VIET (dan duoc vao Ad Library / trinh quang cao).
# Khac han reel_id/video_id/media_id/fbid — may cai do la ID noi dung, khong phai ID bai.
POST_KEYS = ("top_level_post_id", "post_id", "postId", "postID",
             "story_fbid", "share_fbid")

# ID tren link la nguon chac nhat -> cong diem manh
OID_BONUS = 130


def rank_post_ids(ids, oid=None, kind=None):
    """Xep hang moi ID co the la bai viet. -> [(id, key, score)] giam dan."""
    # Trang co boc ra duoc ID bai that khong? Quyet dinh co cong OID_BONUS hay khong.
    co_khoa_bai = any(k in POST_KEYS for k in (ids or {}))
    # Voi reel/video, so tren link la VIDEO ID — khong bao gio la Post ID. Do that
    # 21/12/2025: Facebook nhet CA video id LAN post id that vao cung khoa "post_id":
    #   /reel/9900112233445566 -> post_id = [9900112233445566, 7788990011223344, ...]
    #   /reel/9911223344556677 -> post_id = [7766554433221100, 9911223344556677, ...]
    # (so thu hai / thu nhat moi la so dan duoc vao trinh quang cao).
    # Nen chi loc theo ten khoa la khong du, phai PHAT thang ID trung link.
    co_bai_khac_oid = bool(oid) and any(
        x != oid for k in POST_KEYS for x in (ids or {}).get(k, []))
    best = {}
    for key, vals in (ids or {}).items():
        base = POST_KEY_SCORE.get(key)
        if base is None:
            continue
        for pos, val in enumerate(vals):
            score = base - pos * 5
            if oid and val == oid:
                if kind in ("reel", "video") and co_bai_khac_oid:
                    # Reel: so tren link la video id. Trang da cho ID bai KHAC roi
                    # -> day so nay xuong, neu khong nguoi dung dan vao trinh quang
                    # cao se khong ra bai.
                    score -= OID_BONUS
                elif key in POST_KEYS or not co_khoa_bai:
                    # Link permalink?story_fbid=... : so tren link DUNG la Post ID,
                    # cong diem de thang bai goi y lan trong HTML.
                    score += OID_BONUS
            if kind in ("reel", "video") and key in ("video_id", "videoId", "videoID",
                                                     "reel_id", "media_id"):
                score += 8
            if kind in ("post", "photo") and key in ("post_id", "postId", "postID",
                                                     "top_level_post_id", "story_fbid",
                                                     "share_fbid", "fbid"):
                score += 8
            prev = best.get(val)
            if prev is None or score > prev[1]:
                best[val] = (key, score)
    out = [(val, key, score) for val, (key, score) in best.items()]
    out.sort(key=lambda x: (-x[2], x[0]))
    return out


def confidence_of(post, oid, key, kind=None):
    """Nhan do tin cay de nguoi dung biet co nen dan ID nay hay khong."""
    if oid and post == oid:
        # Reel/video: so tren link la Video ID, KHONG BAO GIO la Post ID — ke ca khi
        # no duoc boc ra tu khoa "post_id" (do that 21/12/2025: Facebook nhet ca hai
        # vao cung khoa do). Ra den day nghia la trang khong cho duoc ID bai nao khac,
        # danh dung tam so tren link — nhung tuyet doi khong hua "Chac chan", vi nguoi
        # dung tin nhan do thi khong mo "Xem chi tiet" de thu ID du phong.
        if kind in ("reel", "video"):
            return "Trung bình (sai thì thử ID khác)", "video"
        return "Chắc chắn (lấy từ link)", "link"
    if key in POST_KEYS:
        return "Cao (bóc từ trang)", "html"
    if key:
        return "Trung bình (sai thì thử ID khác)", "video"
    return "Thấp", "unknown"


def build(ids, kind=None, oid=None):
    ids = ids or {}

    # --- Loai ID cua NGUOI DANG DANG NHAP ---
    # Do that 21/12/2025: moi trang Facebook deu nhung id cua chinh nguoi dang xem
    # (`viewerID`, `qeid`, `accountId`, `profile_id`, `fbid`...) va danh sach page ho
    # duoc quyen quan ly (`delegate_page_id`). App cu lay nham may so do lam Page/Owner,
    # nen quet trang nguoi khac lai ra ID cua minh — chi "dung" khi quet chinh trang
    # cua minh, vi luc do hai so tinh co trung nhau.
    KHOA_NGUOI_XEM = ("viewerID", "qeid", "accountId", "ACCOUNT_ID", "USER_ID",
                      "actorID", "actorId")
    nguoi_xem = {x for k in KHOA_NGUOI_XEM for x in ids.get(k, []) if x}
    # `userID` doi nghia theo loai link, do that 21/12/2025:
    #   link ten tuy chinh (kind None) -> userID[0] la TRANG dang xem, con lai la minh
    #   trang reel/bai            -> userID la chinh NGUOI DANG XEM
    ds_userid = ids.get("userID", [])
    nguoi_xem |= set(ds_userid if kind is not None else ds_userid[1:])

    def _sach(*khoa):
        """Lay gia tri dau tien KHAC id nguoi dang xem."""
        for k in khoa:
            for v in ids.get(k, []):
                if v and v not in nguoi_xem:
                    return v
        return None

    # `userID` la ID THAT cua trang dang xem khi link la ten tuy chinh
    # (`facebook.com/tencuaban`): HTML ghi
    # `"viewerID":<minh>,"userVanity":"tencuaban","userID":<trang do>`.
    # Xet TRUOC va KHONG loc qua `_sach`: quet chinh trang cua minh thi `userID`
    # trung `viewerID`, loai di la mat luon dap an dung.
    # ⛔ `delegate_page_id` da BO khoi danh sach — no la page cua NGUOI DANG NHAP.
    owner = None
    if kind is None:
        owner = _first(ids, "userID")
    if not owner:
        owner = _sach("owning_profile_id", "content_owner_id", "page_id",
                      "actor_id", "profile_id", "user_id")

    # Loai luon khoi ung vien Post ID: `fbid`/`profile_id` cua nguoi dang xem cung
    # lot vao day, lam link trang ca nhan tra ve chinh ID cua minh.
    ranked = [x for x in rank_post_ids(ids, oid, kind) if x[0] not in nguoi_xem]

    post = post_key = None
    if ranked:
        post, post_key, _ = ranked[0]

    # Link co san ID (reel/video/post) ma trang khong boc ra duoc -> dung ID tren link
    if not post and oid and kind in ("reel", "video", "post", "photo", "share"):
        post, post_key = oid, "link"

    video = _first(ids, "video_id", "videoId", "videoID", "reel_id", "media_id")
    if kind in ("reel", "video") and oid:
        video = oid
    if not video and kind in ("reel", "video"):
        video = oid
    ad = _first(ids, "ad_archive_id", "adArchiveID", "adArchiveId")

    uid = f"{owner}_{post}" if (owner and post) else (post or None)
    conf, src = confidence_of(post, oid, post_key, kind)

    # Cac ID khac de nguoi dung thu neu ID chinh khong dung
    alts = [{"id": i, "key": k} for i, k, _ in ranked if i != post][:8]

    links = {}
    if ad:
        links["Ad Library (theo ad id)"] = f"https://www.facebook.com/ads/library/?id={ad}"
    if owner:
        links["Ad Library (theo page)"] = f"https://www.facebook.com/ads/library/?view_all_page_id={owner}&active_status=all&ad_type=all&country=ALL"
        links["Trang / Profile"] = f"https://www.facebook.com/{owner}"
    if video:
        links["Xem video"] = f"https://www.facebook.com/watch/?v={video}"
    if owner and post:
        links["Xem bài viết"] = f"https://www.facebook.com/{owner}/posts/{post}"

    return {
        "uid": uid,
        "owner": owner,
        "post": post,
        "post_key": post_key,
        "post_conf": conf,
        "post_source": src,
        "post_alts": alts,
        "video": video,
        "ad_archive": ad,
        "links": links,
    }


# --------------------------------------------------------------------------
# 4. fetcher
# --------------------------------------------------------------------------
def make_session(cookie=None, proxy=None):
    import requests
    s = requests.Session()
    s.headers.update({
        "user-agent": UA,
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "accept-language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "none",
        "upgrade-insecure-requests": "1",
    })
    if cookie:
        s.headers["cookie"] = normalize_cookie(cookie)
    if proxy:
        s.proxies.update({"http": proxy, "https": proxy})
    return s


def normalize_cookie(c):
    c = (c or "").strip()
    if not c:
        return ""
    c = c.replace("\r", " ").replace("\n", " ")
    c = re.sub(r"^\s*(?:cookie|set-cookie)\s*:\s*", "", c, flags=re.I)
    c = c.strip().strip('"').strip("'")
    parts = [p.strip() for p in c.split(";") if p.strip()]
    return "; ".join(parts)


def cookie_parts(c):
    """'c_user=1; xs=2' -> {'c_user': '1', 'xs': '2'}"""
    out = {}
    for part in normalize_cookie(c).split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            k, v = k.strip(), v.strip()
            if k:
                out[k] = v
    return out


def mask(v, keep=4):
    v = v or ""
    if len(v) <= keep + 3:
        return v
    return v[:keep] + "…" + v[-3:]


# Cac dau hieu HTML chi xuat hien khi da dang nhap
LOGIN_OK_MARKS = (
    '"user_id":"',
    '"userid":"',
    '"actor_id":"',
    '"profile_id":"',
    '"is_logged_in":true',
    'id="usernav"',
    'id="blue_bar"',
)


def cookie_ok(s, cookie=None, timeout=15):
    """Kiem tra cookie con song khong. -> (ok, msg, detail)

    Sua loi ban 1.0: cu check "c_user=" trong HTML (chuoi nay khong bao gio
    xuat hien trong HTML) nen luc nao cung bao chet -> doi sang so khop dung
    gia tri c_user + cac dau hieu trang da dang nhap.
    """
    raw = cookie if cookie is not None else s.headers.get("cookie", "")
    ck = cookie_parts(raw)
    cu = ck.get("c_user", "")
    detail = []

    if not cu:
        return (False, "Thiếu c_user — chuỗi cookie dán chưa đúng",
                "Chuỗi cookie phải có dạng:\n\nc_user=1000xxxxxxxxxxx; xs=...; datr=...\n\n"
                "Lấy lại: F12 → Network → F5 → click request www.facebook.com → "
                "Request Headers → copy dòng 'cookie:'")
    if not cu.isdigit():
        return (False, "c_user không hợp lệ — dán nhầm thứ khác rồi",
                f"Giá trị c_user đọc được: {cu[:40]!r}")

    last_reason = "Cookie không dùng được"
    for url in ("https://www.facebook.com/", "https://m.facebook.com/"):
        try:
            r = s.get(url, timeout=timeout, allow_redirects=True)
        except Exception as e:
            detail.append(f"{url} -> lỗi kết nối: {type(e).__name__}")
            last_reason = "Không kết nối được Facebook (mạng lỗi hoặc proxy sai)"
            continue

        html = r.text or ""
        low = html.lower()
        final = (r.url or "").lower()
        detail.append(f"{url} -> HTTP {r.status_code} | {len(html)} ký tự | "
                      f"redirect: {r.url}")

        if "checkpoint" in final or "checkpoint" in low[:6000]:
            return (False, "Tài khoản đang bị checkpoint — vào Facebook xác minh rồi thử lại",
                    "\n".join(detail))

        logged = cu in html
        if not logged:
            for mark in LOGIN_OK_MARKS:
                if mark in low:
                    logged = True
                    break
        if "/login" in final or "login.php" in final:
            logged = False

        if logged and "login_form" not in low[:20000]:
            return True, f"Cookie sống (c_user={mask(cu)})", "\n".join(detail)

        last_reason = ("Bị đá về trang đăng nhập — cookie hết hạn HOẶC IP mạng của bạn "
                       "bị Facebook chặn")

    return False, last_reason, "\n".join(detail)


def candidates(url, kind, oid):
    out = [url]
    if oid and kind in ("reel", "video"):
        out += [
            f"https://www.facebook.com/reel/{oid}",
            f"https://www.facebook.com/watch/?v={oid}",
            f"https://www.facebook.com/video.php?v={oid}",
            f"https://m.facebook.com/watch/?v={oid}",
            f"https://mbasic.facebook.com/video.php?v={oid}",
            "https://www.facebook.com/plugins/video.php?show_text=0&href=" + quote(url, safe=""),
        ]
    elif oid and kind == "post":
        out += [
            f"https://mbasic.facebook.com/{oid}",
            f"https://m.facebook.com/{oid}",
        ]
    elif oid and kind == "photo":
        out += [
            f"https://mbasic.facebook.com/photo.php?fbid={oid}",
        ]
    seen, res = set(), []
    for u in out:
        if u not in seen:
            seen.add(u)
            res.append(u)
    return res


def resolve(url, cookie=None, proxy=None, timeout=25, stop=None):
    """Lay thong tin 1 link. -> dict"""
    res = {"input": url, "ok": False, "kind": None, "oid": None, "uid": None,
           "owner": None, "post": None, "video": None, "ad_archive": None,
           "post_key": None, "post_conf": "", "post_source": "", "post_alts": [],
           "ids": {}, "links": {}, "title": "", "status": "", "tried": []}

    url = clean_url(url)
    if not url:
        res["status"] = "Link rỗng"
        return res

    kind, oid = parse_link(url)
    res["kind"], res["oid"] = kind, oid

    s = make_session(cookie, proxy)
    last = ""
    # Gom ID qua NHIEU endpoint. Truoc day app dung ngay o URL dau tien co ids
    # khong rong -> link reel chi ra video_id la dung luon, bo lo mbasic/m co the
    # moi la cho co post_id that. Chi dung som khi da co khoa BAI (POST_KEYS).
    gom, gom_cand = {}, ""

    # Hang doi URL. Link /share/... luc dau chua biet la reel hay post nen chi co
    # DUNG MOT URL de thu; sau khi theo redirect biet loai that thi phai bo sung
    # cac endpoint cua loai do, neu khong link share mai khong ra ID bai.
    hang_doi = list(candidates(url, kind, oid))
    da_thu = set()
    while hang_doi:
        cand = hang_doi.pop(0)
        if cand in da_thu:
            continue
        da_thu.add(cand)
        if stop is not None and stop.is_set():
            res["status"] = "Đã dừng"
            return res
        try:
            r = s.get(cand, timeout=timeout, allow_redirects=True)
            res["tried"].append(f"{r.status_code} {cand}")
            if r.status_code != 200:
                last = f"HTTP {r.status_code}"
                continue
            html = r.text
            url_cuoi = r.url or ""
            # Facebook hay tra HTTP 200 roi chuyen huong ve /login -> trang do
            # khong phai noi dung, dung boc ID tu no.
            if is_login_wall(html) or "/login" in url_cuoi.split("?")[0]:
                last = "Bị chặn (login wall) → cần cookie"
                continue
            # link share/... : sau redirect moi biet link that
            fk, fo = parse_link(url_cuoi)
            if fo and (not oid or kind in ("share", None)):
                kind, oid = fk, fo
                res["kind"], res["oid"] = kind, oid
                # Nay moi biet la reel/post -> bo sung endpoint cua loai that.
                for them in candidates(url_cuoi, kind, oid):
                    if them not in da_thu and them not in hang_doi:
                        hang_doi.append(them)
            ids = extract(html, cand)
            for k, v in ids.items():
                cu = gom.setdefault(k, [])
                for x in v:
                    if x not in cu:
                        cu.append(x)
            if ids and not gom_cand:
                gom_cand = cand
            if not any(k in POST_KEYS for k in gom):
                # chua co ID bai that -> con URL nao thi thu tiep
                if not gom:
                    last = "Trang mở nhưng không thấy ID"
                continue
            ids, cand = gom, (gom_cand or cand)
            b = build(ids, kind, oid)
            res.update({
                "ok": bool(b["uid"]), "uid": b["uid"], "owner": b["owner"],
                "post": b["post"], "video": b["video"],
                "ad_archive": b["ad_archive"], "ids": ids, "links": b["links"],
                "post_key": b["post_key"], "post_conf": b["post_conf"],
                "post_source": b["post_source"], "post_alts": b["post_alts"],
                "title": og_title(html), "fetched_from": cand,
            })
            res["status"] = "OK" if b["uid"] else "Có dữ liệu nhưng thiếu ID"
            return res
        except Exception as e:
            last = f"Lỗi: {type(e).__name__}"
            continue

    # Het URL ma khong noi nao co khoa BAI. Dung nhung gi gom duoc (video_id,
    # fbid, owner...) con hon vut di; thieu thi lay ID tren link.
    if gom or oid:
        b = build(gom, kind, oid)
        res.update({"uid": b["uid"], "owner": b["owner"], "post": b["post"],
                    "video": b["video"], "ad_archive": b["ad_archive"],
                    "links": b["links"], "ids": gom,
                    "post_key": b["post_key"], "post_conf": b["post_conf"],
                    "post_source": b["post_source"], "post_alts": b["post_alts"]})
        if gom_cand:
            res["fetched_from"] = gom_cand
    # Lay duoc so nhung chua chac la ID BAI -> dung bao "OK", nguoi dung se
    # tuong dan vao trinh quang cao duoc.
    if res["post"] and not last:
        last = "Chưa chắc ID bài — nên nhập cookie hoặc dùng tab DÁN HTML"
    # Link trang ca nhan / fanpage: khong co bai nao de lay Post ID, nhung lay duoc
    # Page ID la da dung viec. Bao "Không lấy được" o day la noi sai.
    if not res["post"] and res["owner"]:
        last = "Lấy được Page/Owner ID (link này là trang, không phải bài viết)"
    res["status"] = last or "Không lấy được"
    return res


def resolve_batch(links, cookie=None, proxy=None, threads=3, delay=0.8,
                  on_result=None, stop=None):
    out = []
    lock = threading.Lock()
    it = iter(links)

    def worker():
        while True:
            if stop is not None and stop.is_set():
                return
            try:
                with lock:
                    link = next(it)
            except StopIteration:
                return
            try:
                r = resolve(link, cookie, proxy, stop=stop)
            except Exception as e:
                r = {"input": link, "ok": False, "uid": None,
                     "status": f"Lỗi: {type(e).__name__}"}
            with lock:
                out.append(r)
            if on_result:
                try:
                    on_result(r)
                except Exception:
                    pass
            time.sleep(delay * random.uniform(0.7, 1.4))

    ts = [threading.Thread(target=worker, daemon=True) for _ in range(max(1, threads))]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return out


# --------------------------------------------------------------------------
# 4B. tu cap nhat (hoi GitHub Releases)
# --------------------------------------------------------------------------
GITHUB_REPO = "huypham123312-rgb/get-uid-trend"
API_RELEASE = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
TRANG_RELEASE = f"https://github.com/{GITHUB_REPO}/releases/latest"


def _ver_tuple(s):
    """'v1.10' -> (1, 10). So sanh bang tuple so, khong so sanh chuoi:
    '1.10' < '1.9' neu so sanh chuoi, sai hoan toan."""
    return tuple(int(x) for x in re.findall(r"\d+", str(s or "")))


def kiem_ban_moi(timeout=8):
    """Hoi GitHub xem co ban moi hon APP_VER khong.

    -> dict {ver, url_exe, url_sha, ghi_chu} neu CO ban moi, nguoc lai None.
    MOI loi (mat mang, API gioi han, chua co release) deu tra None — kiem tra
    cap nhat that bai thi im lang, khong duoc lam phien nguoi dung.
    """
    try:
        import requests
        r = requests.get(API_RELEASE, timeout=timeout,
                         headers={"accept": "application/vnd.github+json"})
        if r.status_code != 200:
            return None
        d = r.json()
        ver = str(d.get("tag_name") or "").lstrip("vV")
        if not ver or _ver_tuple(ver) <= _ver_tuple(APP_VER):
            return None
        # Moi ban phat hanh co file cho CA HAI nen tang. Chon dung file cua may
        # dang chay, va chon dung file .sha256 DI KEM no (co nhieu file .sha256).
        duoi = ".zip" if LA_MAC else ".exe"
        url_exe = url_sha = ""
        for a in (d.get("assets") or []):
            ten = (a.get("name") or "").lower()
            if ten.endswith(duoi + ".sha256"):
                url_sha = a.get("browser_download_url") or ""
            elif ten.endswith(duoi):
                url_exe = a.get("browser_download_url") or ""
        return {"ver": ver, "url_exe": url_exe, "url_sha": url_sha,
                "ghi_chu": (d.get("body") or "")[:500]}
    except Exception:
        return None


def tai_ban_moi(url_exe, url_sha="", tien_do=None, timeout=180):
    """Tai exe moi ve thu muc tam va KIEM SHA-256. -> duong dan file tai duoc.

    Khong khop hash thi xoa file va nem loi — tuyet doi khong cho chay mot file
    thuc thi khong dung ban da phat hanh.
    """
    import hashlib
    import tempfile

    import requests
    if not url_exe:
        raise RuntimeError("Bản phát hành không có file cho "
                           + ("macOS (.zip)" if LA_MAC else "Windows (.exe)"))

    mong_doi = ""
    if url_sha:
        try:
            rs = requests.get(url_sha, timeout=30)
            if rs.status_code == 200:
                phan = rs.text.strip().split()
                if phan:
                    mong_doi = phan[0].lower()
        except Exception:
            mong_doi = ""

    r = requests.get(url_exe, timeout=timeout, stream=True)
    r.raise_for_status()
    tong = int(r.headers.get("content-length") or 0)
    dich = os.path.join(tempfile.gettempdir(),
                        "GetUID-TREND-moi" + (".zip" if LA_MAC else ".exe"))
    h = hashlib.sha256()
    da = 0
    with open(dich, "wb") as f:
        for khoi in r.iter_content(65536):
            if not khoi:
                continue
            f.write(khoi)
            h.update(khoi)
            da += len(khoi)
            if tien_do:
                tien_do(da, tong)

    if mong_doi and h.hexdigest().lower() != mong_doi:
        try:
            os.remove(dich)
        except Exception:
            pass
        raise RuntimeError("File tải về không khớp SHA-256 — đã huỷ để an toàn")
    if not mong_doi:
        raise RuntimeError("Bản phát hành thiếu file .sha256 — không kiểm được "
                           "tính toàn vẹn, dừng để an toàn")
    return dich


def thay_file_va_chay_lai(file_moi):
    """Windows khoa file .exe dang chay nen khong ghi de truc tiep duoc.

    Nho mot file .bat: doi tien trinh nay thoat han roi moi doi file va chay lai.
    """
    import subprocess
    import tempfile
    if not getattr(sys, "frozen", False):
        raise RuntimeError("Chỉ bản đóng gói mới tự cập nhật được. "
                           "Bản chạy từ mã nguồn thì dùng git pull.")
    if not LA_WIN:
        # macOS: app la mot .app bundle (ca thu muc), khong phai mot file doi cho
        # duoc; thay nong con vuong Gatekeeper va chu ky. Mo thu muc chua ban vua
        # tai de nguoi dung keo vao Applications — dung thoi quen tren macOS.
        try:
            subprocess.Popen(["open", "-R", file_moi])
        except Exception:
            webbrowser.open(TRANG_RELEASE)
        raise RuntimeError(
            "Trên macOS hãy tự thay: bản mới vừa tải nằm ở\n" + file_moi
            + "\n\nGiải nén rồi kéo Get UID _ TREND.app vào thư mục Applications, "
              "ghi đè bản cũ.")
    hien_tai = os.path.abspath(sys.executable)
    ten_exe = os.path.basename(hien_tai)
    bat = os.path.join(tempfile.gettempdir(), "capnhat-getuid.bat")
    # Do that 21/12/2025, hai lan hong:
    #  1. Doi theo PID cha: ban onefile chay HAI tien trinh, con van giu khoa .exe
    #     -> move that bai, ma .bat khong kiem errorlevel nen van chay tiep + tu xoa.
    #  2. Chi thu move lai: tien trinh con thanh MO COI sau khi cua so dong, song
    #     mai, giu khoa mai -> thu 40 lan cung vo ich.
    # Nen phai GIET HAN moi tien trinh cung ten roi hang moi doi file.
    dong = [
        "@echo off",
        "ping -n 3 127.0.0.1 >nul",
        'taskkill /F /IM "' + ten_exe + '" >nul 2>&1',
        "ping -n 3 127.0.0.1 >nul",
        "set /a n=0",
        ":thu",
        'move /y "' + file_moi + '" "' + hien_tai + '" >nul 2>&1',
        "if not errorlevel 1 goto xong",
        "set /a n+=1",
        "if %n% GEQ 40 goto thatbai",
        "ping -n 2 127.0.0.1 >nul",
        "goto thu",
        ":xong",
        'start "" "' + hien_tai + '"',
        'del "%~f0"',
        "exit /b 0",
        ":thatbai",
        "echo.",
        "echo Khong thay duoc file sau 80 giay - co the app van dang chay.",
        'echo Ban moi da tai ve: ' + file_moi,
        "echo Hay dong app roi chep de file do len app cu.",
        "echo.",
        "pause",
    ]
    with open(bat, "w", encoding="utf-8") as f:
        f.write("\r\n".join(dong) + "\r\n")
    co = 0x08000000  # CREATE_NO_WINDOW: dung nhay cua so den
    subprocess.Popen(["cmd", "/c", bat], creationflags=co, close_fds=True)


# --------------------------------------------------------------------------
# 5. export
# --------------------------------------------------------------------------
COLS = ["input", "post", "post_conf", "post_alts", "uid", "kind", "owner",
        "video", "ad_archive", "title", "fetched_from"]

HEADERS = ["Link", "Post ID (dán vào trình ads)", "Độ tin cậy", "ID khác (thử nếu sai)",
           "UID (page_post)", "Loại", "Page/Owner ID", "Video ID", "Ad Archive ID",
           "Tiêu đề", "Nguồn"]


def alts_text(r, sep=" "):
    """Danh sach ID du phong dang chuoi, de copy thang ra ngoai."""
    return sep.join(a.get("id", "") for a in (r.get("post_alts") or []) if a.get("id"))


def _row(r):
    return [r.get("input", ""), r.get("post") or "", r.get("post_conf") or "",
            alts_text(r), r.get("uid") or "", r.get("kind") or "",
            r.get("owner") or "", r.get("video") or "", r.get("ad_archive") or "",
            r.get("title") or "", r.get("fetched_from") or ""]


def export_csv(rows, path):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADERS)
        for r in rows:
            w.writerow(_row(r))
    return path


def export_xlsx(rows, path):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
    except Exception:
        return export_csv(rows, os.path.splitext(path)[0] + ".csv")
    wb = Workbook()
    ws = wb.active
    ws.title = "UID"
    ws.append(HEADERS)
    fill = PatternFill("solid", fgColor="1F6FEB")
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = fill
        c.alignment = Alignment(horizontal="center", vertical="center")
    for r in rows:
        ws.append(_row(r))
    widths = [52, 22, 30, 30, 8, 18, 20, 18, 40, 40]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    wb.save(path)
    return path


# --------------------------------------------------------------------------
# 6. CLI
# --------------------------------------------------------------------------
def cli(argv):
    ap = argparse.ArgumentParser(description=f"{APP_NAME} {APP_VER}")
    ap.add_argument("links", nargs="*", help="link facebook")
    ap.add_argument("--file", help="file txt, moi dong 1 link")
    ap.add_argument("--cookie", default=None)
    ap.add_argument("--proxy", default=None)
    ap.add_argument("--html", help="parse tu file html da luu (offline)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", help="xuat csv/xlsx")
    a = ap.parse_args(argv)

    if a.html:
        with open(a.html, "r", encoding="utf-8", errors="ignore") as f:
            html = f.read()
        ids = extract(html)
        b = build(ids)
        r = {"input": a.html, "ok": bool(b["uid"]), "uid": b["uid"],
             "owner": b["owner"], "post": b["post"], "video": b["video"],
             "ad_archive": b["ad_archive"], "ids": ids, "links": b["links"],
             "post_key": b["post_key"], "post_conf": b["post_conf"],
             "post_source": b["post_source"], "post_alts": b["post_alts"],
             "status": "OK" if b["uid"] else "Khong thay ID"}
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0 if r["ok"] else 1

    links = list(a.links)
    if a.file:
        with open(a.file, "r", encoding="utf-8-sig", errors="ignore") as f:
            links += [l.strip() for l in f if l.strip()]
    if not links:
        ap.print_help()
        return 2

    rows = resolve_batch(links, cookie=a.cookie, proxy=a.proxy, threads=3)
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for r in rows:
            print(f"{r.get('uid') or '---':<32} {r.get('status',''):<32} {r['input']}")
            if r.get("links"):
                for k, v in r["links"].items():
                    print(f"    {k}: {v}")
    if a.out:
        p = export_xlsx(rows, a.out) if a.out.lower().endswith(".xlsx") else export_csv(rows, a.out)
        print(f"\n-> {p}")
    return 0


# --------------------------------------------------------------------------
# 7. GUI
# --------------------------------------------------------------------------
BG = "#0f1420"
BG2 = "#161d2c"
BG3 = "#1d2739"
FG = "#e6edf7"
MUT = "#8b9bb4"
ACC = "#2f81f7"
ACC2 = "#1f6feb"
OKC = "#3fb950"
ERRC = "#f85149"
WARNC = "#d29922"


def run_gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    root = tk.Tk()
    root.title(f"{APP_NAME}  v{APP_VER}")
    root.geometry("1380x830")
    root.minsize(1040, 660)
    root.configure(bg=BG)

    st = ttk.Style()
    try:
        st.theme_use("clam")
    except Exception:
        pass
    st.configure(".", background=BG, foreground=FG, fieldbackground=BG3,
                 bordercolor=BG3, lightcolor=BG3, darkcolor=BG3)
    st.configure("TFrame", background=BG)
    st.configure("Card.TFrame", background=BG2)
    st.configure("TLabel", background=BG, foreground=FG, font=("Segoe UI", 9))
    st.configure("Muted.TLabel", background=BG, foreground=MUT, font=("Segoe UI", 8))
    st.configure("H1.TLabel", background=BG, foreground=FG, font=("Segoe UI", 15, "bold"))
    st.configure("H2.TLabel", background=BG2, foreground=FG, font=("Segoe UI", 10, "bold"))
    st.configure("TCheckbutton", background=BG, foreground=FG)
    st.configure("TButton", background=BG3, foreground=FG, font=("Segoe UI", 9),
                 borderwidth=0, padding=6)
    st.map("TButton", background=[("active", "#2b3852")])
    st.configure("Go.TButton", background=ACC2, foreground="#ffffff",
                 font=("Segoe UI", 11, "bold"), padding=10)
    st.map("Go.TButton", background=[("active", ACC)])
    st.configure("Stop.TButton", background="#6b2230", foreground="#ffffff",
                 font=("Segoe UI", 9, "bold"), padding=6)
    st.configure("TEntry", fieldbackground=BG3, foreground=FG, insertcolor=FG,
                 borderwidth=0, padding=5)
    st.configure("TNotebook", background=BG, borderwidth=0)
    st.configure("TNotebook.Tab", background=BG2, foreground=MUT,
                 padding=(16, 8), font=("Segoe UI", 9, "bold"), borderwidth=0)
    st.map("TNotebook.Tab", background=[("selected", BG)], foreground=[("selected", ACC)])
    st.configure("Treeview", background=BG2, fieldbackground=BG2, foreground=FG,
                 borderwidth=0, rowheight=26, font=("Segoe UI", 9))
    st.configure("Treeview.Heading", background=BG3, foreground=MUT,
                 font=("Segoe UI", 9, "bold"), borderwidth=0, padding=6)
    st.map("Treeview", background=[("selected", "#25405f")])
    st.configure("TProgressbar", background=ACC2, troughcolor=BG3, borderwidth=0)
    st.configure("TCombobox", fieldbackground=BG3, background=BG3, foreground=FG)

    cfg = cfg_load()
    state = {"rows": [], "stop": None, "busy": False}
    q = _queue.Queue()

    # ---------------- header
    head = ttk.Frame(root)
    head.pack(fill="x", padx=16, pady=(14, 6))
    ttk.Label(head, text="⚡ Get UID _ TREND", style="H1.TLabel").pack(side="left")
    ttk.Label(head, text=f"v{APP_VER}  ·  lấy UID bài đăng / reel / video Facebook",
              style="Muted.TLabel").pack(side="left", padx=12, pady=(6, 0))
    lbl_cookie = ttk.Label(head, text="● chưa kiểm tra", style="Muted.TLabel")
    lbl_cookie.pack(side="right")
    # Nut cap nhat LUON hien. Truoc day no an khi khong co ban moi, nhung nhu vay
    # nguoi dung khong co cach nao biet app da kiem chua — tuong tinh nang khong co.
    nut_capnhat = ttk.Button(head, text="Kiểm tra cập nhật")
    nut_capnhat.pack(side="right", padx=(0, 14))
    ban_moi = {"tt": None}

    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True, padx=12, pady=(0, 8))

    # ================= TAB 1: fetch
    tab1 = ttk.Frame(nb)
    nb.add(tab1, text="  LẤY UID  ")

    top = ttk.Frame(tab1)
    top.pack(fill="both", expand=False, padx=6, pady=6)
    top.columnconfigure(0, weight=1)
    top.columnconfigure(1, minsize=352)

    left = ttk.Frame(top, style="Card.TFrame")
    left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
    ttk.Label(left, text="DAN LINK VÀO ĐÂY (mỗi dòng 1 link)", style="H2.TLabel").pack(
        anchor="w", padx=10, pady=(8, 4))
    txt_wrap = tk.Frame(left, bg=BG2)
    txt_wrap.pack(fill="both", expand=True, padx=10, pady=(0, 8))
    txt = tk.Text(txt_wrap, height=9, bg=BG3, fg=FG, insertbackground=FG,
                  relief="flat", font=("Consolas", 9), wrap="none", undo=True,
                  padx=8, pady=6, selectbackground="#25405f")
    sb = ttk.Scrollbar(txt_wrap, command=txt.yview)
    txt.configure(yscrollcommand=sb.set)
    txt.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    txt.insert("1.0", cfg.get("last_links", ""))

    rowb = ttk.Frame(left, style="Card.TFrame")
    rowb.pack(fill="x", padx=10, pady=(0, 10))

    right = ttk.Frame(top, style="Card.TFrame")
    right.grid(row=0, column=1, sticky="nsew")

    ttk.Label(right, text="CẤU HÌNH", style="H2.TLabel").pack(anchor="w", padx=10, pady=(8, 6))

    ttk.Label(right, text="Cookie Facebook (c_user=...; xs=...)", style="Muted.TLabel").pack(
        anchor="w", padx=10)
    ent_cookie = ttk.Entry(right, show="•")
    ent_cookie.pack(fill="x", padx=10, pady=(2, 2))
    ttk.Label(right, text="Dán cả chuỗi dài, phải có c_user=… và xs=…",
              style="Muted.TLabel").pack(anchor="w", padx=10, pady=(0, 4))
    if cfg.get("cookie"):
        ent_cookie.insert(0, cfg["cookie"])

    cb_row = ttk.Frame(right, style="Card.TFrame")
    cb_row.pack(fill="x", padx=10, pady=(0, 8))
    var_show = tk.BooleanVar(value=False)

    def toggle_show():
        ent_cookie.configure(show="" if var_show.get() else "•")
    ttk.Checkbutton(cb_row, text="Hiện", variable=var_show,
                    command=toggle_show).pack(side="left")

    def do_check_cookie():
        ck = ent_cookie.get().strip()
        if not ck:
            messagebox.showinfo(APP_NAME, "Chưa nhập cookie.\n\nLấy cookie: mở Facebook trên Chrome → F12 → "
                                          "tab Network → F5 → bấm 1 request bất kỳ → copy dòng 'cookie' "
                                          "trong Request Headers.")
            return
        lbl_cookie.configure(text="● đang kiểm tra...", foreground=WARNC)
        root.update_idletasks()

        def job():
            # Luon tra ket qua ve UI, ke ca khi loi -> khong bao gio treo o "dang kiem tra"
            try:
                ok, msg, detail = cookie_ok(make_session(ck), ck)
            except Exception as e:
                ok, msg, detail = False, f"Lỗi khi kiểm tra: {type(e).__name__}", str(e)
            q.put(("cookie", (ok, msg, detail)))
        threading.Thread(target=job, daemon=True).start()

    ttk.Button(cb_row, text="Kiểm tra cookie", command=do_check_cookie).pack(side="right")

    ttk.Label(right, text="Proxy (tuỳ chọn)  http://user:pass@ip:port", style="Muted.TLabel").pack(
        anchor="w", padx=10)
    ent_proxy = ttk.Entry(right)
    ent_proxy.pack(fill="x", padx=10, pady=(2, 8))
    if cfg.get("proxy"):
        ent_proxy.insert(0, cfg["proxy"])

    opt = ttk.Frame(right, style="Card.TFrame")
    opt.pack(fill="x", padx=10, pady=(0, 8))
    ttk.Label(opt, text="Luồng:", style="Muted.TLabel").pack(side="left")
    var_threads = tk.IntVar(value=int(cfg.get("threads", 3)))
    ttk.Spinbox(opt, from_=1, to=10, width=4, textvariable=var_threads).pack(side="left", padx=(4, 14))
    ttk.Label(opt, text="Delay(s):", style="Muted.TLabel").pack(side="left")
    var_delay = tk.DoubleVar(value=float(cfg.get("delay", 0.8)))
    ttk.Spinbox(opt, from_=0, to=10, increment=0.2, width=4, textvariable=var_delay).pack(side="left", padx=4)

    var_save = tk.BooleanVar(value=bool(cfg.get("save_cookie", True)))
    ttk.Checkbutton(right, text="Nhớ cookie cho lần sau", variable=var_save).pack(
        anchor="w", padx=10, pady=(0, 10))

    # go button
    go = ttk.Button(tab1, text="▶  BẮT ĐẦU LẤY UID", style="Go.TButton")
    go.pack(fill="x", padx=6, pady=(0, 6))

    prog = ttk.Progressbar(tab1, mode="determinate")
    prog.pack(fill="x", padx=6)

    status = ttk.Label(tab1, text="Sẵn sàng.", style="Muted.TLabel")
    status.pack(anchor="w", padx=8, pady=(4, 4))

    # results
    res_wrap = ttk.Frame(tab1)
    res_wrap.pack(fill="both", expand=True, padx=6, pady=(0, 6))
    # Co tung them cot "ID khac" o day (21/12/2025) roi BO: cot dai lam bang roi mat,
    # ma ID du phong gio hiem dung vi cot Post ID da ra dung so. Duong copy van con
    # o menu chuot phai, nut "Copy ID khac" va file Excel/CSV.
    cols = ("n", "link", "post", "conf", "uid", "owner", "kind", "status")
    heads = ("#", "Link", "Post ID (dán vào trình ads)", "Độ tin cậy",
             "UID (page_post)", "Page/Owner", "Loại", "Trạng thái")
    widths = (38, 300, 190, 168, 250, 128, 58, 165)
    tv = ttk.Treeview(res_wrap, columns=cols, show="headings", height=12)
    for c, h, w in zip(cols, heads, widths):
        # anchor="w" cho CA heading lan cell. Thieu o heading thi ttk tu can GIUA
        # tieu de trong khi du lieu can trai -> nhin nhu bang bi lech cot.
        tv.heading(c, text=h, anchor="w")
        tv.column(c, width=w, anchor="w", stretch=(c == "link"))
    vsb = ttk.Scrollbar(res_wrap, orient="vertical", command=tv.yview)
    hsb = ttk.Scrollbar(res_wrap, orient="horizontal", command=tv.xview)
    tv.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    tv.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    hsb.grid(row=1, column=0, sticky="ew")
    res_wrap.rowconfigure(0, weight=1)
    res_wrap.columnconfigure(0, weight=1)

    tv.tag_configure("ok", foreground="#7ee787")
    tv.tag_configure("bad", foreground="#ff7b72")
    tv.tag_configure("warn", foreground="#e3b341")
    # Nhay ~1 giay sau khi chep, de nguoi dung thay ngay la da chep duoc.
    tv.tag_configure("vua_chep", background=ACC2, foreground="#ffffff")

    # export bar
    # `before=res_wrap` + side="bottom": bang ket qua pack truoc voi expand=True nen
    # no nuot het cho con lai, day thanh nut nay ra ngoai man hinh o co cua so mac
    # dinh (do thay 21/12/2025: phai phong to cua so moi thay nut). Dat truoc res_wrap
    # trong danh sach pack thi thanh nut luon duoc cap cho, bang tu co lai.
    exp = ttk.Frame(tab1)
    exp.pack(side="bottom", fill="x", padx=6, pady=(0, 8), before=res_wrap)

    def export(kind):
        if not state["rows"]:
            messagebox.showinfo(APP_NAME, "Chưa có kết quả để xuất.")
            return
        ext = ".xlsx" if kind == "xlsx" else ".csv"
        p = filedialog.asksaveasfilename(
            defaultextension=ext,
            initialfile=f"hguid_{time.strftime('%Y%m%d_%H%M')}{ext}",
            filetypes=[("Excel", "*.xlsx")] if kind == "xlsx" else [("CSV", "*.csv")])
        if not p:
            return
        try:
            if kind == "xlsx":
                export_xlsx(state["rows"], p)
            else:
                export_csv(state["rows"], p)
            status.configure(text=f"Đã xuất: {p}")
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Lỗi xuất file: {e}")

    ttk.Button(exp, text="Xuất Excel", command=lambda: export("xlsx")).pack(side="left")
    ttk.Button(exp, text="Xuất CSV", command=lambda: export("csv")).pack(side="left", padx=6)

    def copy_all_uid():
        uids = [r.get("uid") for r in state["rows"] if r.get("uid")]
        if not uids:
            return
        root.clipboard_clear()
        root.clipboard_append("\n".join(uids))
        status.configure(text=f"Đã copy {len(uids)} UID vào clipboard.")

    def copy_all_post():
        posts = [r.get("post") for r in state["rows"] if r.get("post")]
        if not posts:
            messagebox.showinfo(APP_NAME, "Chưa có Post ID nào.")
            return
        root.clipboard_clear()
        root.clipboard_append("\n".join(posts))
        status.configure(text=f"Đã copy {len(posts)} Post ID — dán thẳng vào trình ads.")

    # copy_post/copy_alts dinh nghia ben duoi -> goi qua lambda de tra ten luc bam,
    # khong phai luc dung nut.
    ttk.Button(exp, text="Copy Post ID dòng chọn",
               command=lambda: copy_post()).pack(side="left")
    ttk.Button(exp, text="Copy tất cả Post ID",
               command=copy_all_post).pack(side="left", padx=6)
    ttk.Button(exp, text="Copy tất cả UID", command=copy_all_uid).pack(side="left", padx=6)
    ttk.Button(exp, text="Xoá kết quả", command=lambda: clear()).pack(side="right")

    # context menu
    menu = tk.Menu(root, tearoff=0, bg=BG2, fg=FG, activebackground=ACC2,
                   activeforeground="#fff", borderwidth=0)

    def sel_row():
        s = tv.selection()
        if not s:
            return None
        idx = int(tv.item(s[0], "values")[0]) - 1
        if 0 <= idx < len(state["rows"]):
            return state["rows"][idx]
        return None

    def nhay_da_chep(nhan="✓ ĐÃ CHÉP", cot="post"):
        """Bao ngay TAI DONG vua bam: doi mau dong + doi duoi o vua chep, ~1 giay.

        Dong trang thai nam tan tren dau bang nen bam xong khong ai thay gi — phan
        hoi phai o ngay cho mat dang nhin.
        `cot` = ten cot trong `cols` (post / owner). nhan=None thi chi nhay mau.
        """
        s = tv.selection()
        if not s:
            return
        vi_tri = cols.index(cot) if cot in cols else -1
        item = s[0]
        tag_cu = tv.item(item, "tags")
        gia_tri_cu = list(tv.item(item, "values"))
        moi = list(gia_tri_cu)
        # nhan=None: chi nhay mau (vd copy UID — doi chu o o Post ID la sai cho).
        if nhan and 0 <= vi_tri < len(moi) and moi[vi_tri] not in ("", "-"):
            so = str(moi[vi_tri]).split(ICON_COPY)[0].rstrip()
            moi[vi_tri] = f"{so}  {nhan}"
        tv.item(item, tags=("vua_chep",), values=moi)

        def tra_lai():
            if tv.exists(item):
                tv.item(item, tags=tag_cu, values=gia_tri_cu)

        root.after(1000, tra_lai)

    def copy_post():
        r = sel_row()
        if r and r.get("post"):
            root.clipboard_clear()
            root.clipboard_append(r["post"])
            status.configure(text=f"Đã copy Post ID: {r['post']}  → dán vào trình ads")
            nhay_da_chep(cot="post")
        else:
            status.configure(text="Dòng này không có Post ID.")

    def copy_owner():
        r = sel_row()
        if r and r.get("owner"):
            root.clipboard_clear()
            root.clipboard_append(r["owner"])
            status.configure(
                text=f"Đã copy Page/Owner ID: {r['owner']}  → xem mọi quảng cáo của trang này")
            nhay_da_chep(cot="owner")
        else:
            status.configure(text="Dòng này không có Page/Owner ID.")

    def copy_alts():
        r = sel_row()
        ds = alts_text(r or {}, sep="\n")
        if ds:
            root.clipboard_clear()
            root.clipboard_append(ds)
            n = len(ds.splitlines())
            status.configure(text=f"Đã copy {n} ID khác — thử từng cái vào trình ads.")
            nhay_da_chep(None)
        else:
            status.configure(text="Dòng này không có ID dự phòng nào.")

    def copy_uid():
        r = sel_row()
        if r and r.get("uid"):
            root.clipboard_clear()
            root.clipboard_append(r["uid"])
            status.configure(text=f"Đã copy UID: {r['uid']}")
            nhay_da_chep(None)

    def copy_link():
        r = sel_row()
        if r:
            root.clipboard_clear()
            root.clipboard_append(r["input"])

    def open_adlib():
        r = sel_row()
        if not r:
            return
        u = ((r.get("links") or {}).get("Ad Library (theo ad id)") or
             (r.get("links") or {}).get("Ad Library (theo page)"))
        if u:
            webbrowser.open(u)
        elif r.get("post"):
            webbrowser.open(f"https://www.facebook.com/ads/library/?id={r['post']}")
        else:
            status.configure(text="Không có link Ad Library cho dòng này.")

    def detail():
        r = sel_row()
        if not r:
            return
        win = tk.Toplevel(root)
        win.title("Chi tiết")
        win.geometry("820x620")
        win.configure(bg=BG)
        t = tk.Text(win, bg=BG2, fg=FG, relief="flat", font=("Consolas", 9),
                    padx=10, pady=10, wrap="word")
        t.pack(fill="both", expand=True)

        body = [
            "════════ DÁN VÀO AD LIBRARY ════════",
            f"  Post ID : {r.get('post') or '(không tìm được)'}",
            f"  Nguồn   : {r.get('post_conf') or '-'}",
            "",
            "  (Trình ads cần POST ID THUẦN — đừng dán UID có dấu _)",
            "",
            "════════ UID ĐẦY ĐỦ (cho tool/API khác) ════════",
            f"  UID     : {r.get('uid') or '-'}",
            "",
            f"LINK      : {r.get('input')}",
            f"Loại      : {r.get('kind')}",
            f"Page/Owner: {r.get('owner')}",
            f"Video ID  : {r.get('video')}",
            f"Ad Arch ID: {r.get('ad_archive')}",
            f"Tiêu đề   : {r.get('title')}",
            f"Trạng thái: {r.get('status')}",
        ]

        alts = r.get("post_alts") or []
        if alts:
            body += ["", "--- ID khác tìm thấy (ID trên sai thì thử mấy cái này) ---"]
            for a in alts:
                body.append(f"  {a.get('id'):<22} (khóa: {a.get('key')})")

        body += ["", "--- Toàn bộ ID thô bóc từ trang ---"]
        for k, v in (r.get("ids") or {}).items():
            body.append(f"  {k:22s} {', '.join(v[:6])}")

        if r.get("links"):
            body += ["", "--- Link nhanh ---"]
            for k, v in r["links"].items():
                body.append(f"{k}:\n  {v}")
        if r.get("tried"):
            body += ["", "--- Đã thử ---"] + list(r["tried"])

        t.insert("1.0", "\n".join(body))
        t.configure(state="disabled")

        bar = ttk.Frame(win)
        bar.pack(fill="x", pady=6, padx=10)

        def _cp(txtv, label):
            if not txtv:
                return
            win.clipboard_clear()
            win.clipboard_append(txtv)
            status.configure(text=f"Đã copy {label}: {txtv}")

        ttk.Button(bar, text="Copy Post ID",
                   command=lambda: _cp(r.get("post"), "Post ID")).pack(side="left")
        ttk.Button(bar, text="Copy ID khác",
                   command=lambda: _cp(alts_text(r, sep="\n"),
                                       "ID khác")).pack(side="left", padx=6)
        ttk.Button(bar, text="Copy UID",
                   command=lambda: _cp(r.get("uid"), "UID")).pack(side="left", padx=6)
        ttk.Button(bar, text="Đóng", command=win.destroy).pack(side="right")

    menu.add_command(label="Copy Post ID (dán vào trình ads)", command=copy_post)
    menu.add_command(label="Copy ID khác (thử nếu ID trên sai)", command=copy_alts)
    menu.add_command(label="Copy Page/Owner ID", command=copy_owner)
    menu.add_command(label="Copy UID đầy đủ", command=copy_uid)
    menu.add_command(label="Copy link", command=copy_link)
    menu.add_separator()
    menu.add_command(label="Mở Ad Library", command=open_adlib)
    menu.add_command(label="Xem chi tiết", command=detail)
    tv.bind("<Button-3>", lambda e: (tv.selection_set(tv.identify_row(e.y)) if tv.identify_row(e.y) else None,
                                     menu.tk_popup(e.x_root, e.y_root)))

    # Treeview khong nhet duoc nut vao trong o, nen cho bam THANG vao o la chep luon
    # — nhanh hon nut. Ap cho hai cot hay dung nhat: Post ID va Page/Owner.
    O_CHEP = {
        f"#{cols.index('post') + 1}": lambda: copy_post(),
        f"#{cols.index('owner') + 1}": lambda: copy_owner(),
    }

    def bam_chep(e):
        if tv.identify_region(e.x, e.y) != "cell":
            return
        lam = O_CHEP.get(tv.identify_column(e.x))
        if not lam:
            return
        hang = tv.identify_row(e.y)
        if not hang:
            return
        tv.selection_set(hang)
        lam()

    tv.bind("<Button-1>", bam_chep, add="+")
    # Bam doi o cot chep duoc thi da chep roi, dung mo them cua so chi tiet cho roi.
    tv.bind("<Double-1>",
            lambda e: None if tv.identify_column(e.x) in O_CHEP else detail())

    def clear():
        state["rows"] = []
        for i in tv.get_children():
            tv.delete(i)
        prog["value"] = 0
        status.configure(text="Đã xoá.")

    # ---------------- run
    def collect_links():
        raw = txt.get("1.0", "end")
        out, seen = [], set()
        for line in raw.splitlines():
            for part in re.split(r"[\s,]+", line):
                u = clean_url(part)
                if not u:
                    continue
                if "facebook.com" not in u and "fb.watch" not in u and "fb.com" not in u:
                    continue
                if u not in seen:
                    seen.add(u)
                    out.append(u)
        return out

    def start():
        if state["busy"]:
            return
        links = collect_links()
        if not links:
            messagebox.showinfo(APP_NAME, "Chưa có link Facebook nào hợp lệ.\nDán link reel / video / post vào ô bên trái.")
            return
        cookie = ent_cookie.get().strip()
        proxy = ent_proxy.get().strip() or None
        if var_save.get():
            cfg_save({"cookie": cookie, "proxy": proxy or "",
                      "threads": var_threads.get(), "delay": var_delay.get(),
                      "save_cookie": True, "last_links": txt.get("1.0", "end").strip()[:4000]})
        state["rows"] = []
        for i in tv.get_children():
            tv.delete(i)
        prog.configure(maximum=len(links), value=0)
        state["busy"] = True
        state["stop"] = threading.Event()
        go.configure(state="disabled", text="⏳ ĐANG CHẠY...")
        status.configure(text=f"Đang xử lý {len(links)} link...")

        def job():
            def on_result(r):
                q.put(("row", r))
            resolve_batch(links, cookie=cookie, proxy=proxy,
                          threads=var_threads.get(), delay=var_delay.get(),
                          on_result=on_result, stop=state["stop"])
            q.put(("done", None))

        threading.Thread(target=job, daemon=True).start()

    go.configure(command=start)

    # ---------------- TAB 2: paste html
    tab2 = ttk.Frame(nb)
    nb.add(tab2, text="  DÁN HTML  ")
    ttk.Label(tab2, text="Cách này KHÔNG cần cookie, KHÔNG bị chặn IP:", style="H2.TLabel").pack(
        anchor="w", padx=10, pady=(10, 2))
    ttk.Label(tab2, text="Mở link bài viết trên Chrome → bấm Ctrl+U (xem source) → Ctrl+A → Ctrl+C → dán vào ô dưới → bấm PHÂN TÍCH",
              style="Muted.TLabel").pack(anchor="w", padx=10, pady=(0, 8))
    hw = tk.Frame(tab2, bg=BG)
    hw.pack(fill="both", expand=True, padx=10)
    htxt = tk.Text(hw, bg=BG3, fg=FG, insertbackground=FG, relief="flat",
                   font=("Consolas", 8), wrap="none", padx=8, pady=6)
    hsb2 = ttk.Scrollbar(hw, orient="vertical", command=htxt.yview)
    htxt.configure(yscrollcommand=hsb2.set)
    htxt.pack(side="left", fill="both", expand=True)
    hsb2.pack(side="right", fill="y")

    hres = ttk.Label(tab2, text="", style="Muted.TLabel", justify="left")
    hres.pack(anchor="w", padx=10, pady=6)

    def parse_pasted():
        html = htxt.get("1.0", "end")
        if len(html) < 300:
            hres.configure(text="Chưa có nội dung HTML (hoặc quá ngắn).", foreground=ERRC)
            return
        ids = extract(html)
        b = build(ids)
        if not ids:
            hres.configure(text="Không tìm thấy ID nào. Trang có thể là login wall — hãy đăng nhập rồi Ctrl+U lại.",
                           foreground=ERRC)
            return
        lines = [f"UID: {b['uid'] or '(không ghép được)'}",
                 f"Page/Owner: {b['owner'] or '-'}   Post: {b['post'] or '-'}   Video: {b['video'] or '-'}"]
        for k, v in ids.items():
            lines.append(f"{k:22s} {', '.join(v[:6])}")
        if b["links"]:
            lines.append("")
            for k, v in b["links"].items():
                lines.append(f"{k}: {v}")
        hres.configure(text="\n".join(lines), foreground=OKC)
        state["rows"] = [{"input": "(dán HTML)", "uid": b["uid"], "status": "OK",
                          "kind": "", "owner": b["owner"], "post": b["post"],
                          "video": b["video"], "ad_archive": b["ad_archive"],
                          "ids": ids, "links": b["links"]}]

    ttk.Button(tab2, text="PHÂN TÍCH", style="Go.TButton",
               command=parse_pasted).pack(fill="x", padx=10, pady=(0, 10))

    # ---------------- TAB 3: help
    tab3 = ttk.Frame(nb)
    nb.add(tab3, text="  HƯỚNG DẪN  ")
    help_txt = tk.Text(tab3, bg=BG2, fg=FG, relief="flat", font=("Segoe UI", 10),
                       padx=18, pady=14, wrap="word")
    help_txt.pack(fill="both", expand=True, padx=10, pady=10)
    help_txt.insert("1.0", HELP_TEXT)
    help_txt.configure(state="disabled")

    # ---------------- queue pump
    done_count = {"n": 0}

    def pump():
        try:
            while True:
                kind, payload = q.get_nowait()
                if kind == "row":
                    r = payload
                    state["rows"].append(r)
                    done_count["n"] += 1
                    tag = "ok" if r.get("post_source") == "link" else (
                        "bad" if not r.get("uid") else (
                            "warn" if r.get("post_source") != "html" else "ok"))
                    # Them ky hieu copy vao o Post ID va Page/Owner de nguoi dung
                    # biet bam duoc. Chi la CHU trong o — ham copy lay so tu
                    # state["rows"] nen ky tu nay khong bao gio dinh vao clipboard
                    # hay file xuat.
                    o_post = f"{r['post']}  {ICON_COPY}" if r.get("post") else "-"
                    o_owner = f"{r['owner']}  {ICON_COPY}" if r.get("owner") else "-"
                    tv.insert("", "end", values=(
                        len(state["rows"]), r.get("input", "")[:150],
                        o_post, r.get("post_conf") or "-",
                        r.get("uid") or "-", o_owner,
                        r.get("kind") or "-", r.get("status", "")), tags=(tag,))
                    tv.see(tv.get_children()[-1])
                    prog["value"] = done_count["n"]
                    ok_n = sum(1 for x in state["rows"] if x.get("uid"))
                    status.configure(text=f"{done_count['n']} link xong · {ok_n} lấy được UID")
                elif kind == "done":
                    state["busy"] = False
                    go.configure(state="normal", text="▶  BẮT ĐẦU LẤY UID")
                    ok_n = sum(1 for x in state["rows"] if x.get("uid"))
                    tot = len(state["rows"])
                    status.configure(text=f"Xong. {ok_n}/{tot} lấy được UID.")
                elif kind == "cookie":
                    ok, msg, detail = payload
                    lbl_cookie.configure(text=f"● {msg}", foreground=OKC if ok else ERRC)
                    if ok:
                        status.configure(text=f"{msg} — dán link rồi bấm BẮT ĐẦU LẤY UID.")
                    else:
                        status.configure(text=f"Cookie lỗi: {msg}")
                        messagebox.showwarning(
                            APP_NAME,
                            f"{msg}\n\n"
                            "Cách xử lý:\n"
                            "1) Lấy lại cookie mới: Chrome → F12 → Network → F5 → "
                            "click request www.facebook.com → Request Headers → copy dòng cookie.\n"
                            "2) Nếu vẫn lỗi: mạng/IP của bạn đang bị Facebook chặn → "
                            "dùng tab DÁN HTML (Ctrl+U → Ctrl+A → Ctrl+C) là chắc ăn nhất.\n"
                            "3) Hoặc nhập proxy VPS vào ô Proxy.\n\n"
                            f"Chi tiết kỹ thuật:\n{detail[-800:]}")
                elif kind == "capnhat":
                    ban_moi["tt"] = payload
                    nut_capnhat.configure(
                        text=f"Có bản mới {payload['ver']} — Cập nhật", state="normal")
                    status.configure(
                        text=f"Có bản mới {payload['ver']} (đang dùng {APP_VER}). "
                             "Bấm nút góc trên bên phải để cập nhật.")
                elif kind == "capnhat_thucong":
                    if payload:
                        ban_moi["tt"] = payload
                        nut_capnhat.configure(
                            text=f"Có bản mới {payload['ver']} — Cập nhật",
                            state="normal")
                        status.configure(
                            text=f"Có bản mới {payload['ver']} "
                                 f"(đang dùng {APP_VER}). Bấm nút để cập nhật.")
                    else:
                        nut_capnhat.configure(
                            state="normal", text="Kiểm tra cập nhật")
                        status.configure(
                            text=f"Đang dùng bản mới nhất ({APP_VER}).")
                        messagebox.showinfo(
                            APP_NAME,
                            f"Bạn đang dùng bản mới nhất ({APP_VER}).\n\n"
                            "Nếu vừa có bản mới mà chưa thấy, có thể do mạng hoặc "
                            f"GitHub tạm thời không trả lời.\nXem thủ công tại:\n"
                            f"{TRANG_RELEASE}")
                elif kind == "tai":
                    nut_capnhat.configure(text=f"Đang tải... {payload}%")
                elif kind == "tai_xong":
                    nut_capnhat.configure(text="Đang cài...")
                    try:
                        thay_file_va_chay_lai(payload)
                        # os._exit chu KHONG root.destroy(): khi thoat binh thuong,
                        # bootloader cua PyInstaller di don thu muc _MEI... , khong
                        # xoa duoc thi bat len hop "Failed to remove temporary
                        # directory" VA DUNG O DO — app khong thoat han, file .exe
                        # con bi khoa, ban cap nhat ket vinh vien (do that 21/12).
                        # Thoat thang thi khong co buoc don dep nao de hong.
                        root.update_idletasks()
                        os._exit(0)
                    except Exception as e:
                        nut_capnhat.configure(state="normal", text="Cập nhật")
                        messagebox.showerror(APP_NAME, f"Không cài được: {e}")
                elif kind == "tai_loi":
                    nut_capnhat.configure(state="normal", text="Thử cập nhật lại")
                    messagebox.showerror(
                        APP_NAME,
                        f"Tải bản mới thất bại.\n\n{payload}\n\n"
                        f"Bạn có thể tải tay ở:\n{TRANG_RELEASE}")
        except _queue.Empty:
            pass
        root.after(120, pump)

    # ---------------- tu cap nhat
    def kiem_lai_thu_cong():
        """Nguoi dung tu bam 'Kiem tra cap nhat'."""
        nut_capnhat.configure(state="disabled", text="Đang kiểm tra...")

        def viec():
            q.put(("capnhat_thucong", kiem_ban_moi()))

        threading.Thread(target=viec, daemon=True).start()

    def chay_cap_nhat():
        tt = ban_moi.get("tt")
        if not tt:
            kiem_lai_thu_cong()
            return
        if not getattr(sys, "frozen", False):
            webbrowser.open(TRANG_RELEASE)
            return
        if not messagebox.askyesno(
                APP_NAME,
                f"Có bản mới {tt['ver']} (bạn đang dùng {APP_VER}).\n\n"
                "Tải về và cập nhật ngay? App sẽ tự tắt rồi mở lại.\n"
                "Kết quả đang hiện trên bảng sẽ mất — xuất Excel trước nếu cần."):
            return
        nut_capnhat.configure(state="disabled", text="Đang tải...")

        def viec():
            try:
                def tien_do(da, tong):
                    if tong:
                        q.put(("tai", int(da * 100 / tong)))
                f = tai_ban_moi(tt["url_exe"], tt.get("url_sha", ""), tien_do)
                q.put(("tai_xong", f))
            except Exception as e:
                q.put(("tai_loi", f"{type(e).__name__}: {e}"))

        threading.Thread(target=viec, daemon=True).start()

    nut_capnhat.configure(command=chay_cap_nhat)

    def _hoi_ban_moi():
        tt = kiem_ban_moi()
        if tt:
            q.put(("capnhat", tt))

    threading.Thread(target=_hoi_ban_moi, daemon=True).start()

    pump()
    root.mainloop()


HELP_TEXT = """HƯỚNG DẪN DÙNG Get UID _ TREND
────────────────────────────────────────

⚠️ ĐỌC CÁI NÀY TRƯỚC — PHÂN BIỆT 2 LOẠI ID
   • Post ID  : 7788990011223344                     ← CHỈ có số
   • UID      : 100064123456789_7788990011223344     ← số trang + "_" + Post ID

   → Dán vào TRÌNH ADS / AD LIBRARY: dùng POST ID thuần (cột "Post ID").
   → Dùng cho tool/API khác: dùng UID đầy đủ (cột "UID").
   → Đừng dán UID có dấu "_" vào trình ads, nó sẽ không ra bài.

⚠️ VỚI LINK REEL: SỐ TRÊN LINK KHÔNG PHẢI POST ID
   Ví dụ thật:
       Link    : facebook.com/reel/9900112233445566   ← số này là ID VIDEO
       Post ID : 7788990011223344                     ← số này mới dán được

   Hai số khác hẳn nhau. Muốn ra đúng số thứ hai thì phải có COOKIE (mục 2),
   hoặc dùng tab DÁN HTML (mục 5). Không có cả hai thì app chỉ trả lại đúng
   con số nằm trong link bạn vừa dán — dán vào trình quảng cáo sẽ không ra bài.

   Cột "Độ tin cậy" cho biết nên tin tới đâu:
     Chắc chắn (lấy từ link)  → link có sẵn đúng Post ID, dán được luôn
     Cao (bóc từ trang)       → đọc được từ dữ liệu Facebook trả về
     Trung bình               → CHƯA CHẮC. Mở "Xem chi tiết" lấy ID khác thử
     Thấp                     → không xác định được


1) CÓ COOKIE VÀ KHÔNG CÓ COOKIE — KHÁC NHAU THẾ NÀO

   ▸ KHÔNG NHẬP COOKIE
       • Post ID của link REEL   → SAI. Chỉ là con số nằm trong link bạn dán.
       • Post ID của bài thường  → thường đúng (link đã chứa sẵn số đúng).
       • UID đầy đủ              → KHÔNG có. Cột UID chỉ hiện số trần,
                                   không có dấu "_", không dùng cho tool được.
       • Page/Owner              → trống.
       • Ad Archive ID           → không có.
       • Trạng thái              → "Bị chặn (login wall) → cần cookie".
       • Quét hàng loạt          → chạy được, nhưng kết quả không dùng được.

   ▸ CÓ NHẬP COOKIE
       • Post ID của link REEL   → ĐÚNG, lấy được số thật của bài.
       • Post ID của bài thường  → đúng.
       • UID đầy đủ              → có, dạng {số trang}_{số bài}.
       • Page/Owner              → có.
       • Ad Archive ID           → có, nếu bài đó đang chạy quảng cáo.
       • Trạng thái              → "OK".
       • Quét hàng loạt          → chạy được và dùng thật được.

   VÌ SAO KHÔNG COOKIE LẠI KHÔNG RA:
   Facebook không cho người chưa đăng nhập xem nội dung bài. App thử 6 địa chỉ
   khác nhau (www, m, mbasic, video.php, watch, plugin) nhưng cả 6 đều bị đá về
   trang đăng nhập, nên không đọc được ID nào. Cuối cùng app đành lấy con số
   nằm sẵn trong link của bạn và báo rõ "Bị chặn (login wall)".

   Nói ngắn gọn: KHÔNG cookie thì app không tra được gì mới, nó chỉ chép lại
   con số bạn vừa đưa cho nó.

   → Cần UID đầy đủ hoặc làm việc với link REEL: BẮT BUỘC có cookie
     (hoặc dùng tab DÁN HTML).
   → Chỉ cần Post ID của bài thường (link có /posts/ hoặc story_fbid=):
     không cookie vẫn dùng được.


2) LẤY COOKIE ĐÚNG CÁCH (làm đúng 8 bước)
   1. Mở trình duyệt Chrome (hoặc Edge, Cốc Cốc).
   2. Vào facebook.com và ĐĂNG NHẬP bằng tài khoản của bạn.
   3. Bấm phím F12 → cửa sổ công cụ hiện ra bên phải (hoặc bên dưới).
   4. Bấm sang tab "Network" ở hàng trên cùng của cửa sổ đó.
   5. Bấm F5 để tải lại trang. Danh sách request sẽ chạy ra.
   6. Bấm vào dòng ĐẦU TIÊN trong danh sách (thường tên là "www.facebook.com").
   7. Panel bên phải → tab "Headers" → kéo xuống mục "Request Headers"
      → tìm dòng bắt đầu bằng   cookie:
   8. Bôi đen TOÀN BỘ giá trị dòng đó (rất dài, hàng nghìn ký tự) → Ctrl+C
      → dán vào ô "Cookie" trong app → bấm KIỂM TRA COOKIE.

   CHUỖI ĐÚNG trông như thế này (phải có c_user và xs):
       c_user=100012345678901; xs=AbCd12%3A3%3A1; datr=XyZ...; fr=...; sb=...

   DẤU HIỆU DÁN NHẦM CHỖ:
   • Chỉ có vài dòng rời rạc, mỗi dòng một tên
        → bạn đang copy ở mục "Cookies", phải copy ở "Network → Request Headers"
   • Không thấy c_user ở đâu cả
        → đang copy "Response Headers", đổi sang "Request Headers"
   • Chuỗi ngắn, chỉ vài chục ký tự
        → copy thiếu, kéo hết dòng rồi copy lại
   • Copy kèm cả chữ "cookie:" ở đầu
        → không sao, app tự cắt bỏ giúp bạn
   • Lấy từ tab trang khác (Shopee, Zalo...)
        → phải lấy đúng ở tab facebook.com

   Cookie được lưu lại trong máy bạn nếu tích "Lưu cookie", lần sau mở app
   không phải dán lại. Muốn xoá thì bỏ tích rồi bấm LƯU CẤU HÌNH.


3) BẤM KIỂM TRA COOKIE MÀ BÁO LỖI — ĐỌC ĐÚNG DÒNG RỒI LÀM THEO
   App luôn trả về đúng một trong các câu dưới đây.

   ✔ "Cookie sống (c_user=1000…901)"
     → Xong, dán link và chạy được rồi.

   ✖ "Thiếu c_user — chuỗi cookie dán chưa đúng"
     → Chuỗi bạn dán không chứa c_user. Làm lại mục 2, chú ý bước 7.
       App không gọi mạng ở trường hợp này nên báo ngay lập tức.

   ✖ "c_user không hợp lệ — dán nhầm thứ khác rồi"
     → Có chữ c_user nhưng giá trị không phải số. Copy lại từ đầu.

   ✖ "Bị đá về trang đăng nhập — cookie hết hạn HOẶC IP mạng của bạn bị
      Facebook chặn"
     → Hai khả năng, app không phân biệt được, thử lần lượt:
       1. Vào lại facebook.com xem còn đăng nhập không. Nếu bị đăng xuất thì
          đăng nhập lại rồi lấy cookie mới theo mục 2.
       2. Cookie còn tốt mà vẫn báo lỗi → mạng của bạn bị chặn:
          tắt VPN nếu đang bật, hoặc đổi sang 4G/wifi khác rồi thử lại.
       3. Vẫn không được → dùng tab DÁN HTML (mục 5), cách đó luôn chạy.

   ✖ "Tài khoản đang bị checkpoint — vào Facebook xác minh rồi thử lại"
     → Facebook đang khoá tạm tài khoản. Mở facebook.com, làm theo hướng dẫn
       xác minh của họ. Xong rồi lấy lại cookie mới.

   ✖ "Không kết nối được Facebook (mạng lỗi hoặc proxy sai)"
     → Máy không ra được internet, hoặc ô Proxy điền sai. Thử xoá trống ô
       Proxy rồi kiểm tra lại.

   ✖ "Lỗi khi kiểm tra: ..."
     → Lỗi ngoài dự tính. Bấm kiểm tra lại một lần nữa; vẫn vậy thì chụp màn
       hình báo lại.

   LƯU Ý: cookie có hạn dùng. Đổi mật khẩu Facebook, bấm "đăng xuất khỏi mọi
   thiết bị", hoặc để lâu không dùng đều làm cookie hết hạn. Lúc đó lấy lại
   theo mục 2 là chạy tiếp.


4) LẤY UID / POST ID (tab đầu tiên)
   - Dán link vào ô bên trái, mỗi dòng 1 link. Dán bao nhiêu cũng được.
   - Nhập cookie (mục 2), bấm KIỂM TRA COOKIE cho chắc.
   - Bấm BẮT ĐẦU LẤY UID. Kết quả hiện ở bảng dưới.
   - Màu từng dòng: xanh = tin được, vàng = nên kiểm lại, đỏ = không ra ID.

   CHÉP NHANH POST ID — 3 cách, chọn cách nào cũng được:
   - Ô nào có ký hiệu ⧉ ở cuối là bấm vào chép được ngay: cột "Post ID (dán vào
     trình ads)" và cột "Page/Owner". Bấm bất cứ đâu trong ô, không cần trúng ký
     hiệu. Dòng đó nháy xanh kèm chữ "✓ ĐÃ CHÉP", và dòng trạng thái phía dưới
     báo đã chép số nào. Ký hiệu ⧉ KHÔNG bị chép theo.
   - Page/Owner ID dùng để xem **mọi quảng cáo của một trang** trong Ad Library.
   - Chọn dòng rồi bấm nút "Copy Post ID dòng chọn" ở thanh dưới.
   - Nút "Copy tất cả Post ID" → chép cả cột, dán một lượt vào trình ads.

   - Chuột phải vào 1 dòng:
       📋 Copy Post ID (dán vào trình ads)
       📋 Copy ID khác  (thử khi ID chính sai)
       📋 Copy UID đầy đủ
       🔗 Mở Ad Library
       🔍 Xem chi tiết  (có danh sách ID khác nếu ID chính sai)
   - Bấm ĐÚP vào dòng cũng mở "Xem chi tiết" (trừ cột Post ID — ở đó bấm là chép).
   - Xuất Excel hoặc CSV: có sẵn cột Post ID, Độ tin cậy và ID khác.


5) TAB DÁN HTML — CÁCH CHẮC ĂN NHẤT, KHÔNG BAO GIỜ BỊ CHẶN
   Dùng khi cookie hỏng, mạng bị chặn, hoặc chỉ cần vài link mà muốn chắc chắn.

   1. Mở link bài viết trên Chrome (trình duyệt đang đăng nhập Facebook).
   2. Bấm Ctrl+U  (hiện mã nguồn trang).
   3. Ctrl+A rồi Ctrl+C  (copy hết).
   4. Sang tab "DÁN HTML" trong app → Ctrl+V → bấm PHÂN TÍCH.

   Cách này app KHÔNG gửi request nào ra ngoài — nó chỉ đọc đoạn chữ bạn vừa
   dán, nên Facebook không có gì để chặn. Đổi lại phải làm thủ công từng link.


6) CẤU HÌNH KHUYẾN NGHỊ
   Hai ô "Luồng" và "Delay" quyết định app chạy nhanh hay chậm. Chạy càng nhanh
   càng dễ bị Facebook hạn chế tạm thời.

   ▸ Quét 1 - 20 link       → Luồng 3,  Delay 0.8   (mặc định, để nguyên)
   ▸ Quét 20 - 100 link     → Luồng 2,  Delay 1.5   (chậm hơn nhưng ít lỗi)
   ▸ Quét trên 100 link     → Luồng 2,  Delay 2-3   (nên chia nhiều đợt)
   ▸ Đang bị báo chặn       → Luồng 1,  Delay 3     (hoặc dùng tab DÁN HTML)
   ▸ Có dùng ô Proxy        → Luồng 2,  Delay 2     (IP proxy dễ bị chặn hơn)

   • Luồng = số link chạy cùng lúc (đặt được 1 đến 10).
   • Delay = nghỉ bao nhiêu giây giữa hai link (đặt được 0 đến 10).
   • Để Luồng 10 và Delay 0 thì chạy rất nhanh nhưng thường bị chặn sau
     khoảng 50 link, rồi phải chờ. Chậm mà chắc vẫn nhanh hơn.
   • Bị chặn giữa chừng không mất kết quả đã quét: cứ Xuất Excel phần đã có,
     nghỉ 15-30 phút rồi quét tiếp phần còn lại.

   Ô Proxy (không bắt buộc): http://ip:port  hoặc  http://user:pass@ip:port
   Chỉ nên dùng khi mạng nhà bị chặn. Để trống nếu không cần.


7) KẾT QUẢ GỒM NHỮNG GÌ
   - Post ID   : ID bài viết — DÙNG CÁI NÀY CHO AD LIBRARY.
   - Độ tin cậy: mức tin cậy của Post ID đó.
   - UID       : dạng {page_id}_{post_id} — cho tool/API khác.
   - Page/Owner: ID trang/profile đăng bài.
   - Video ID  : ID video (reel).
   - Ad Archive: ID quảng cáo (chỉ có nếu bài đó đang chạy quảng cáo).


8) MẸO
   - Link /share/... : app tự theo redirect để tìm link gốc, cứ dán thẳng vào.
   - Bài ở chế độ riêng tư hoặc đã xoá: không ai lấy được ID, kể cả có cookie.
   - Dán nhầm link trùng nhau: app tự bỏ link trùng, không quét hai lần.
   - Post ID lấy xong nên thử dán 1 cái vào trình ads trước khi dùng cả loạt.
"""


# --------------------------------------------------------------------------
def hide_console():
    """An cua so console den khi chay exe tren Windows.

    Tu ban 1.2 exe build bang --windowed nen vốn da khong co console.
    Giu ham nay cho truong hop chay thang `python hguid.py` tu cmd.
    """
    if os.name != "nt":
        return
    try:
        import ctypes
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 0)
    except Exception:
        pass


def attach_console():
    """Gan vao console cua cmd da goi minh, de che do CLI con in ra duoc.

    Exe --windowed khong co console rieng -> `print()` khong hien o dau ca.
    AttachConsole(-1) muon console cua tien trinh cha (cua so cmd/PowerShell
    nguoi dung dang go lenh). Khong co cha nao co console (vd double-click
    kem tham so) thi bo qua, _fix_stdio() se chuyen sang devnull.
    """
    if os.name != "nt":
        return
    # Chi muon console khi THAT SU khong co dau ra. Con stdout (nguoi dung
    # chay `... --json > ket-qua.json` hoac qua pipe) ma van ghi de bang
    # CONOUT$ la day ket qua ra man hinh, file nhan duoc rong.
    if getattr(sys, "stdout", None) is not None:
        return
    try:
        import ctypes
        if ctypes.windll.kernel32.AttachConsole(-1):
            for ten in ("stdout", "stderr"):
                if getattr(sys, ten, None) is not None:
                    continue
                try:
                    setattr(sys, ten, open("CONOUT$", "w", encoding="utf-8",
                                           errors="replace", buffering=1))
                except Exception:
                    pass
    except Exception:
        pass


def _excepthook(tp, val, tb):
    import traceback
    msg = "".join(traceback.format_exception(tp, val, tb))
    # Exe --windowed khong co console -> ghi ra file, neu khong thi mat traceback.
    duong_log = ""
    try:
        import datetime
        duong_log = os.path.join(config_dir(), "error.log")
        with open(duong_log, "a", encoding="utf-8") as f:
            f.write(f"\n===== {datetime.datetime.now():%Y-%m-%d %H:%M:%S} "
                    f"| {APP_NAME} {APP_VER} =====\n{msg}")
    except Exception:
        duong_log = ""
    try:
        import tkinter as tk
        from tkinter import messagebox
        r = tk.Tk()
        r.withdraw()
        them = f"\n\nChi tiết đã ghi vào:\n{duong_log}" if duong_log else ""
        messagebox.showerror(f"{APP_NAME} - Lỗi",
                             "Có lỗi xảy ra:\n\n" + msg[-1500:] + them)
        r.destroy()
    except Exception:
        pass


def _fix_stdio():
    """Windows console mac dinh la cp1252 -> in tieng Viet se crash.

    Exe --windowed co sys.stdout/stderr = None; `print()` luc do ne'm
    AttributeError o giua chung. Doi sang devnull de moi loi print im lang
    thay vi lam chet app.
    """
    for ten in ("stdout", "stderr"):
        s = getattr(sys, ten, None)
        if s is None:
            try:
                setattr(sys, ten, open(os.devnull, "w", encoding="utf-8"))
            except Exception:
                pass
            continue
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main():
    if len(sys.argv) > 1:
        attach_console()          # phai goi TRUOC _fix_stdio
    _fix_stdio()
    sys.excepthook = _excepthook
    if len(sys.argv) > 1:
        return cli(sys.argv[1:])
    hide_console()
    try:
        run_gui()
    except Exception as e:
        print(f"GUI loi: {e}", file=sys.stderr)
        print("Thu: python hguid.py --cli <link>", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
