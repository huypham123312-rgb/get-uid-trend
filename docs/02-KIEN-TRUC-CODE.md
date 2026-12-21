# 02 — KIẾN TRÚC CODE

> File duy nhất: `hguid.py` (~1.300 dòng). Không có package con, không có `requirements`
> bắt buộc — chỉ `requests` + `openpyxl` (tuỳ chọn, cho xuất Excel).
>
> Chia 7 khối theo thứ tự trong file. **Đọc đúng khối cần sửa, đừng đọc cả file.**

---

## 1. Bản đồ 7 khối

| Khối | Nội dung | Sửa khi nào |
|---|---|---|
| **0. Config** | `config_dir()`, `cfg_load()`, `cfg_save()`, `CFG_PATH` | Đổi nơi lưu cấu hình |
| **1. Parse link** | `clean_url()`, `parse_link()`, `URL_PATTERNS` | Link Facebook mới không nhận diện được |
| **2. Bóc ID từ HTML** | `extract()`, `walk_json()`, `_json_blobs()`, `decode_feedback()`, `is_login_wall()` | Facebook đổi cấu trúc trang |
| **3. Ghép UID** | `rank_post_ids()`, `confidence_of()`, `build()` | **Chọn sai Post ID** ← hay sửa nhất |
| **4. Tải & xử lý** | `make_session()`, `normalize_cookie()`, `cookie_parts()`, `cookie_ok()`, `candidates()`, `resolve()`, `resolve_batch()` | Cookie lỗi, thêm endpoint |
| **5. Xuất file** | `COLS`, `HEADERS`, `_row()`, `export_csv()`, `export_xlsx()` | Thêm cột vào Excel/CSV |
| **6. CLI** | `cli()` | Thêm tham số dòng lệnh |
| **7. GUI** | `run_gui()`, `HELP_TEXT` | Giao diện, nút bấm, bảng |

---

## 2. Luồng chạy (quan trọng — hiểu cái này là hiểu cả app)

### 2.1. Chế độ GUI

```
Người dùng bấm "BẮT ĐẦU LẤY UID"
   ↓
collect_links()            gom link từ ô text, bỏ trùng, thêm https:// nếu thiếu
   ↓
resolve_batch()            chạy N luồng (mặc định 3)
   ↓ mỗi link gọi:
resolve(url, cookie, proxy)
   ↓
parse_link(url)            → (kind, oid)   vd ("reel", "9911223344556677")
   ↓
candidates(url, kind, oid) → danh sách URL để thử (www, m, mbasic, video.php, plugin...)
   ↓ thử lần lượt từng URL:
   ├─ requests.get()
   ├─ is_login_wall(html)?  → bỏ qua, thử URL kế
   ├─ parse_link(r.url)     → xử lý redirect của /share/...
   ├─ extract(html)         → dict {khoá: [id, ...]}
   └─ build(ids, kind, oid) → {"uid", "post", "post_conf", ...}
   ↓
on_result callback → q.put(("row", r)) → luồng GUI đọc queue → chèn vào bảng
```

### 2.2. Vì sao dùng `queue`?

Tkinter **không thread-safe**. Luồng tải dữ liệu **không được** chạm trực tiếp vào widget.
Mọi kết quả phải đi qua `queue.Queue` rồi được `pump()` (chạy `root.after(120, ...)`) đọc ra.

> **Nếu bạn thêm luồng mới: cũng phải `q.put(...)`, không được gọi `tv.insert()` trực tiếp.**

### 2.3. Chế độ CLI

```
main() → sys.argv > 1 → cli(argv)
                          ├─ --html file.html  → extract() + build()  (offline, không mạng)
                          ├─ links / --file    → resolve_batch()
                          └─ --out x.xlsx/.csv → export_xlsx() / export_csv()
```

---

## 3. Chi tiết từng hàm dễ sửa sai

### `parse_link(url) → (kind, oid)`

`kind` là một trong: `reel`, `video`, `post`, `photo`, `share`.
`oid` là **ID thô trên link** (có thể là shortcode với `/share/`).

**Thứ tự `URL_PATTERNS` quan trọng** — pattern cụ thể phải đứng trước pattern chung,
nếu không `/reel/` sẽ bị bắt nhầm bởi pattern `/videos?/`.

### `extract(html, base_url) → dict`

Chạy **3 tầng**:

1. **Regex** `RE_ID` / `RE_ID_OBJ` — bắt `"key":"123"`, kể cả dạng escape `\"key\":\"123\"`.
2. **Parse JSON thật** — `_json_blobs()` bóc khối `{...}` trong `<script>` rồi `walk_json()`.
3. **Meta tag** — `canonical`, `og:url`, `al:android:url` → `parse_link()` lại.

Cuối cùng: `feedback_id` (base64) → `decode_feedback()` → thêm vào `post_id`.

**Giới hạn:** mỗi khoá tối đa 12 ID (`add_id` cắt bớt). Đừng tăng bừa — bảng sẽ rối.

### `build(ids, kind, oid) → dict`

Đây là **hàm quan trọng nhất**. Nó quyết định "đâu là Post ID".

```
rank_post_ids(ids, oid, kind)   xếp hạng mọi ID ứng viên
      ↓
post = hạng 1
      ↓ nếu không có gì mà link có ID → post = oid (nguồn "link")
      ↓
uid  = owner + "_" + post
conf = confidence_of(post, oid, post_key)
alts = 8 ID còn lại (cho người dùng thử)
```

Chi tiết điểm số: xem `docs/01-ID-FACEBOOK.md` mục 4.

**Khi sửa hàm này, bắt buộc chạy lại 4 test case ở `docs/05-TEST.md` mục 3.**

### `cookie_ok(s, cookie, timeout) → (ok, msg, detail)`

> ⚠️ **Đây là chỗ bản 1.0 bị lỗi** và đã sửa ở 1.1. Đọc kỹ trước khi sửa lại.

Bản 1.0 sai vì:
```python
if "c_user=" in r.text   # SAI: "c_user=" là TÊN cookie, không bao giờ nằm trong HTML
```
→ Lúc nào cũng rơi xuống nhánh "Cookie chết" → người dùng bấm kiểm tra mãi vẫn báo lỗi.

Bản 1.1 đúng:
```
1. Tách c_user từ chuỗi cookie (cookie_parts)
2. Không có c_user / không phải số  → báo lỗi rõ ràng, KHÔNG gọi mạng
3. GET www.facebook.com (rồi m.facebook.com nếu cần)
4. "đã đăng nhập" = (giá trị c_user xuất hiện trong HTML)
                  HOẶC (có 1 trong LOGIN_OK_MARKS)
                  VÀ không bị redirect về /login
5. checkpoint → báo riêng
6. Luôn trả về 3 giá trị, kể cả khi exception (GUI bắt buộc phải có kết quả)
```

**Bẫy:** nếu bạn thêm `return` chỉ 2 giá trị → GUI sẽ `ValueError` khi unpack.
Chữ ký hàm phải luôn là **3 giá trị**.

### `resolve()` — trạng thái

`res["status"]` là chuỗi tiếng Việt hiển thị thẳng cho người dùng:

| Giá trị | Khi nào |
|---|---|
| `OK` | Lấy được UID |
| `Có dữ liệu nhưng thiếu ID` | Có ID nhưng không ghép được UID |
| `Bị chặn (login wall) → cần cookie` | Gặp login wall |
| `Trang mở nhưng không thấy ID` | HTML không có ID nào |
| `HTTP 403` / `HTTP 404` | Lỗi HTTP |
| `Đã dừng` | Người dùng bấm dừng |

---

## 4. Giao diện (khối 7)

```
┌──────────────────────────────────────────────────────────────┐
│ ⚡ Get UID _ TREND v1.1                          ● trạng thái cookie│
├──────────────────────────────────────────────────────────────┤
│ [ LẤY UID ] [ DÁN HTML ] [ HƯỚNG DẪN ]                        │
│ ┌─────────────────────────┐ ┌────────────────────────┐       │
│ │ DAN LINK VÀO ĐÂY        │ │ CẤU HÌNH               │       │
│ │ (ô text nhiều dòng)     │ │ Cookie [••••] [Kiểm tra]│       │
│ │                         │ │ Proxy  [           ]   │       │
│ │                         │ │ Luồng [3] Delay [0.8]  │       │
│ └─────────────────────────┘ └────────────────────────┘       │
│ [ ▶ BẮT ĐẦU LẤY UID ]                                         │
│ [████████ tiến trình ████████]                                │
│ Sẵn sàng.                                                     │
│ ┌──────────────────────────────────────────────────────────┐ │
│ │ # │ Link │ Post ID │ Độ tin cậy │ UID │ Page │ Loại │ TT │ │
│ └──────────────────────────────────────────────────────────┘ │
│ [Xuất Excel][Xuất CSV][Copy tất cả Post ID][Copy tất cả UID]  │
└──────────────────────────────────────────────────────────────┘
```

### Thành phần & biến

| Tên | Loại | Ghi chú |
|---|---|---|
| `tv` | `ttk.Treeview` | Bảng kết quả. Cột: `n, link, post, conf, uid, owner, kind, status` |
| `state["rows"]` | `list[dict]` | Dữ liệu gốc — **xuất Excel lấy từ đây, không lấy từ `tv`** |
| `state["busy"]` | `bool` | Chặn bấm đúp |
| `state["stop"]` | `threading.Event` | Cờ dừng |
| `q` | `queue.Queue` | Kênh luồng → GUI |
| `lbl_cookie` | `ttk.Label` | Chấm tròn trạng thái cookie |

### Quy ước màu (`tv.tag_configure`)

| Tag | Màu | Điều kiện |
|---|---|---|
| `ok` | xanh lá | Post ID lấy từ link HOẶC từ `post_id` |
| `warn` | vàng | Độ tin cậy trung bình |
| `bad` | đỏ | Không có UID |

### Quy tắc giao diện bất thành văn

- **Không dùng emoji trong text nút** — trên Windows/wine hiện thành ô vuông `□□`.
  (Đã bị một lần ở v1.1, đừng lặp lại.)
- Nút style `Go.TButton` chỉ dùng cho **1 nút hành động chính**. Dùng nhiều nút
  cùng style trong 1 hàng → bị cắt chữ.
- Mọi thao tác mạng phải chạy trong `threading.Thread`, **không** chạy trên luồng GUI.

---

## 5. Cấu hình được lưu

`%APPDATA%\HGUidTool\config.json` (Windows) / `~/.hguid/config.json` (khác):

```json
{
  "cookie": "c_user=...; xs=...",
  "proxy": "",
  "threads": 3,
  "delay": 0.8,
  "save_cookie": true,
  "last_links": "https://..."
}
```

> Cookie nằm **plaintext** trong file này. Nếu muốn nâng cấp bảo mật, có thể mã hoá
> bằng `win32crypt` — nhưng phải giữ khả năng chạy khi không cài thêm gì.

---

## 6. Những chỗ KHÔNG được đụng vào (nếu không có lý do chính đáng)

| Chỗ | Vì sao |
|---|---|
| `URL_PATTERNS` thứ tự | Đổi thứ tự → parse sai loại link |
| `_json_blobs()` | Đã xử lý escape/chuỗi lồng; sửa dễ hỏng |
| `OID_BONUS = 130` | Điểm này quyết định ID từ link thắng; **giảm xuống sẽ chọn nhầm bài gợi ý**. Từ 21/12/2025 nó chỉ cộng khi khoá thuộc `POST_KEYS` (hoặc trang không có khoá bài nào) — đừng gỡ điều kiện đó, xem `01-ID-FACEBOOK.md` mục 4.2b |
| `POST_KEYS` | Danh sách khoá mang ID **bài viết** thật. `reel_id`/`video_id`/`media_id`/`fbid` cố ý KHÔNG nằm trong đây — chúng là ID nội dung, dán vào Ad Library không ra bài |
| `pump()` + `q` | Đổi sang gọi trực tiếp widget = crash Tkinter |
| ~~`console=True` trong `.spec`~~ | **Hết áp dụng từ 1.2** — nay là `console=False` (chủ yêu cầu bỏ cửa sổ cmd đen). Traceback đi vào `error.log` + hộp thoại; CLI sống nhờ `attach_console()`. Xem `04-BUILD.md` |
| `attach_console()` gọi trước `_fix_stdio()` | Đảo thứ tự là chế độ CLI mất sạch output mà không báo lỗi gì |
