# Get UID _ TREND v1.1

Công cụ lấy **Post ID / UID bài đăng / reel / video Facebook** — chạy thẳng trên Windows,
không cần cài Python.

---

## ⚠️ ĐỌC CÁI NÀY TRƯỚC — 2 LOẠI ID KHÁC NHAU

```
Post ID : 7766554433221100                        ← CHỈ CÓ SỐ
UID     : 100064123456789_7766554433221100        ← số trang + "_" + Post ID
```

| Bạn cần làm gì | Dùng cột nào |
|---|---|
| Tra trong **Ad Library / trình quảng cáo** | **Post ID (dán Ad Library)** |
| Gọi tool/API bên thứ ba | **UID (page_post)** |
| Xem video | Video ID |

> **Đừng dán UID có dấu `_` vào Ad Library — nó sẽ không ra bài.**
> Đây là lỗi phổ biến nhất, và là lý do bản 1.1 tách riêng 2 cột.

---

## 1. Chạy thế nào

Giải nén ra chỗ nào cũng được (ví dụ `D:\HGUidTool`), rồi **double-click `GetUID-TREND.exe`**.

Không cần cài đặt, không cần mạng ngoài, không cần key.

---

## 2. Dùng cơ bản

1. Dán link Facebook vào ô bên trái — **mỗi dòng 1 link**, dán bao nhiêu cũng được.
2. (Nên làm) Nhập **cookie** vào ô bên phải → bấm **Kiểm tra cookie**.
3. Bấm **▶ BẮT ĐẦU LẤY UID**.
4. Kết quả hiện ở bảng dưới:

| Cột | Ý nghĩa |
|---|---|
| **Post ID (dán Ad Library)** | ID bài viết — **dùng cái này cho Ad Library** |
| **Độ tin cậy** | Mức chắc chắn của Post ID đó |
| **UID (page_post)** | `{page_id}_{post_id}` — cho tool/API khác |
| Page/Owner | ID trang/profile đăng bài |
| Loại | reel / video / post / photo |

5. **Chuột phải** vào một dòng:
   - `Copy Post ID (dán Ad Library)` — copy đúng số để dán
   - `Copy UID đầy đủ`
   - `Copy link`
   - `Mở Ad Library`
   - `Xem chi tiết` — xem toàn bộ ID + danh sách ID dự phòng
6. Nút **`Copy tất cả Post ID`** ở thanh dưới: copy cả cột, dán thẳng vào Ad Library.
7. Xuất **Excel** hoặc **CSV** — có sẵn cột Post ID và Độ tin cậy.

### "Độ tin cậy" nghĩa là gì?

| Nhãn | Nghĩa |
|---|---|
| `Chắc chắn (lấy từ link)` | ID lấy trực tiếp từ link bạn dán — đúng 100% |
| `Cao (bóc từ trang)` | Bóc từ dữ liệu Facebook trả về — rất khả năng đúng |
| `Trung bình` | Chỉ có ID video/media — nên kiểm tra |
| `Thấp` | Mở "Xem chi tiết" lấy ID khác |

> Nếu ID chính không đúng: mở **Xem chi tiết** → mục *"ID khác tìm thấy"* → thử cái tiếp theo.

---

## 3. Lấy cookie (quan trọng — quyết định 90% tỉ lệ thành công)

Facebook chặn khách vãng lai rất gắt. Có cookie của tài khoản bạn thì gần như trang nào
cũng mở được.

1. Mở **Chrome**, đăng nhập `facebook.com` bằng tài khoản của bạn.
2. Bấm **F12** → chuyển sang tab **Network**.
3. Bấm **F5** để tải lại trang.
4. Bấm vào request đầu tiên (thường là `www.facebook.com`).
5. Panel bên phải → **Headers** → kéo xuống **Request Headers** → tìm dòng **`cookie:`**.
6. Copy **toàn bộ** giá trị đó (rất dài, có `c_user=...; xs=...; datr=...`).
7. Dán vào ô Cookie trong app → bấm **Kiểm tra cookie**.

> Chuỗi **phải có `c_user=` và `xs=`**. Nếu không có → bạn copy nhầm chỗ.

> Cookie chỉ nằm trên máy bạn. App không gửi cookie đi đâu cả, không có server trung gian.

### Kiểm tra cookie báo lỗi — đọc đúng dòng này

| Thông báo | Nghĩa | Làm gì |
|---|---|---|
| `Thiếu c_user` | Chuỗi cookie dán chưa đúng | Làm lại mục 3 |
| `c_user không hợp lệ` | Dán nhầm thứ khác | Copy lại |
| `Cookie sống` | OK | Chạy thôi |
| `Bị đá về trang đăng nhập` | Cookie hết hạn **hoặc** IP mạng bị chặn | Lấy cookie mới; vẫn lỗi → đổi mạng hoặc dùng tab DÁN HTML |
| `Tài khoản đang bị checkpoint` | Facebook khoá tạm tài khoản | Vào FB xác minh rồi thử lại |
| `Không kết nối được Facebook` | Mạng/proxy sai | Kiểm tra mạng |

> **Lưu ý:** App không thể phân biệt "cookie hết hạn" với "IP bị chặn" — cả hai đều
> cho ra cùng triệu chứng (bị đá về trang login). Nên app ghi cả hai khả năng.

---

## 4. Nếu bị chặn / không ra ID

Thử theo thứ tự:

### a) Dùng tab DÁN HTML — cách này KHÔNG BAO GIỜ bị chặn ⭐

1. Mở link bài viết trên Chrome (đang đăng nhập).
2. Bấm **Ctrl+U** (xem source trang).
3. **Ctrl+A** → **Ctrl+C**.
4. Sang tab **DÁN HTML** trong app → **Ctrl+V** → bấm **PHÂN TÍCH**.

Cách này xử lý 100% offline, chỉ đọc dữ liệu trong trang bạn vừa tải.
Chậm hơn nhưng chắc ăn.

### b) Dùng proxy

Ô Proxy nhập theo dạng: `http://user:pass@ip:port` hoặc `http://ip:port`.
Có VPS thì dựng proxy trên đó rồi điền vào — nhưng IP VPS thường **tệ hơn** IP nhà,
đừng kỳ vọng nhiều.

### c) Giảm tốc độ

Nếu chạy nhiều link mà bị chặn giữa chừng: giảm **Luồng** xuống 2, tăng **Delay** lên 2–3 giây.

---

## 5. Kết quả có những gì

Trong **Xem chi tiết** (chuột phải) có thêm:
- **Khối "DÁN VÀO AD LIBRARY"** ở trên cùng — Post ID sạch để copy
- Danh sách **ID khác tìm thấy** (nếu ID chính sai thì thử mấy cái này)
- Toàn bộ ID thô bóc được từ trang
- Link Ad Library theo page, xem bài, xem video
- Danh sách URL đã thử (debug)

---

## 6. Câu hỏi thường gặp

**Có cần tài khoản Facebook không?**
Không bắt buộc, nhưng có cookie thì tỉ lệ thành công cao hơn rất nhiều. Không cookie
thường chỉ lấy được reel công khai.

**Sao Post ID của tôi không ra bài trong Ad Library?**
Kiểm tra bạn có dán nhầm **UID** (có dấu `_`) không. Ad Library cần **Post ID thuần**.
Nếu đúng là Post ID mà vẫn không ra → bài đó chưa từng chạy quảng cáo, hoặc đã bị xoá.

**UID lấy ra dùng được cho gì?**
Tuỳ nhu cầu: tra Ad Library, đối chiếu page, gọi API nội bộ, quản lý danh sách bài/quảng cáo.

**Sao link `/share/...` lại chậm?**
Link share phải theo dõi redirect mới ra link gốc, tốn thêm 1–2 giây. Bình thường.

**App có gửi dữ liệu của tôi đi đâu không?**
Không. Toàn bộ chạy local trên máy bạn. Cookie lưu ở `%APPDATA%\HGUidTool\config.json`
— muốn xoá thì xoá file đó.

**Có bị Facebook phát hiện không?**
App chỉ tải trang như một trình duyệt bình thường, có delay giữa các link.
Đừng chạy 1000 link một lúc với 10 luồng — dễ bị chặn tạm thời.

---

## 7. Chạy bằng dòng lệnh (tuỳ chọn)

```
GetUID-TREND.exe "https://www.facebook.com/reel/123456" --cookie "c_user=...; xs=..."
GetUID-TREND.exe --file links.txt --out ketqua.xlsx
GetUID-TREND.exe --html trang.html --json
```

---

## 8. File trong bộ này

```
GetUID-TREND.exe            ← chương trình chính, chạy trực tiếp
HUONG-DAN-NHANH.txt      ← 5 dòng, đọc là dùng được
README-VI.md             ← file này

hguid.py                 ← mã nguồn Python (nếu muốn sửa)
icon.ico

CLAUDE.md                ← luật dự án (cho AI/dev)
AGENTS.md                ← bản rút gọn
TASKS.md                 ← trạng thái công việc, việc chờ làm
PROMPTS.md               ← prompt mẫu để đưa cho Claude
docs/
  01-ID-FACEBOOK.md      ← từ điển ID (QUAN TRỌNG NHẤT)
  02-KIEN-TRUC-CODE.md   ← bản đồ code
  03-COOKIE-VA-BI-CHAN.md
  04-BUILD.md
  05-TEST.md
```

### Đưa cho Claude quản lý app này

1. Đưa cả thư mục cho Claude Code (hoặc upload lên claude.ai).
2. Bảo nó: **"Đọc CLAUDE.md trước."**
3. Dùng prompt trong `PROMPTS.md` — Prompt 1 để nạp ngữ cảnh, các prompt sau để làm việc.

> Bộ tài liệu được viết để **AI không hiểu sai**: có bảng quyết định, ví dụ thật,
> tiêu chí nghiệm thu, và mục "những thứ không làm".

---

## 9. Build lại exe

```
pip install pyinstaller requests openpyxl

pyinstaller --onefile --console --name GetUID-TREND --icon icon.ico ^
  --hidden-import openpyxl --collect-submodules openpyxl hguid.py
```

Chi tiết: `docs/04-BUILD.md`

---

*Bản 1.1 — tách Post ID/UID, thêm độ tin cậy, sửa lỗi kiểm tra cookie, thêm bộ tài liệu AI.*
