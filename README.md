# Get UID _ TREND

Công cụ Windows lấy **Post ID** và **UID** của bài đăng / reel / video Facebook từ
danh sách link, để dán vào **trình quảng cáo** (Ads Manager) hoặc Ad Library.

Chạy hoàn toàn trên máy bạn. Không có máy chủ, không có tài khoản, không có khóa
bản quyền, không thu thập dữ liệu.

---

## Vấn đề nó giải

Dán link reel vào trình quảng cáo thường **không ra bài**, vì con số trên link
không phải Post ID:

```
Link    : facebook.com/reel/9900112233445566   ← đây là Video ID
Post ID : 7788990011223344                     ← số này mới dán được
```

Tệ hơn: Facebook trả về **cả hai số trong cùng một trường `post_id`**, lúc thì số
đúng đứng trước, lúc thì đứng sau — nên không thể cứ lấy số đầu tiên.

Công cụ này xếp hạng mọi ID bóc được từ trang rồi chọn ra số thật sự dán được, kèm
cột **Độ tin cậy** để bạn biết có cần kiểm lại hay không.

## Làm được gì

- Dán **nhiều link một lúc**, chạy nhiều luồng, xuất **Excel / CSV**
- Tách rõ hai cột: **Post ID** (dán trình ads) và **UID** (`{page}_{post}`, cho tool/API)
- Nhận link `reel`, `watch`, `videos`, `posts`, `permalink`, `photo`, `share/...`
  (tự theo chuyển hướng)
- Bấm vào ô Post ID là chép ngay, có nháy báo đã chép
- **Tab DÁN HTML**: dán mã nguồn trang (Ctrl+U) để bóc ID hoàn toàn ngoại tuyến —
  không gửi một request nào, nên không bao giờ bị chặn
- Chế độ dòng lệnh: `GetUID-TREND.exe --html trang.html --json`

## Không làm được gì

Nói trước để bạn khỏi mất thời gian:

- **Không có cookie thì không lấy được Post ID của reel.** Facebook không trả nội
  dung bài cho khách chưa đăng nhập; lúc đó app chỉ còn cách báo số trên link và
  ghi rõ trạng thái "Bị chặn (login wall)".
- Không lấy được ID của bài ở chế độ riêng tư hoặc đã xoá.
- Không vượt checkpoint, không đăng nhập hộ bằng user/mật khẩu.
- Không bảo đảm 100% mọi link — Facebook đổi cấu trúc trang liên tục.

---

## Cài và dùng

1. Tải `GetUID-TREND.exe` ở mục [Releases](../../releases).
2. Chạy file (không cần cài đặt, không cần Python).
3. Dán link vào ô bên trái, mỗi dòng một link.
4. Dán cookie Facebook vào ô bên phải (xem bên dưới), bấm **Kiểm tra cookie**.
5. Bấm **BẮT ĐẦU LẤY UID**.

### Cấu hình khuyến nghị

| Số link | Luồng | Delay |
|---|---|---|
| 1 – 20 | 3 | 0.8 |
| 20 – 100 | 2 | 1.5 |
| trên 100 | 2 | 2 – 3 |
| đang bị chặn | 1 | 3 |

---

## Về cookie — đọc kỹ phần này

Để đọc được nội dung bài, app cần cookie của **tài khoản Facebook của chính bạn**.
Đây là dữ liệu nhạy cảm, nên nói thẳng app làm gì với nó:

- Cookie **chỉ được gửi tới `facebook.com`**, không tới bất kỳ máy chủ nào khác.
- Lưu tại `%APPDATA%\HGUidTool\config.json` trên máy bạn, **dạng chữ thường
  (chưa mã hoá)**. Muốn xoá thì bỏ tích "Nhớ cookie" hoặc xoá file đó.
- **Không có telemetry, không analytics, không "phone home", không báo lỗi về server.**

Bạn **không cần tin lời README này** — mã nguồn nằm ngay trong repo, một file
`hguid.py`. Tự kiểm bằng vài lệnh:

```bash
# Tìm mọi nơi app gọi mạng — chỉ thấy facebook.com
grep -n "requests\.\|\.get(\|\.post(" hguid.py

# Tìm mọi tên miền xuất hiện trong mã nguồn
grep -oE "https?://[a-z0-9.-]+" hguid.py | sort -u
```

Nếu không muốn dùng cookie: dùng **tab DÁN HTML**. Cách đó app không gửi request
nào cả, chỉ đọc đoạn văn bản bạn dán vào.

---

## Tự build từ mã nguồn

Không tin file `.exe` người khác build? Tự build:

```bash
pip install pyinstaller requests openpyxl

pyinstaller --onefile --windowed ^
  --name GetUID-TREND ^
  --icon icon.ico ^
  --hidden-import openpyxl ^
  --collect-submodules openpyxl ^
  hguid.py
```

Hoặc chạy thẳng bằng Python, không cần build: `python hguid.py`

### Chạy test (ngoại tuyến, không cần mạng)

Các ca kiểm tra nằm trong [`docs/05-TEST.md`](docs/05-TEST.md) — gồm cả những ca
hồi quy ghim đúng lỗi "reel trả về Video ID" đã nói ở trên.

```bash
python -m py_compile hguid.py
python hguid.py --html test/fixture1.html --json
```

---

## Tài liệu

| File | Nội dung |
|---|---|
| [`docs/01-ID-FACEBOOK.md`](docs/01-ID-FACEBOOK.md) | Từ điển 5 loại ID Facebook và cách app chọn Post ID |
| [`docs/02-KIEN-TRUC-CODE.md`](docs/02-KIEN-TRUC-CODE.md) | Bản đồ mã nguồn |
| [`docs/03-COOKIE-VA-BI-CHAN.md`](docs/03-COOKIE-VA-BI-CHAN.md) | Lấy cookie, chẩn đoán khi bị chặn |
| [`docs/04-BUILD.md`](docs/04-BUILD.md) | Build và đóng gói |
| [`docs/05-TEST.md`](docs/05-TEST.md) | Checklist kiểm thử |

> Mọi ID Facebook trong tài liệu và test đều là **số ví dụ**, không phải bài thật.

## Yêu cầu hệ thống

**Windows** 10/11 64-bit — tải `GetUID-TREND.exe`, chạy thẳng.

**macOS** — tải `GetUID-TREND-macos.zip`, giải nén rồi kéo `GetUID-TREND.app` vào thư
mục Applications. Lần đầu mở, macOS chặn vì app chưa ký số: bấm chuột phải vào app →
**Open** → **Open** lần nữa (hoặc vào System Settings → Privacy & Security → Open Anyway).

Bản chạy từ mã nguồn cần Python 3.12+, chạy được trên cả hai: `python hguid.py`.

### Khác biệt giữa hai bản

Phần lấy ID, cookie và giao diện giống hệt nhau. Chỉ khác chỗ tự cập nhật: bản Windows
tự thay file rồi mở lại, bản macOS tải bản mới về, kiểm SHA-256 rồi mở Finder để bạn tự
kéo vào Applications — vì `.app` là cả một thư mục, thay nóng dễ vướng Gatekeeper.
