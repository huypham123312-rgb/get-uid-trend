# CLAUDE.md — LUẬT GỐC CỦA DỰ ÁN HGUidTool

> **Đọc file này TRƯỚC KHI làm bất cứ điều gì.**
> File này là luật. Nếu bạn (AI) định làm khác file này → **dừng lại và hỏi người dùng.**
> Cập nhật lần cuối: 21/12/2025 — phiên bản app **1.1**

---

## 1. Dự án này là gì (đọc 30 giây)

Một app Windows (Python + Tkinter, đóng gói bằng PyInstaller) dùng để:

> **Nhập danh sách link Facebook → xuất ra POST ID và UID của từng bài.**

Người dùng cuối dùng **Post ID** để tra trong **Facebook Ad Library / trình quảng cáo**,
và dùng **UID** cho các tool/API khác.

Đây **không phải** web app, **không có server**, **không có database**. Toàn bộ chạy local
trên máy người dùng. Không có tài khoản, không có đăng nhập, không có key bản quyền.

---

## 2. LUẬT SẮT — vi phạm là sai, không có ngoại lệ

### 2.1. Post ID và UID là HAI THỨ KHÁC NHAU

```
Post ID = 9911223344556677                        ← CHỈ SỐ, không có dấu _
UID     = 100064123456789_9911223344556677        ← số trang + "_" + Post ID
```

**TUYỆT ĐỐI KHÔNG** gộp hai thứ này làm một, không đổi tên, không "chuẩn hoá" cho gọn.
Người dùng đã từng mất thời gian vì dán UID vào Ad Library → không ra bài.

| Nơi dùng | Dùng cái gì |
|---|---|
| Ad Library / trình quảng cáo | **Post ID thuần** |
| Tool/API bên thứ ba | **UID đầy đủ** |
| Xem video | Video ID |

### 2.2. Không được đổi tên field trong output

Các key sau là **hợp đồng dữ liệu** với người dùng và các tool khác. Không đổi tên,
không xoá, không đổi kiểu:

```
input, ok, kind, oid, uid, owner, post, post_key, post_conf,
post_source, post_alts, video, ad_archive, ids, links, title,
status, tried, fetched_from
```

Thêm field mới thì được. Đổi/xoá field cũ thì **không**.

### 2.3. Không thêm Selenium / Playwright / Puppeteer

Chỉ dùng: `requests`, `re`, `json`, `tkinter`, `openpyxl`, thư viện chuẩn Python.
Lý do: app phải là **1 file exe nhẹ**, chạy được trên máy khách không cài gì.
Thêm browser automation = exe phình 200MB+ = không giao được cho khách.

### 2.4. Không hardcode `doc_id` GraphQL

`doc_id` của Facebook đổi liên tục (vài tuần/lần). Nếu cần dùng GraphQL thì phải cho
truyền qua config, **không được viết cứng trong code**.

### 2.5. Cookie là dữ liệu nhạy cảm

Cookie được lưu ở `%APPDATA%\HGUidTool\config.json` (máy người dùng).
**TUYỆT ĐỐI KHÔNG** gửi cookie lên bất kỳ server nào không phải `facebook.com`.
**TUYỆT ĐỐI KHÔNG** thêm telemetry, analytics, "phone home", crash report.

### 2.6. Không phá chức năng đang chạy

Trước khi sửa, chạy `docs/05-TEST.md`. Sau khi sửa, chạy lại. Không được để
một tính năng mới làm hỏng tính năng cũ.

### 2.7. Không chắc thì HỎI, không được đoán

Nếu yêu cầu của người dùng mơ hồ (ví dụ: "sửa cái ID cho đúng"), **hỏi lại 1 câu**
kèm 2-3 lựa chọn cụ thể. Đoán sai rồi làm lại tốn thời gian hơn nhiều.

---

## 3. Bản đồ file — đọc file nào khi nào

| File | Khi nào đọc | Nội dung |
|---|---|---|
| `CLAUDE.md` | **Luôn luôn, đầu tiên** | Luật gốc (file này) |
| `docs/01-ID-FACEBOOK.md` | Khi làm gì liên quan ID | Từ điển ID: loại nào là gì, lấy ở đâu |
| `docs/02-KIEN-TRUC-CODE.md` | Khi sửa code | Hàm nào làm gì, luồng chạy |
| `docs/03-COOKIE-VA-BI-CHAN.md` | Khi sửa phần cookie/proxy | Cookie, login wall, cách chẩn đoán |
| `docs/04-BUILD.md` | Khi build lại exe | Lệnh build, đóng gói zip |
| `docs/05-TEST.md` | Trước và sau khi sửa | Checklist test + fixture |
| `TASKS.md` | Khi bắt đầu làm việc | Việc đang làm, việc xong, tiêu chí nghiệm thu |
| `PROMPTS.md` | Khi cần prompt mẫu | Prompt copy-paste cho Claude |

**Đừng đọc hết cả bộ một lúc.** Đọc `CLAUDE.md` + file đúng chủ đề là đủ.

---

## 4. Quy trình làm việc bắt buộc (5 bước)

```
B1. Đọc CLAUDE.md + file docs liên quan + TASKS.md
B2. Chạy test gốc (docs/05-TEST.md) → ghi lại kết quả ĐANG ĐÚNG
B3. Nêu kế hoạch 3-5 dòng → chờ người dùng OK (nếu là thay đổi lớn)
B4. Sửa code → chạy lại test → so sánh với B2
B5. Báo cáo: đã đổi gì, test nào đã chạy, còn gì chưa verify
```

**Không được nhảy cóc B2.** Không biết trước đó đúng hay sai thì không biết mình
vừa làm hỏng cái gì.

---

## 5. "Xong" nghĩa là gì (Definition of Done)

Một thay đổi chỉ được coi là **XONG** khi thoả **hết** các điều sau:

- [ ] `python -m py_compile hguid.py` không lỗi
- [ ] Test trong `docs/05-TEST.md` chạy pass (đặc biệt test Post ID)
- [ ] Không đổi tên field output (mục 2.2)
- [ ] Đã build lại exe **nếu** thay đổi ảnh hưởng người dùng cuối
- [ ] Đã ghi vào `TASKS.md` (làm gì, ngày nào)
- [ ] Báo rõ với người dùng: **cái gì đã test, cái gì CHƯA test**

> Nếu chưa test được trên Windows thật → **phải nói rõ "chưa verify trên Windows"**.
> Không được nói "đã xong" khi chưa chạy thử.

---

## 6. Tự kiểm tra trước khi trả lời (bắt buộc)

Trả lời xong, đọc lại và tự hỏi:

1. Mình có vô tình đổi Post ID thành UID (hoặc ngược lại) không?
2. Mình có thêm thư viện nặng nào không?
3. Mình có làm hỏng chức năng cũ nào không?
4. Mình có nói "đã test" trong khi chưa chạy test không?
5. Nếu người dùng đọc code của mình sau 3 tháng, họ có hiểu không?

Có câu nào trả lời "không ổn" → sửa lại trước khi gửi.

---

## 7. Giới hạn đã biết (đừng cố "sửa" mấy cái này)

| Giới hạn | Vì sao | Cách xử lý đúng |
|---|---|---|
| IP datacenter bị Facebook chặn | FB chặn theo IP, không phải lỗi code | Dùng cookie + IP dân dụng, hoặc tab DÁN HTML |
| Không verify được Post ID bằng API | Ad Library không có endpoint công khai tra theo post | Hiển thị "Độ tin cậy" thay vì bịa kết quả |
| Không lấy được ID khi bài ở chế độ riêng tư | Không có quyền xem | Báo `LOGIN_WALL` / `NOT_FOUND` rõ ràng |
| `doc_id` GraphQL thay đổi | FB đổi liên tục | Truyền qua config, có fallback |

**Nếu người dùng yêu cầu vượt mấy giới hạn này** → giải thích đúng bản chất
(không phải "làm được nhưng không muốn"), và đề xuất phương án thay thế.

---

## 8. Ngôn ngữ & phong cách

- Code: **comment tiếng Việt**, tên biến tiếng Anh.
- Giao diện: **tiếng Việt**, thân thiện, không dùng từ chuyên môn khi không cần.
- Báo cáo cho người dùng: tiếng Việt, ngắn, nói rõ **cái gì đã làm / cái gì chưa**.
- Không hứa hẹn ("sẽ chạy 100%") khi chưa test.
