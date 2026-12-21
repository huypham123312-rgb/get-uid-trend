# 01 — TỪ ĐIỂN ID FACEBOOK (quan trọng nhất dự án)

> Mọi lỗi "dán vào không ra bài" đều bắt nguồn từ việc **nhầm loại ID**.
> Đọc hết file này trước khi sửa bất cứ thứ gì liên quan tới ID.

---

## 1. Một bài đăng Facebook có 5 loại ID — đừng nhầm

| # | Tên | Ví dụ | Nhìn thế nào | Dùng để làm gì |
|---|---|---|---|---|
| 1 | **Post ID** | `7766554433221100` | **Chỉ có số**, 15-19 chữ số | **Dán vào Ad Library / trình quảng cáo** |
| 2 | **UID** (post uid) | `100064123456789_7766554433221100` | Số trang + `_` + Post ID | Tool/API bên thứ ba |
| 3 | **Page ID / Owner ID** | `100064123456789` | Số 15-17 chữ số | Xem mọi quảng cáo của 1 trang |
| 4 | **Video ID / Reel ID** | `9911223344556677` | Số 15-19 chữ số | Xem video, `watch/?v=` |
| 5 | **Ad Archive ID** | `23851234567890123` | Số 17-19 chữ số | Tra đúng 1 mẫu quảng cáo |

### Quy tắc vàng

```
Post ID  =  phần số, KHÔNG có dấu gạch dưới
UID      =  Page ID  +  "_"  +  Post ID
```

**Post ID là con số nằm trong UID ở sau dấu `_`.**

---

## 2. Bảng quyết định: dán cái nào vào đâu

| Bạn đang làm gì | Dán cái này | Nếu dán sai thì |
|---|---|---|
| Tra trong **Ad Library** / **trình quảng cáo** | **Post ID** (`7766554433221100`) | Dán UID có `_` → **không ra bài** |
| Gọi API/tool bên thứ ba | **UID** (`1000..._1128...`) | Dán Post ID → tool báo thiếu page |
| Xem video/reel | **Video ID** | — |
| Xem tất cả quảng cáo của 1 trang | **Page ID** | — |

> Chính xác đây là chỗ người dùng từng bị mất thời gian: app cũ chỉ đưa UID,
> anh ấy phải tự tách số ra để thử. **v1.1 đã tách sẵn 2 cột riêng. Không được gộp lại.**

---

## 3. Lấy từng loại ID ở đâu (khi cần tra tay)

### 3.1. Post ID
- Trong link: `facebook.com/reel/9911223344556677` → Post ID = `9911223344556677`
- Trong link: `facebook.com/.../posts/7766554433221100` → Post ID = `7766554433221100`
- Trong link: `facebook.com/permalink.php?story_fbid=7766554433221100&id=100064123456789`
  → Post ID = `7766554433221100`, Page ID = `100064123456789`
- Trong HTML trang: `"post_id":"7766554433221100"` hoặc `"top_level_post_id":"7766554433221100"`

### 3.2. UID
```
UID = Page ID + "_" + Post ID
```

### 3.3. Page ID
- `"owning_profile_id"`, `"page_id"`, `"content_owner_id"` trong HTML
- Hoặc trong link `permalink.php?id=100064123456789`

### 3.4. Video ID / Reel ID
- Nằm ngay trong URL: `/reel/{id}`, `/watch/?v={id}`, `/videos/{id}/`

### 3.5. Ad Archive ID
- Chỉ có khi bài **đang chạy quảng cáo**
- Lấy trong Ads Manager hoặc Ad Library

---

## 4. App chọn Post ID như thế nào (logic xếp hạng)

Code nằm ở `hguid.py` → hàm `rank_post_ids()` + `build()`.

### 4.1. Điểm ưu tiên theo khoá

| Khoá trong HTML | Điểm gốc | Ý nghĩa |
|---|---|---|
| `top_level_post_id` | 100 | ID bài gốc — đáng tin nhất |
| `post_id` | 96 | ID bài viết |
| `postId` / `postID` | 94 | Biến thể |
| `story_fbid` | 90 | ID câu chuyện (link permalink) |
| `share_fbid` | 88 | ID khi share |
| `reel_id` | 80 | ID reel |
| `video_id` | 76 | ID video |
| `media_id` | 60 | ID media |
| `fbid` | 56 | ID ảnh |

### 4.2. Điểm cộng thêm

- **+130** nếu ID **trùng với ID trên link** người dùng dán → tín hiệu mạnh nhất.
  Lý do: link là do người dùng chủ động chọn, HTML thì có thể lẫn bài gợi ý.
  ⚠️ **Chỉ cộng khi khoá đó là khoá BÀI** (`POST_KEYS` = `top_level_post_id`,
  `post_id`, `postId`, `postID`, `story_fbid`, `share_fbid`), **hoặc** khi cả trang
  không bóc được khoá bài nào. Xem 4.2b — đây là lỗi đã sửa 21/12/2025.
- **+8** nếu khoá hợp với loại link (reel/video đi với video_id; post/photo đi với post_id).

#### 4.2b. 🐞 Vì sao +130 không được cộng cho `reel_id` / `video_id` (sửa 21/12/2025)

Link `/reel/<số>` mang **Video ID**, KHÔNG phải Post ID. Hai số này thường khác nhau.
Ca thật của người dùng:

```
Link    : https://www.facebook.com/reel/9900112233445566   <- Video ID
Post ID : 7788990011223344                                 <- số dán được vào trình quảng cáo
```

Khi còn cộng +130 vô điều kiện, bảng điểm ra:

```
9900112233445566   reel_id             218   <- 80 + 130 + 8  → THẮNG, nhưng SAI
7788990011223344   top_level_post_id   100   <- số ĐÚNG, bị đẩy xuống hạng 2
```

Hậu quả nặng hơn con số sai: nó được gắn nhãn **"Chắc chắn (lấy từ link)"**, nên người
dùng tin và không mở "Xem chi tiết" để lấy ID dự phòng — trong khi số đúng đã nằm sẵn ở đó.

Đây cũng là lý do **dán HTML qua tab DÁN HTML thì lại ra đúng**: tab đó không có link
nên không có `oid`, không cộng 130, `top_level_post_id` thắng bình thường.

- ⛔ **Cách sửa SAI thứ nhất: giảm `OID_BONUS` xuống.** Làm vậy thì link
  `permalink.php?story_fbid=` sẽ thua bài gợi ý lẫn trong HTML. `OID_BONUS` vẫn phải là **130**.
- ⛔ **Cách sửa SAI thứ hai (đã thử và KHÔNG đủ): chỉ cộng `OID_BONUS` cho khoá bài.**
  Nghe hợp lý nhưng vô dụng, vì **Facebook nhét chính video id vào khoá `post_id`**.
  Đo thật với cookie, 21/12/2025:

  ```
  /reel/9900112233445566
     post_id = ['9900112233445566', '7788990011223344', '5544332211009988']
                 ^ video id (số trên link)   ^ Post ID THẬT
  /reel/9911223344556677
     post_id = ['7766554433221100', '9911223344556677', '122100000000000001']
                 ^ Post ID THẬT        ^ video id (số trên link)
  ```

  Số đúng khi thì đứng đầu, khi thì đứng thứ hai — không suy từ vị trí được.
- ✅ **Cách đúng: PHẠT (`score -= OID_BONUS`) ID trùng số trên link, khi `kind` là
  reel/video VÀ trang có ít nhất một ID bài khác số đó** (`co_bai_khac_oid`).
  Trang không cho được ID nào khác thì vẫn dùng số trên link, nhưng nhãn phải là
  "Trung bình". Với `kind` = post/photo thì giữ nguyên cộng +130 như cũ.
- ✅ `confidence_of()` **không bao giờ** trả "Chắc chắn (lấy từ link)" cho reel/video,
  kể cả khi ID đó bóc ra từ khoá `post_id` — vì chính khoá đó chứa lẫn video id.
- Test case 1, 1b, 5, 8, 9 ở `05-TEST.md` ghim đủ các chiều; case 7 giữ cho permalink
  vẫn thắng bài gợi ý.

### 4.3. Nhãn "Độ tin cậy" hiển thị cho người dùng

| Nhãn | Điều kiện | Nghĩa là |
|---|---|---|
| `Chắc chắn (lấy từ link)` | Post ID = ID trên link **và** khoá là khoá bài (hoặc link không phải reel/video) | Đúng 100%, dán được luôn |
| `Cao (bóc từ trang)` | Lấy từ `post_id` / `top_level_post_id` / `story_fbid` | Rất khả năng đúng |
| `Trung bình (sai thì thử ID khác)` | Chỉ có video/media id, **kể cả khi nó trùng ID trên link của reel** | Nên kiểm tra |
| `Thấp` | Không xác định | Mở "Xem chi tiết" lấy ID khác |

> ⚠️ **Reel bị login wall** (không bóc được ID nào) vẫn trả về số trên link — không tránh
> được, vì không có dữ liệu nào khác. Nhưng nhãn phải là **"Trung bình"**, không được là
> "Chắc chắn": hứa chắc chắn với một Video ID là đẩy người dùng đi dán nhầm.

### 4.3. Nhãn "Độ tin cậy" hiển thị cho người dùng

| Nhãn | Điều kiện | Nghĩa là |
|---|---|---|
| `Chắc chắn (lấy từ link)` | Post ID = ID trên link | Đúng 100%, dán được luôn |
| `Cao (bóc từ trang)` | Lấy từ `post_id` / `top_level_post_id` / `story_fbid` | Rất khả năng đúng |
| `Trung bình (sai thì thử ID khác)` | Chỉ có video/media id | Nên kiểm tra |
| `Thấp` | Không xác định | Mở "Xem chi tiết" lấy ID khác |

> **Đừng bỏ nhãn này.** Người dùng dựa vào nó để biết có cần thử lại không.
> Cũng **đừng tự ý đổi thành "OK/FAIL"** — mất thông tin.

### 4.4. Danh sách ID dự phòng

`post_alts` chứa tối đa 8 ID khác đã bóc được (kèm khoá gốc).
Hiển thị ở cửa sổ "Xem chi tiết" để người dùng thử nếu ID chính sai.

---

## 5. Các lỗi thường gặp & cách chẩn đoán

| Triệu chứng | Nguyên nhân | Cách sửa |
|---|---|---|
| Dán vào Ad Library không ra bài | Đang dán **UID** có `_` | Dùng cột **Post ID** |
| Ra **bài khác** | HTML có nhiều `post_id` (bài gợi ý) | Tăng điểm cho ID trùng link (đã có, +130) |
| Post ID rỗng | Trang là login wall | Nhập cookie hoặc dùng tab DÁN HTML |
| Post ID là ID video | Bài reel không có `post_id` | Fallback dùng `video_id` — chấp nhận được, nhãn "Trung bình" |
| Page ID sai | `page_id` bị lẫn của trang khác | Ưu tiên `owning_profile_id` > `content_owner_id` > `page_id` |

---

## 6. Ví dụ thật (dùng làm test case)

### Ví dụ A — Reel
```
Link     : https://www.facebook.com/reel/9911223344556677
Post ID  : 9911223344556677
Page ID  : 100064123456789
UID      : 100064123456789_9911223344556677
Nguồn    : link  →  nhãn "Chắc chắn"
```

### Ví dụ B — Bài viết thường
```
Link     : https://www.facebook.com/permalink.php?story_fbid=7766554433221100&id=100064123456789
Post ID  : 7766554433221100
Page ID  : 100064123456789
UID      : 100064123456789_7766554433221100
```

### Ví dụ C — Share link (phải theo redirect)
```
Link     : https://www.facebook.com/share/r/AbCdEf123/
Sau redirect → /reel/9911223344556677
Post ID  : 9911223344556677
```

---

## 7. Khi nào được coi là "không tìm được ID"

Trả về `status` tương ứng, **không được bịa ID**:

| Tình huống | `status` |
|---|---|
| Bị đá về trang đăng nhập | `Bị chặn (login wall) → cần cookie` |
| Trang mở nhưng không có ID | `Trang mở nhưng không thấy ID` |
| HTTP lỗi | `HTTP {mã}` |
| Mạng lỗi | `Lỗi: {TênLỗi}` |

**Tuyệt đối không** để `post = None` rồi vẫn hiện UID giả.
