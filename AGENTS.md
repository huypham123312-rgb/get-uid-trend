# AGENTS.md

Dự án: **HGUidTool v1.1** — app Windows lấy Post ID / UID từ link Facebook.

> File này là **bản rút gọn**. Nguồn chân lý đầy đủ là **`CLAUDE.md`**.
> Nếu hai file khác nhau → **`CLAUDE.md` thắng**.

---

## 5 LUẬT KHÔNG ĐƯỢC VI PHẠM

1. **Post ID ≠ UID.**
   `Post ID = 7766554433221100` (chỉ số) — dùng cho Ad Library.
   `UID = 100064123456789_7766554433221100` — dùng cho tool/API.
   Không gộp, không đổi tên, không "chuẩn hoá".

2. **Không đổi tên field output** (`uid`, `post`, `post_conf`, `post_source`,
   `post_alts`, `owner`, `video`, `ad_archive`, `ids`, `links`, `status`, ...).
   Thêm field mới thì được, đổi/xoá field cũ thì không.

3. **Không thêm Selenium / Playwright / Puppeteer.** Chỉ `requests` + thư viện chuẩn.

4. **Mọi thao tác mạng chạy trong `threading.Thread`**, kết quả đẩy qua `queue.Queue`.
   Tkinter không thread-safe — gọi widget từ luồng nền sẽ crash.

5. **Không nói "đã xong" khi chưa chạy test.** Nếu chưa test trên Windows thật
   → phải ghi rõ **"chưa verify trên Windows"**.

---

## ĐỌC GÌ TRƯỚC KHI LÀM

| Việc cần làm | Đọc |
|---|---|
| Bất cứ việc gì | `CLAUDE.md` |
| Liên quan ID | `docs/01-ID-FACEBOOK.md` |
| Sửa code | `docs/02-KIEN-TRUC-CODE.md` |
| Cookie / bị chặn | `docs/03-COOKIE-VA-BI-CHAN.md` |
| Build exe | `docs/04-BUILD.md` |
| Chạy test | `docs/05-TEST.md` |
| Xem đang ở đâu | `TASKS.md` |
| Cần prompt mẫu | `PROMPTS.md` |

---

## LỆNH NHANH

```bash
# Chạy GUI
python hguid.py

# Test offline (không cần mạng)
python hguid.py --html test/fixture1.html --json

# Build exe
pyinstaller --onefile --console --name GetUID-TREND --icon icon.ico \
  --hidden-import openpyxl --collect-submodules openpyxl hguid.py
```

---

## KHÔNG CHẮC THÌ HỎI

Yêu cầu mơ hồ → hỏi lại **1 câu** kèm 2-3 lựa chọn cụ thể.
Đoán sai rồi làm lại tốn thời gian hơn nhiều.
