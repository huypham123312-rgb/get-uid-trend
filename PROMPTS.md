# PROMPTS.md — PROMPT MẪU CHO CLAUDE

> Copy nguyên khối, dán vào Claude (Claude Code / claude.ai / Antigravity).
> Mỗi prompt đã bao gồm luật dự án — không cần giải thích thêm.

---

## CÁCH DÙNG

1. Mở thư mục dự án trong Claude Code (hoặc upload cả thư mục lên claude.ai).
2. Chọn prompt phù hợp bên dưới.
3. Thay phần `[...]` bằng nội dung của bạn.
4. Dán và Enter.

> **Luôn bắt đầu bằng Prompt 1** nếu là lần đầu làm việc với Claude.
> Nó giúp Claude nạp đúng ngữ cảnh và tự phát hiện chỗ hiểu sai.

---

## PROMPT 1 — NẠP NGỮ CẢNH (chạy đầu tiên)

```
Bạn đang làm việc với dự án HGUidTool — app Windows lấy Post ID / UID từ link Facebook.

TRƯỚC KHI LÀM BẤT CỨ ĐIỀU GÌ, hãy đọc theo đúng thứ tự:
1. CLAUDE.md            (luật dự án)
2. docs/01-ID-FACEBOOK.md  (từ điển ID — quan trọng nhất)
3. docs/02-KIEN-TRUC-CODE.md (bản đồ code)
4. TASKS.md             (đang ở đâu)

Sau khi đọc xong, KHÔNG sửa gì cả. Trả lời đúng 5 câu sau, ngắn gọn:

1. Post ID và UID khác nhau thế nào? Cho ví dụ.
2. App dùng Post ID để làm gì, UID để làm gì?
3. Hàm nào quyết định "đâu là Post ID"? Điểm cộng 130 dùng để làm gì?
4. Vì sao không được dùng Selenium?
5. Hàm cookie_ok() phải trả về mấy giá trị, vì sao?

Nếu câu nào bạn không chắc → ghi "KHÔNG CHẮC" thay vì đoán.
```

> Prompt này giúp phát hiện sớm nếu Claude hiểu sai. Nếu nó trả lời sai câu 1 hoặc 3
> → **đừng giao việc**, sửa lại ngữ cảnh trước.

---

## PROMPT 2 — THÊM TÍNH NĂNG

```
Dự án HGUidTool (đọc CLAUDE.md trước nếu chưa đọc).

YÊU CẦU: [mô tả tính năng bạn muốn]

RÀNG BUỘC BẮT BUỘC:
- Không đổi tên field output (uid, post, post_conf, post_source, post_alts, ...)
- Không thêm thư viện nặng (Selenium/Playwright/Puppeteer cấm)
- Mọi thao tác mạng phải chạy trong threading.Thread, kết quả đẩy qua queue
- Không dùng emoji trong text nút bấm (hiện ô vuông trên Windows)
- Giữ tương thích chế độ CLI (--html, --json, --file, --out)

QUY TRÌNH:
1. Nêu kế hoạch 3-5 dòng (sửa file nào, thêm hàm nào)
2. Chờ tôi OK
3. Sửa code
4. Chạy: python -m py_compile hguid.py
5. Chạy test trong docs/05-TEST.md mục 3
6. Báo cáo: đã đổi gì / test nào đã chạy / còn gì chưa verify

Không được nói "đã xong" nếu chưa chạy test.
```

---

## PROMPT 3 — SỬA LỖI

```
Dự án HGUidTool (đọc CLAUDE.md trước nếu chưa đọc).

LỖI: [mô tả hiện tượng]
CÁCH TÁI HIỆN: [các bước]
KỲ VỌNG: [đúng ra phải thế nào]
THỰC TẾ: [đang ra thế nào]

QUY TRÌNH BẮT BUỘC:
1. Chạy test gốc (docs/05-TEST.md) và ghi lại kết quả ĐANG ĐÚNG
2. Nêu GIẢ THUYẾT nguyên nhân (tối đa 3 cái), xếp theo khả năng
3. Kiểm chứng từng giả thuyết bằng test nhỏ — đừng sửa mò
4. Sửa đúng chỗ
5. Chạy lại TOÀN BỘ test, so sánh với bước 1
6. Báo cáo: nguyên nhân thật / đã sửa gì / có ảnh hưởng gì khác không

CẤM:
- Sửa lan man nhiều chỗ cùng lúc
- Nói "chắc là do..." mà không kiểm chứng
- Bỏ qua test hồi quy
```

---

## PROMPT 4 — REVIEW CODE

```
Dự án HGUidTool. Đọc CLAUDE.md trước.

Hãy review file hguid.py và trả lời theo cấu trúc sau:

## 1. Lỗi tiềm ẩn (nghiêm trọng)
Liệt kê từng lỗi: dòng nào / vì sao nguy hiểm / cách sửa.
Chỉ nêu lỗi THẬT, không liệt kê cho có.

## 2. Rủi ro hồi quy
Chỗ nào dễ hỏng nhất nếu sửa? Test nào bảo vệ chỗ đó?

## 3. Vấn đề hiệu năng
Có chỗ nào chậm bất thường? (đặc biệt regex trên HTML lớn)

## 4. Bảo mật
Cookie có bị lộ không? Có chỗ nào gửi dữ liệu ra ngoài không?

## 5. Đề xuất (tối đa 3, xếp theo giá trị/công sức)
Mỗi đề xuất: làm gì / được gì / tốn bao lâu.

KHÔNG sửa code. Chỉ báo cáo.
```

---

## PROMPT 5 — GIẢI THÍCH CODE

```
Dự án HGUidTool. Đọc CLAUDE.md trước.

Giải thích cho tôi đoạn code sau, dùng tiếng Việt dễ hiểu:

[chọn 1]
a) Toàn bộ luồng chạy từ lúc bấm nút đến lúc ra kết quả
b) Hàm build() và cách nó chọn Post ID
c) Hàm extract() và 3 tầng bóc ID
d) Hàm cookie_ok() và cách nó kiểm tra đăng nhập

Yêu cầu:
- Dùng ví dụ số liệu thật
- Không dùng từ chuyên môn mà không giải thích
- Cuối cùng: 3 câu hỏi kiểm tra để tôi tự xem mình hiểu chưa
```

---

## PROMPT 6 — BUILD & ĐÓNG GÓI

```
Dự án HGUidTool (đọc CLAUDE.md + docs/04-BUILD.md).

Build lại exe và đóng gói zip bản [1.x] để giao khách.

Các bước:
1. Tăng APP_VER trong hguid.py
2. Build theo docs/04-BUILD.md
3. Smoke test: GetUID-TREND.exe --html test/fixture1.html --json
4. Đóng gói zip theo cấu trúc trong docs/04-BUILD.md mục 5
5. KIỂM TRA: zip KHÔNG được chứa config.json (cookie thật), __pycache__, .pyc
6. Cập nhật TASKS.md (mục "Đã xong" + nhật ký thay đổi)

Báo cáo lại: danh sách file trong zip + kích thước + những gì đã test.
```

---

## PROMPT 7 — THÊM MỘT LOẠI LINK MỚI

```
Dự án HGUidTool (đọc CLAUDE.md + docs/01-ID-FACEBOOK.md).

Link Facebook dạng sau đang KHÔNG lấy được ID:

[link mẫu]

Yêu cầu:
1. Xác định link này thuộc loại nào (reel/video/post/photo/share)
2. ID cần lấy là gì (Post ID hay Video ID hay cái khác)
3. Thêm pattern vào URL_PATTERNS — ĐÚNG THỨ TỰ (cụ thể trước, chung sau)
4. Thêm URL vào candidates() nếu cần thử endpoint khác
5. Viết test case vào docs/05-TEST.md mục 3
6. Chạy lại toàn bộ test

Lưu ý: pattern chung đứng trước pattern cụ thể sẽ làm hỏng các loại link khác.
```

---

## MẸO DÙNG PROMPT

| Tình huống | Nên làm |
|---|---|
| Claude trả lời chung chung | Thêm: "trích dẫn tên hàm + số dòng cụ thể" |
| Claude sửa lung tung | Thêm: "chỉ sửa 1 chỗ, không refactor" |
| Claude nói "đã xong" mà chưa test | Thêm: "dán output của lệnh test vào câu trả lời" |
| Claude hiểu sai Post ID/UID | Dán lại nguyên mục 2.1 của `CLAUDE.md` |
| Muốn Claude tự kiểm tra | Thêm: "trước khi trả lời, tự hỏi 5 câu ở mục 6 CLAUDE.md" |
