# 03 — COOKIE & CHẨN ĐOÁN BỊ CHẶN

> Đây là phần gây khó chịu nhất cho người dùng. Đọc hết trước khi sửa code liên quan.

---

## 1. Vì sao cần cookie

Facebook chặn **khách vãng lai** rất gắt:

- Không cookie → Facebook trả về **trang đăng nhập** thay vì nội dung bài viết.
- Trang đăng nhập **không có** `post_id` → app báo "Bị chặn (login wall)".
- Đặc biệt đúng với **IP datacenter** (VPS, server, cloud) — Facebook chặn sạch.

**Cookie = chứng minh "tôi là người dùng đã đăng nhập".** Có cookie thì tỉ lệ thành công
cao hơn rất nhiều.

---

## 2. Lấy cookie đúng cách (7 bước)

1. Mở **Chrome**, đăng nhập `facebook.com` bằng tài khoản của bạn.
2. Bấm **F12**.
3. Chuyển sang tab **Network**.
4. Bấm **F5** để tải lại trang.
5. Bấm vào request đầu tiên (thường tên `www.facebook.com`).
6. Panel bên phải → **Headers** → kéo xuống **Request Headers** → tìm dòng **`cookie:`**
7. Copy **TOÀN BỘ** giá trị (rất dài, hàng nghìn ký tự).

### Chuỗi cookie hợp lệ trông như thế này

```
c_user=100012345678901; xs=AbCd12%3A3%3A1; datr=XyZ...; fr=...; sb=...; ...
```

### Dấu hiệu bạn copy SAI

| Sai thế nào | Nhìn ra sao | Sửa |
|---|---|---|
| Copy từ **Cookies** trong DevTools | Chỉ có từng dòng rời rạc | Copy ở **Network → Request Headers** |
| Copy **Response Headers** | Không có `c_user` | Đổi sang **Request** Headers |
| Copy thiếu | Không có `c_user` | Copy lại, kéo hết |
| Copy kèm chữ `cookie:` | App vẫn tự cắt được | Không sao |
| Copy từ tab khác (Zalo, Shopee) | Không có `c_user` | Đúng trang facebook.com |

---

## 3. Các thông báo lỗi của nút "Kiểm tra cookie" và cách xử lý

App trả về **đúng 1 trong các trạng thái dưới đây**. Đọc đúng dòng, đừng đoán.

| Thông báo | Nghĩa | Người dùng nên làm gì |
|---|---|---|
| `Cookie sống (c_user=1000…901)` | OK | Dán link và chạy |
| `Thiếu c_user — chuỗi cookie dán chưa đúng` | Chuỗi không có `c_user=` | Làm lại mục 2 |
| `c_user không hợp lệ — dán nhầm thứ khác rồi` | `c_user` không phải số | Copy lại |
| `Bị đá về trang đăng nhập — cookie hết hạn HOẶC IP mạng của bạn bị Facebook chặn` | FB từ chối | Đăng nhập lại FB lấy cookie mới; nếu vẫn lỗi → đổi mạng/proxy, hoặc dùng tab DÁN HTML |
| `Tài khoản đang bị checkpoint — vào Facebook xác minh rồi thử lại` | Tài khoản bị FB khoá tạm | Mở FB, làm theo hướng dẫn xác minh |
| `Không kết nối được Facebook (mạng lỗi hoặc proxy sai)` | Không ra được internet | Kiểm tra mạng / tắt proxy sai |

> ⚠️ **Lưu ý quan trọng:** hai trường hợp "cookie hết hạn" và "IP bị chặn" **cho ra
> cùng một triệu chứng** (bị đá về login). Không thể phân biệt từ phía app.
> Vì vậy thông báo phải ghi **cả hai khả năng**, đừng khẳng định một cái.

---

## 4. BỐI CẢNH: lỗi "kiểm tra mãi không xong" ở bản 1.0

### 4.1. Triệu chứng
Bấm "Kiểm tra cookie" → hiện `● đang kiểm tra...` → **treo luôn**, không bao giờ có kết quả.
Hoặc báo `Cookie chết` dù cookie hoàn toàn đúng.

### 4.2. Nguyên nhân (đã sửa ở 1.1)

**Lỗi 1 — so sánh sai:**
```python
# SAI
if "c_user=" in r.text:
```
`c_user=` là **tên** cookie trong header, **không bao giờ** xuất hiện trong HTML.
→ Điều kiện luôn `False` → luôn rơi xuống nhánh báo chết.

**Lỗi 2 — biến thể viết hoa:**
```python
'"userID":"'   # Facebook thực tế trả '"USER_ID":"' hoặc '"user_id":"'
```

**Lỗi 3 — treo vô hạn:**
```python
def job():
    ok, msg = cookie_ok(...)   # nếu dòng này raise → luồng chết im lặng
    q.put(("cookie", ok, msg)) # không bao giờ chạy tới
```
Không có `try/except` → luồng chết → GUI ngồi chờ mãi ở trạng thái "đang kiểm tra".

### 4.3. Cách sửa đã áp dụng (1.1)

```python
def cookie_ok(s, cookie=None, timeout=15):     # LUÔN trả 3 giá trị
    ck = cookie_parts(raw)                      # tách c_user thật
    cu = ck.get("c_user", "")
    if not cu:            return False, "Thiếu c_user…", detail   # không gọi mạng
    if not cu.isdigit():  return False, "c_user không hợp lệ…", detail
    for url in ("https://www.facebook.com/", "https://m.facebook.com/"):
        r = s.get(url, timeout=timeout, allow_redirects=True)
        if "checkpoint" in ...:  return False, "Tài khoản đang bị checkpoint…", detail
        logged = (cu in html) or any(mark in low for mark in LOGIN_OK_MARKS)
        if "/login" in final:    logged = False
        if logged and "login_form" not in low[:20000]:
            return True, f"Cookie sống (c_user={mask(cu)})", detail
    return False, last_reason, detail
```

Và phía GUI:
```python
def job():
    try:
        ok, msg, detail = cookie_ok(make_session(ck), ck)
    except Exception as e:
        ok, msg, detail = False, f"Lỗi khi kiểm tra: {type(e).__name__}", str(e)
    q.put(("cookie", (ok, msg, detail)))     # LUÔN có kết quả
```

> **Khi sửa phần này, giữ nguyên 2 nguyên tắc:**
> 1. Hàm luôn trả **3 giá trị** (ok, msg, detail).
> 2. Luồng nền luôn `q.put` kể cả khi lỗi.

---

## 5. Nếu cookie đúng mà vẫn bị chặn

Thử theo thứ tự **từ chắc ăn đến kém chắc ăn**:

### 5.1. Tab DÁN HTML — CHẮC ĂN NHẤT (không bao giờ bị chặn)

```
1. Mở link bài viết trên Chrome (đang đăng nhập)
2. Ctrl+U            (xem source trang)
3. Ctrl+A → Ctrl+C
4. Sang tab "DÁN HTML" trong app → Ctrl+V → bấm PHÂN TÍCH
```

Cách này **chạy 100% offline** — app chỉ đọc HTML bạn vừa tải, không gửi request nào.
Chậm hơn (thủ công từng link) nhưng **không bao giờ** bị chặn.

> **Đây là phương án cuối nên khuyên người dùng khi mọi cách khác thất bại.**
> Đừng bao giờ nói "không làm được" khi còn cách này.

### 5.2. Đổi mạng
- Tắt VPN (nếu đang bật) — VPN datacenter bị chặn như VPS.
- Đổi sang 4G/wifi khác.

### 5.3. Dùng proxy VPS
Ô **Proxy** trong app: `http://user:pass@ip:port` hoặc `http://ip:port`.

Chỉ hiệu quả nếu VPS có **IP sạch** (chưa bị FB đánh dấu). IP VPS thường **tệ hơn**
IP nhà — đừng hứa hẹn.

### 5.4. Giảm tốc độ
- **Luồng** xuống `2`
- **Delay** lên `2–3` giây

Chạy 10 luồng 0 delay = bị chặn tạm thời sau ~50 link.

---

## 6. Chẩn đoán bằng dòng lệnh (khi cần debug)

```bash
# Kiểm tra cookie có sống không
GetUID-TREND.exe "https://www.facebook.com/reel/9911223344556677" --cookie "c_user=...; xs=..."

# Xem app thử những URL nào (cột `tried` trong JSON)
GetUID-TREND.exe "https://fb.com/..." --cookie "..." --json

# Test hoàn toàn offline, không cần mạng
GetUID-TREND.exe --html trang.html --json
```

Xem `res["tried"]` để biết app đã thử URL nào và nhận mã HTTP gì.

---

## 7. Bảo mật cookie (phải nhắc người dùng)

- Cookie `c_user` + `xs` = **toàn quyền tài khoản Facebook**. Ai có nó là vào được.
- **Không** gửi cookie qua chat, không đăng lên nhóm, không commit lên Git.
- App lưu cookie ở `%APPDATA%\HGUidTool\config.json` — muốn xoá thì xoá file đó.
- App **không gửi cookie đi đâu cả** ngoài `facebook.com`. Nếu ai sửa code mà thêm
  gửi cookie ra ngoài → **đó là lỗi bảo mật nghiêm trọng**, phải chặn.
