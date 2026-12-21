# 05 — TEST & NGHIỆM THU

> Chạy **trước khi sửa** (để biết đang đúng) và **sau khi sửa** (để biết không hỏng).
> Toàn bộ test dưới đây chạy **offline**, không cần mạng, không cần cookie.

---

## 1. Test nhanh (30 giây)

```bash
python -m py_compile hguid.py        # phải im lặng, không lỗi
python hguid.py --html test/fixture1.html --json
```

Kết quả đúng phải có:

```json
{
  "ok": true,
  "post": "998877665544",
  "post_conf": "Cao (bóc từ trang)",
  "uid": "100064123456789_998877665544",
  "owner": "100064123456789",
  "video": "778899001122"
}
```

---

## 2. Test `extract()` — bóc ID từ HTML

```bash
python - <<'EOF'
import hguid as h
html = open("test/fixture1.html", encoding="utf-8", errors="ignore").read()
ids = h.extract(html)
print(ids)
assert "post_id" in ids, "FAIL: không bóc được post_id"
assert "owning_profile_id" in ids, "FAIL: không bóc được owner"
print("PASS extract")
EOF
```

---

## 3. Test `build()` — chọn Post ID (QUAN TRỌNG NHẤT)

Đây là 4 case hồi quy. **Sửa `build()` xong phải chạy lại hết.**

```bash
python - <<'EOF'
import hguid as h

# CASE 1 — Reel: HTML có ID bài KHÁC số trên link -> phải chọn ID bài đó
#
# ⚠️ Case này ĐÃ ĐỔI 21/12/2025. Bản cũ khẳng định reel thì Post ID = số trên link
# và chờ `post_source == "link"`. Đo trên 2 link THẬT của chủ (có cookie) cho thấy
# giả định đó SAI: Facebook nhét cả video id lẫn post id that vào cùng khoá
# `post_id`, và số dán được vào trình quảng cáo là số KHÁC số trên link.
#   /reel/9900112233445566 -> post_id = [9900112233445566, 7788990011223344, ...]
#   /reel/9911223344556677 -> post_id = [7766554433221100, 9911223344556677, ...]
# (7788990011223344 / 7766554433221100 mới là số ra bài — chủ xác nhận.)
ids = {
    "video_id": ["9911223344556677", "9999999999999999"],
    "post_id":  ["9911223344556677", "8888888888888888"],
    "owning_profile_id": ["100064123456789"],
    "story_fbid": ["9911223344556677"],
}
b = h.build(ids, "reel", "9911223344556677")
assert b["post"] == "8888888888888888", ("FAIL: van lay so tren link cua reel", b)
assert b["post_source"] == "html", b
assert b["post_conf"] == "Cao (bóc từ trang)", b
assert b["uid"] == "100064123456789_8888888888888888", b

# CASE 1b — Reel mà trang KHÔNG có ID bài nào khác -> đành dùng số trên link,
# nhưng không được hứa "Chắc chắn".
b = h.build({"video_id": ["9911223344556677"],
             "post_id":  ["9911223344556677"]}, "reel", "9911223344556677")
assert b["post"] == "9911223344556677", b
assert "Trung bình" in b["post_conf"], b

# CASE 2 — Link post, HTML không có gì → fallback lấy ID trên link
b = h.build({}, "post", "7766554433221100")
assert b["post"] == "7766554433221100", b
assert b["post_source"] == "link", b

# CASE 3 — Chỉ có post_id trong HTML (không có ID trên link)
b = h.build({"post_id": ["7766554433221100"],
             "owning_profile_id": ["1000123"]}, None, None)
assert b["post"] == "7766554433221100", b
assert b["post_source"] == "html", b
assert b["post_conf"] == "Cao (bóc từ trang)", b
assert b["uid"] == "1000123_7766554433221100", b

# CASE 4 — UID và Post ID PHẢI khác nhau (chống gộp nhầm)
assert b["uid"] != b["post"], "FAIL: UID bị gộp thành Post ID"
assert "_" in b["uid"] and "_" not in b["post"]

# CASE 5 — Reel mà số trên link KHÁC Post ID thật (ca thật 21/12/2025)
# Link /reel/9900112233445566 nhưng ID dán được vào trình quảng cáo là 7788990011223344.
# Trước khi sửa: +130 đẩy reel_id lên 218 > top_level_post_id 100 -> trả SỐ SAI
# kèm nhãn "Chắc chắn" -> người dùng dán vào Ad Library không ra bài.
b = h.build({
    "top_level_post_id": ["7788990011223344"],
    "post_id":           ["7788990011223344"],
    "video_id":          ["9900112233445566"],
    "reel_id":           ["9900112233445566"],
    "owning_profile_id": ["100064123456789"],
}, "reel", "9900112233445566")
assert b["post"] == "7788990011223344", ("FAIL: lay nham ID video tren link", b)
assert b["post_key"] == "top_level_post_id", b
assert b["post_source"] == "html", b
assert b["uid"] == "100064123456789_7788990011223344", b

# CASE 6 — Reel không bóc được ID bài nào (login wall) -> buộc dùng ID trên link,
# nhưng KHÔNG được hứa "Chắc chắn" vì đó là Video ID.
b = h.build({}, "reel", "9900112233445566")
assert b["post"] == "9900112233445566", b
assert "Trung bình" in b["post_conf"], ("FAIL: hua chac chan voi ID video", b["post_conf"])
assert b["post_source"] == "video", b

# CASE 7 — Link permalink: +130 PHẢI còn tác dụng (chống bài gợi ý lẫn trong HTML)
b = h.build({
    "story_fbid": ["7766554433221100"],
    "post_id":    ["7777777777777777"],   # bài gợi ý lẫn vào
    "owning_profile_id": ["100064123456789"],
}, "post", "7766554433221100")
assert b["post"] == "7766554433221100", ("FAIL: bai goi y thang mat", b)
assert b["post_conf"] == "Chắc chắn (lấy từ link)", b

# CASE 8 — Ca THẬT thứ hai (đo 21/12/2025, có cookie). Khác case 5 ở chỗ ID đúng
# nằm ở vị trí ĐẦU còn số trên link ở vị trí sau — cùng một khoá `post_id`.
b = h.build({
    "post_id":    ["7766554433221100", "9911223344556677", "122100000000000001"],
    "video_id":   ["9911223344556677", "4433221100998877"],
    "profile_id": ["100012345678901"],
    "delegate_page_id": ["100099887766554"],
}, "reel", "9911223344556677")
assert b["post"] == "7766554433221100", ("FAIL: lay nham video id", b)
assert b["post_source"] == "html", b

# CASE 9 — Cùng dữ liệu nhưng ID đúng ở vị trí THỨ HAI (ca thật thứ nhất).
b = h.build({
    "post_id":    ["9900112233445566", "7788990011223344", "5544332211009988"],
    "video_id":   ["9900112233445566", "6655443322110099"],
    "profile_id": ["100012345678901"],
}, "reel", "9900112233445566")
assert b["post"] == "7788990011223344", ("FAIL: lay nham video id", b)

print("PASS build — 10/10 case")
EOF
```

### Nếu fail thì sửa ở đâu?

| Case fail | Sửa ở |
|---|---|
| 1 | `OID_BONUS` (phải là 130) hoặc `POST_KEY_SCORE` |
| 2 | nhánh fallback `if not post and oid ...` trong `build()` |
| 3 | `rank_post_ids()` / `POST_KEY_SCORE` |
| 4 | chỗ ghép `uid = f"{owner}_{post}"` |

---

## 4. Test `cookie_ok()` — không gọi mạng

```bash
python - <<'EOF'
import hguid as h
s = h.make_session(None)

# Không có cookie
ok, msg, detail = h.cookie_ok(s, "")
assert ok is False and "c_user" in msg, (ok, msg)

# c_user không phải số
ok, msg, detail = h.cookie_ok(s, "c_user=abc")
assert ok is False and "không hợp lệ" in msg, (ok, msg)

# Tách chuỗi đúng
p = h.cookie_parts("cookie: c_user=100012345678901; xs=abc; datr=zz")
assert p["c_user"] == "100012345678901", p

# Mask không lộ cookie
assert h.mask("100012345678901") == "1000…901"

print("PASS cookie — 4/4")
EOF
```

> **Test này không cần mạng.** Nếu nó treo → bạn đã gọi `requests` ở nhánh
> `if not cu` (sai — phải return sớm).

---

## 5. Test xuất file

```bash
python - <<'EOF'
import hguid as h
rows = [{"input": "https://fb.com/reel/9911223344556677",
         "post": "9911223344556677",
         "post_conf": "Chắc chắn (lấy từ link)",
         "uid": "100064123456789_9911223344556677",
         "kind": "reel", "owner": "100064123456789",
         "video": "9911223344556677", "ad_archive": "",
         "title": "Test", "fetched_from": "x"}]

h.export_csv(rows, "/tmp/t.csv")
text = open("/tmp/t.csv", encoding="utf-8-sig").read()
assert "Post ID (dán Ad Library)" in text, text
assert "Độ tin cậy" in text, text

try:
    import openpyxl
    h.export_xlsx(rows, "/tmp/t.xlsx")
    ws = openpyxl.load_workbook("/tmp/t.xlsx").active
    assert ws.cell(1, 2).value == "Post ID (dán Ad Library)"
    print("PASS export (xlsx + csv)")
except ImportError:
    print("PASS export (csv) — openpyxl chưa cài, bỏ qua xlsx")
EOF
```

---

## 6. Test giao diện (thủ công, bắt buộc trước khi giao)

Mở `GetUID-TREND.exe` và kiểm tra:

- [ ] Cửa sổ mở lên, không có ô vuông `□` nào (lỗi font emoji)
- [ ] Bảng có đủ 8 cột: `#`, `Link`, `Post ID (dán Ad Library)`, `Độ tin cậy`,
      `UID (page_post)`, `Page/Owner`, `Loại`, `Trạng thái`
- [ ] Tiêu đề cột **không bị cắt chữ**
- [ ] Nút "Copy tất cả Post ID" **hiện đủ chữ**, không bị cắt dòng
- [ ] Bấm "Kiểm tra cookie" khi ô trống → hiện hộp thoại nhắc nhập, **không treo**
- [ ] Bấm "Kiểm tra cookie" với cookie rác → có kết quả trong ≤ 20 giây, **không treo**
- [ ] Chuột phải 1 dòng → menu có 5 mục đúng thứ tự
- [ ] "Xem chi tiết" → hiện khối `DÁN VÀO AD LIBRARY` ở trên cùng
- [ ] Tab "DÁN HTML" → dán `test/fixture1.html` → PHÂN TÍCH → ra UID
- [ ] Tab "HƯỚNG DẪN" → đọc được, có mục phân biệt Post ID / UID
- [ ] Phóng to / thu nhỏ cửa sổ → không vỡ layout (min 1040×660)

---

## 7. Checklist hồi quy (chạy trước khi giao bản mới)

| # | Việc | Kết quả |
|---|---|---|
| 1 | `py_compile` | không lỗi |
| 2 | `extract()` trên fixture | có `post_id`, `owning_profile_id` |
| 3 | `build()` 4 case | pass 4/4 |
| 4 | `cookie_ok()` 4 case | pass 4/4, không gọi mạng ở nhánh lỗi |
| 5 | Xuất CSV | có cột Post ID + Độ tin cậy |
| 6 | Xuất XLSX | mở được, header đúng |
| 7 | Giao diện | checklist mục 6 |
| 8 | Build exe | > 10 MB, chạy được `--html` |
| 9 | Zip | không có `config.json`, không `__pycache__` |
| 10 | Ghi `TASKS.md` | có dòng phiên bản + ngày |

---

## 8. Test với mạng thật (tuỳ chọn, cần cookie)

> Chỉ chạy khi có cookie hợp lệ và IP không bị chặn.

```bash
GetUID-TREND.exe "https://www.facebook.com/reel/9911223344556677" ^
              --cookie "c_user=...; xs=..." --json
```

Kỳ vọng:
- `status` = `OK`
- `post` = `9911223344556677` (trùng ID trên link)
- `post_conf` = `Chắc chắn (lấy từ link)`
- `owner` là số 15-17 chữ số

Nếu `status` = `Bị chặn (login wall)` → **không phải lỗi code**, xem `03-COOKIE-VA-BI-CHAN.md`.

---

## 9. Test dữ liệu mẫu có sẵn

| File | Dùng để test |
|---|---|
| `test/fixture1.html` | Trang bài viết bình thường (có đủ ID) |
| `test/loginwall.html` | Trang đăng nhập (phải báo "Bị chặn") |
| `test/make_fixture.py` | Sinh lại fixture |

```bash
python hguid.py --html test/loginwall.html --json
# Kỳ vọng: "ok": false, "status": "Khong thay ID"
```
