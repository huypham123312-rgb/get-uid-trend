# TASKS.md — TRẠNG THÁI CÔNG VIỆC

> **Mỗi lần sửa code, cập nhật file này.** Đây là bộ nhớ của dự án.
> Người dùng (và AI) đọc file này để biết "đang ở đâu", không cần hỏi lại.

---

## TRẠNG THÁI HIỆN TẠI

| Mục | Giá trị |
|---|---|
| Phiên bản | **1.2** |
| Ngày phát hành | 21/12/2025 |
| Nền tảng | Windows 10/11 (64-bit) |
| Ngôn ngữ | Python 3.12 + Tkinter |
| Đóng gói | PyInstaller onefile |
| Trạng thái | ✅ Ổn định — đã test offline, **chưa verify với Facebook thật từ IP datacenter** |

---

## ĐÃ XONG

### v1.7 — 21/12/2025 — 🐞 Page/Owner trả nhầm danh tính phiên đăng nhập

Chủ báo: quét link trang cá nhân của người khác thì cột Page/Owner ra sai, nhưng quét
trang của chính mình lại ra đúng. Chính cái "đúng" đó là manh mối.

- **Nguyên nhân:** mọi trang Facebook đều nhúng danh tính của *phiên đang duyệt*
  (`viewerID`, `qeid`, `accountId`, `ACCOUNT_ID`, `USER_ID`, `actorID`, `actorId`) và
  `delegate_page_id` — danh sách page mà phiên đó được quyền quản lý. `build()` lấy
  mấy khoá này làm owner, nên quét trang người khác lại ra danh tính của chính mình;
  quét trang của mình thì "đúng" chỉ vì hai thứ tình cờ trùng nhau.
- **Sửa:** các khoá đó nay chỉ bóc ra **để loại trừ**; `delegate_page_id` bị gỡ khỏi
  nguồn owner. Với link tên tuỳ chỉnh thì đáp án là `userID` — nhưng khoá này **đổi
  nghĩa theo loại trang**: ở `/tencuaban` nó là trang đang xem (giá trị đầu), ở trang
  reel nó lại là phiên đang duyệt. Nên phải xử lý tách theo `kind`.
- Link trang không có Post ID là **đúng** (trang không phải bài viết). Trạng thái không
  còn báo "Không lấy được" khi thật ra đã lấy được Page ID.

#### ⛔ ĐÃ THỬ VÀ HOÀN TÁC: nới regex đọc tên khoá

`extract()` lấy tên khoá bằng `re.search(r'"(...)"', seg)` trong khi `RE_ID` ngay trên
lại cho phép dạng escaped `\"key\"`. Hệ quả thật: khoá nào Facebook ghi escaped thì
khớp `RE_ID` nhưng **không đọc được tên → ID bị vứt im lặng**, nên trang reel có
`page_id` mà `extract()` trả rỗng.

Cho hai regex khớp nhau **nghe rất hợp lý nhưng gây hồi quy nặng**: nó thả thêm hàng
loạt ID vào tập ứng viên làm `rank_post_ids` chọn sai Post ID — reel ra
`122115263780366171` thay vì `1128579363552114` (số chủ đã xác nhận dán được vào trình
quảng cáo). **Đã hoàn tác**, để lại cảnh báo ngay trên dòng code đó.

⚠️ Vì vậy **reel hiện để Page/Owner TRỐNG** thay vì trả số sai như trước. Muốn lấy lại
thì phải sửa bộ xếp hạng trước rồi mới nới regex, và đo lại trên link thật.

⚠️ Bài học: 10/10 test vẫn xanh suốt cả hai lần hỏng, vì test dựng `ids` bằng tay nên
không phản ánh HTML thật. Đụng `extract()` hay `rank_post_ids` thì **bắt buộc chạy lại
trên link thật có cookie**, đừng tin mỗi test.

### v1.6 — 21/12/2025

- [x] **Sửa lệch cột:** `tv.column` đặt `anchor="w"` cho ô nhưng `tv.heading` mặc định
      căn GIỮA → tiêu đề không thẳng hàng với dữ liệu. Nay heading cũng `anchor="w"`.
- [x] **Page/Owner chép được như Post ID:** cùng ký hiệu ⧉, bấm ô là chép, nháy
      "✓ ĐÃ CHÉP" đúng ô vừa chép, thêm mục chuột phải. `nhay_da_chep()` nhận tên cột
      thay vì mặc định chỉ số 2.

### v1.5 — 21/12/2025 — ✅ cập nhật tự động ĐÃ CHẠY THẬT

- [x] **Sửa nốt 2 nguyên nhân làm cập nhật kẹt**, chỉ lộ khi chạy thật từ bản 1.3:
      • Tiến trình **con mồ côi** sống lâu hơn cửa sổ, giữ khoá `.exe` → thử `move`
        40 lần cũng vô ích. Nay `.bat` chạy `taskkill /F /IM` trước khi đổi file.
      • `root.destroy()` làm bootloader PyInstaller đi dọn `_MEI...`, dọn không được
        thì bật hộp **"Failed to remove temporary directory"** và **dừng ở đó** → app
        không thoát hẳn, file khoá mãi. Nay thoát bằng `os._exit(0)`, bỏ qua dọn dẹp.

- [x] **Nghiệm thu đầu-cuối trên exe thật:** build một bản `APP_VER=1.0` (code mới),
      chạy, bấm nút cập nhật → nó tự tải, kiểm SHA-256, thay file, mở lại.
      File từ **14.490.369 bytes (1.0)** thành **14.487.816 bytes**, SHA-256
      `d759cfe3…` **khớp đúng bản 1.5 trên GitHub**.

      ⚠️ **Bài học đo đạc:** lần đo đầu tôi kết luận "thất bại" vì chỉ đợi ~75 giây.
      Luồng này cần: tải ~14 MB + `taskkill` + chờ nhả khoá + mở lại — đo quá sớm là
      kết luận sai rồi đi sửa thứ không hỏng. Đợi đủ, hoặc kiểm bằng SHA-256 của file.

      ⚠️ Không test được bằng cách gửi click tự động khi **máy đang khoá màn hình** —
      `SetCursorPos` vẫn báo đúng toạ độ nhưng input không tới app.

### v1.4 — 21/12/2025

- [x] **Nút "Kiểm tra cập nhật" LUÔN hiện** ở góc trên bên phải.
      v1.3 chỉ hiện nút khi có bản mới — chủ mở app không thấy gì nên tưởng tính năng
      không có. Nay nút luôn ở đó: không có bản mới thì báo "Đang dùng bản mới nhất".

### v1.3 — 21/12/2025

- [x] **Tự cập nhật từ GitHub Releases** (chủ yêu cầu, làm theo mẫu `convert file` —
      app đó dùng `tauri-plugin-updater`, Python/Tkinter không có thứ tương đương nên
      tự viết).

      Luồng: mở app → thread nền hỏi `releases/latest` → tag mới hơn `APP_VER` thì
      hiện nút → bấm → tải kèm % tiến độ → **kiểm SHA-256** → `.bat` thay file rồi
      mở lại app.

      Chốt an toàn (**đã test thật cả hai**): hash lệch → xoá file tải về, không cài;
      bản phát hành thiếu `.sha256` → từ chối cài. Lỗi khi *kiểm tra* cập nhật thì im
      lặng — hỏng mạng không được làm phiền người dùng.

      `_ver_tuple()` so sánh bằng tuple số nguyên, không so chuỗi: `"1.10" < "1.9"`
      nếu so chuỗi.

- [x] **🐞 `--onefile` chạy HAI tiến trình — bẫy làm hỏng cập nhật trong im lặng**
      Bản `.bat` đầu tiên đợi PID tiến trình cha thoát rồi mới `move`. Chạy thử thật
      trong thư mục tạm: **`move` thất bại** vì tiến trình con còn giữ khoá `.exe`,
      mà `.bat` không kiểm mã lỗi nên vẫn `start` + tự xoá → người dùng thấy app mở
      lại bình thường, vẫn bản cũ. Sửa: bỏ hẳn việc theo dõi PID, thử `move` lại mỗi
      2 giây tối đa 40 lần; quá hạn thì in đường dẫn file đã tải để chép tay.
      Đo lại sau khi sửa: đổi file **thành công**. Chi tiết ở `docs/04-BUILD.md`.

### v1.2 — 21/12/2025

- [x] **🐞 LỖI GỐC THẬT: reel trả Video ID — bản vá `POST_KEYS` KHÔNG đủ**

      Chủ test có cookie, báo 2 link vẫn ra sai. Chạy lại chính 3 link đó bằng cookie
      trong `config.json` (`cfg_load()`, không in ra) thì thấy nguyên nhân:
      **Facebook nhét cả video id lẫn post id thật vào CÙNG khoá `post_id`.**

      ```
      /reel/9900112233445566  post_id = [9900112233445566, 7788990011223344, ...]
      /reel/9911223344556677  post_id = [7766554433221100, 9911223344556677, ...]
      ```

      Nên lọc theo tên khoá là vô dụng — số trên link vẫn thuộc khoá bài, vẫn +130,
      vẫn thắng; ID đúng rơi xuống `post_alts` (đúng chỗ chủ tìm thấy nó).

      Sửa: `rank_post_ids()` **PHẠT** `score -= OID_BONUS` cho ID trùng số trên link
      khi `kind` là reel/video và trang có ID bài khác (`co_bai_khac_oid`).
      `confidence_of()` không bao giờ trả "Chắc chắn" cho reel/video.
      Đo lại 3 link thật: **cả 3 ra đúng số chủ cần.**

- [x] **Link `/share/...` giờ quét được**
      Trước chỉ thử 1 URL: lúc dựng danh sách endpoint còn chưa biết nó là reel.
      Nay sau khi theo redirect biết loại thật thì bổ sung endpoint của loại đó vào
      hàng đợi. `share/r/AbC123XyZ9/` → `7766554433221100` (2 URL đã thử).

- [x] **Đưa ID dự phòng ra ngoài cho dễ copy** (chủ yêu cầu), rồi **BỎ cột** theo
      phản hồi tiếp theo: cột dài làm bảng rối, mà ID dự phòng nay hiếm dùng vì cột
      Post ID đã ra đúng số. Đường copy giữ lại ở menu chuột phải, cửa sổ Xem chi tiết
      và cột trong file Excel/CSV. Bảng về **8 cột** như cũ. Hàm chung `alts_text()`.

- [x] **Ký hiệu ⧉ trong ô Post ID** (chủ yêu cầu) — báo cho người dùng biết bấm được.
      Chỉ là CHỮ trong ô; `copy_post()` và `_row()` đọc số từ `state["rows"]` nên ký
      hiệu không bao giờ lọt vào clipboard hay file Excel/CSV (có test chốt).

      Đã đo 8 ứng viên trên Treeview Windows trước khi chọn — ảnh chụp cho thấy
      **không cái nào ra ô vuông**, nhưng khác nhau nhiều về độ rõ:
      `U+29C9 ⧉` rõ nhất và đúng nghĩa (hai hình vuông chồng nhau) → chọn cái này.
      ⛔ `U+2750 ❐` vẽ ra **đúng một ô vuông** — dùng là người dùng tưởng lỗi font.
      `U+1F4CB 📋` hiện được nhưng nhỏ và xám, khó nhận trong bảng.

- [x] **Chép nhanh Post ID** (chủ yêu cầu) — 3 đường:
      • **Bấm thẳng vào ô cột Post ID là chép luôn** (Treeview không nhét được nút vào
        trong ô, nên đây là cách nhanh nhất). Bấm đúp ở cột đó không mở Xem chi tiết nữa.
      • Nút **"Copy Post ID dòng chọn"** ở thanh dưới.
      • Nút "Copy tất cả Post ID" như cũ.

- [x] **Đổi nhãn "dán Ad Library" → "dán vào trình ads"** (chủ yêu cầu) ở cột bảng,
      HEADERS file xuất, menu chuột phải, thanh trạng thái, hướng dẫn trong app và
      `HUONG-DAN-NHANH.txt`. Giữ nguyên nút "Mở Ad Library" và khoá dict
      `links["Ad Library (theo page)"]` — đổi hai chỗ đó sẽ làm hỏng nút mở trang.

- [x] **🐞 Thanh nút dưới bảng bị đẩy khuất ở cỡ cửa sổ mặc định**
      Phát hiện khi chụp màn hình kiểm: phải phóng to cửa sổ mới thấy hàng nút.
      Nguyên nhân: `res_wrap` (bảng) pack trước với `expand=True` nên nuốt hết chỗ
      còn lại. Sửa bằng `exp.pack(side="bottom", before=res_wrap)` — thanh nút luôn
      được cấp chỗ, bảng tự co. Lỗi có sẵn từ bản cũ, nhưng nay mới lộ vì nút
      "Copy Post ID dòng chọn" là thứ hay dùng.

      ⚠️ Test case 1 ở `05-TEST.md` **đã phải sửa**: bản cũ khẳng định reel thì
      Post ID = số trên link, dữ liệu thật bác bỏ. Thêm case 1b, 8, 9 ghim ca thật.

- [x] **Bỏ hẳn cửa sổ cmd đen khi mở app** (chủ yêu cầu)

      Bản 1.1 build `--console` rồi giấu bằng `hide_console()` — không đủ, vì `--onefile`
      phải giải nén ~14 MB trước khi code Python chạy nên cửa sổ đen vẫn **nháy vài giây**.
      Nay build `--windowed`. Kiểm chứng bằng PE subsystem: **1.2 = 2 (GUI)**, 1.1 = 3 (Console).

      Bù lại hai thứ `--console` đang gánh:
      • Chế độ CLI → thêm `attach_console()` mượn console của cmd đã gõ lệnh
        (`AttachConsole(-1)`). Đã smoke test: `GetUID-TREND.exe --html ... --json` vẫn in ra.
      • Traceback khi lỗi → `_excepthook` ghi thêm vào `%APPDATA%\HGUidTool\error.log`
        (hộp thoại Tkinter thì vốn đã có sẵn từ trước).
      • `_fix_stdio()` đổi `sys.stdout/stderr` None → devnull, nếu không mọi `print()`
        ném `AttributeError` giữa chừng khi chạy windowed.

      🐞 Bản vá đầu của `attach_console()` mở `CONOUT$` vô điều kiện → từ cmd thật,
      `... --json > file` sẽ đẩy kết quả ra màn hình và file rỗng. Đã sửa: thoát sớm
      khi `sys.stdout` khác None. Chi tiết + cách kiểm ở `docs/04-BUILD.md`.

      Đã test trên exe đã build: PE subsystem = **2 (GUI)** · CLI `--html` in ra đủ ·
      `> ket-qua.json` nhận 1165 byte JSON hợp lệ · link reel thật (không cookie) ra
      `post_conf = "Trung bình (sai thì thử ID khác)"`, `post_source = "video"` —
      đúng hành vi mới, không còn hứa "Chắc chắn".
      GUI: đã chụp màn hình kiểm — tiêu đề `v1.2`, 3 tab, bảng 8 cột, hướng dẫn mới
      hiển thị đủ, **không ô vuông** nào (`▸ ✔ ✖ • → 📋 🔗 🔍` đều ra đúng glyph).

- [x] **🐞 Sửa lỗi nặng: reel trả Video ID thay vì Post ID, lại gắn nhãn "Chắc chắn"**

      Ca thật: link `/reel/9900112233445566`, Post ID đúng là `7788990011223344`.
      App cũ chọn số trên link (điểm 218 so với 100) → dán vào trình quảng cáo không ra bài.
      Số đúng vẫn nằm trong `post_alts` nhưng người dùng không mở ra xem vì tin nhãn "Chắc chắn".

      Sửa: thêm hằng `POST_KEYS`; `rank_post_ids()` chỉ cộng `OID_BONUS` khi khoá thuộc
      `POST_KEYS` **hoặc** trang không bóc được khoá bài nào. `confidence_of()` nhận thêm
      `kind`, hạ nhãn reel/video-lấy-từ-link xuống "Trung bình".
      **Giữ nguyên `OID_BONUS = 130`** — giảm nó sẽ làm link permalink thua bài gợi ý.

- [x] **Viết lại tab HƯỚNG DẪN** (`HELP_TEXT`, 71 → 195 dòng)

      Thêm: cảnh báo link reel kèm ca thật · mục 1 so sánh **có cookie vs không
      cookie** từng trường (Post ID, UID, Page, Ad Archive, trạng thái) · mục 2 lấy
      cookie 8 bước + 5 dấu hiệu dán nhầm chỗ · mục 3 liệt kê **đủ 6 thông báo** của
      nút Kiểm tra cookie kèm cách xử lý từng ca · mục 6 cấu hình khuyến nghị theo
      số link. Bỏ số phiên bản khỏi tiêu đề (tiêu đề cửa sổ đã hiện `APP_VER`).

      ⛔ **Gỡ câu SAI ở mục MẸO cũ:** *"Link reel/video: Post ID = ID trên link,
      chắc chắn đúng"* — đúng cái lỗi vừa vá ở trên.

      ⚠️ Ô hướng dẫn dùng font `Segoe UI` (font tỉ lệ) + `wrap="word"` → **không vẽ
      bảng kẻ khung được**, chữ lệch hàng và bị bẻ dòng. Đã chuyển hết sang danh sách
      thụt lề, mọi dòng ≤ 80 ký tự. Đừng thêm bảng `┌─┬─┐` vào đây.

      `HUONG-DAN-NHANH.txt` thêm khối reel + cấu hình khuyến nghị gọn.

      Đã test: `py_compile` sạch · `build()` **7/7 case** (thêm case 5–6 cho ca reel, case 7
      ghim permalink vẫn thắng bài gợi ý) · fixture1 + loginwall khớp kỳ vọng mục 1.
      **Chưa test:** GUI trên Windows thật, và chưa chạy với Facebook thật (máy dev thiếu
      `requests`, chỉ chạy được chế độ `--html` offline).

### v1.1 — 21/12/2025

- [x] **Tách rõ Post ID khỏi UID**
      Thêm cột `Post ID (dán Ad Library)` đứng riêng, `UID (page_post)` đứng riêng.
      Người dùng không phải tự tách số nữa.
- [x] **Thêm cột "Độ tin cậy"**
      4 mức: Chắc chắn (từ link) / Cao / Trung bình / Thấp.
- [x] **Xếp hạng Post ID** (`rank_post_ids`)
      Ưu tiên `top_level_post_id` > `post_id` > `story_fbid` > `video_id`;
      cộng 130 điểm nếu ID trùng link.
- [x] **Danh sách ID dự phòng** (`post_alts`)
      Cửa sổ "Xem chi tiết" hiện các ID khác để thử nếu ID chính sai.
- [x] **Menu chuột phải mới**: Copy Post ID / Copy UID / Copy link / Mở Ad Library / Xem chi tiết.
- [x] **Nút "Copy tất cả Post ID"** — copy cả cột, dán thẳng vào Ad Library.
- [x] **Sửa lỗi kiểm tra cookie treo**
      Nguyên nhân: so sánh `"c_user=" in r.text` (sai) + thiếu `try/except` trong luồng nền.
      Đã viết lại `cookie_ok()` trả 3 giá trị và luôn có kết quả.
- [x] **Thông báo lỗi cookie rõ ràng**: thiếu c_user / sai định dạng / hết hạn / checkpoint / mạng.
- [x] **Cột Excel/CSV mới**: Post ID, Độ tin cậy.
- [x] **Bỏ emoji khỏi nút bấm** (hiện ô vuông trên Windows).
- [x] **Bộ tài liệu cho AI**: `CLAUDE.md`, `docs/01` → `docs/05`, `PROMPTS.md`, `AGENTS.md`.

### v1.0 — 20/12/2025

- [x] Bóc ID từ HTML: regex + parse JSON nhúng + meta tag + `feedback_id` base64.
- [x] Thử nhiều endpoint: www / m / mbasic / video.php / plugin.
- [x] Theo redirect cho link `/share/...`.
- [x] GUI Tkinter: nhập link, cookie, proxy, luồng, delay.
- [x] Xuất CSV / Excel.
- [x] Chế độ CLI: `--html`, `--json`, `--file`, `--out`.
- [x] Tab DÁN HTML (chạy offline, không bị chặn).
- [x] Ẩn cửa sổ console khi chạy exe.

---

## ĐANG LÀM

*(trống)*

---

## CHỜ LÀM (có tiêu chí nghiệm thu)

### P1 — Ưu tiên cao

#### [ ] Kiểm tra Post ID ngay trong app (không cần mở trình duyệt)
**Vấn đề:** Người dùng vẫn phải dán thử vào Ad Library để biết đúng/sai.

**Hướng làm:** thêm nút "Kiểm tra Post ID" → `GET https://www.facebook.com/ads/library/?id={post}`
→ đọc xem có kết quả hay "Không tìm thấy".

**Tiêu chí nghiệm thu:**
- [ ] Có nút, chạy trong luồng nền (không treo GUI)
- [ ] Post ID đúng → báo "Tìm thấy"; sai → "Không tìm thấy"
- [ ] Bị chặn → báo rõ "Không kiểm tra được (bị chặn)", **không** báo sai là "không tìm thấy"
- [ ] Có timeout ≤ 20s

**Rủi ro:** Ad Library là SPA, HTML có thể không chứa kết quả → cần kiểm tra thực tế trước.

---

#### [ ] Xuất kèm link Ad Library cho từng dòng
**Tiêu chí nghiệm thu:**
- [ ] Thêm cột `Link Ad Library` = `https://www.facebook.com/ads/library/?id={post}`
- [ ] Click được trong Excel (hyperlink thật, không phải text)
- [ ] Không ảnh hưởng cột cũ

---

### P2 — Ưu tiên trung bình

#### [ ] Lưu lịch sử chạy
- [ ] Lưu 500 link gần nhất vào `history.json`
- [ ] Có nút "Xem lịch sử", bấm vào để dán lại vào ô link
- [ ] Không lưu cookie vào history

#### [ ] Cảnh báo trùng lặp
- [ ] Nếu 2 link ra cùng Post ID → đánh dấu vàng
- [ ] Có nút "Bỏ dòng trùng"

#### [ ] Mã hoá cookie khi lưu
- [ ] Dùng `win32crypt` nếu có, fallback plaintext nếu không
- [ ] Không làm hỏng khả năng chạy trên máy sạch

---

### P3 — Cân nhắc

#### [x] Bản macOS — đã có đường build, 30/12/2025
~~Cần máy Mac thật để build `.app`. **Chưa có** → chưa làm.~~

Giải được mà **không cần mua máy Mac**: repo công khai nên dùng **runner macOS của
GitHub Actions** (miễn phí). Xem `docs/04-BUILD.md` mục "Bản macOS".

**Đã chạy thật 30/12/2025** (`workflow_dispatch` nhắm tag `v1.7`, run `52785751526`):

- [x] Workflow xanh toàn bộ bước — **build chỉ 46 giây**, phần lâu là chờ runner macOS
      xếp hàng (~25 phút lúc đó). Chờ lâu là chuyện thường, không phải lỗi.
- [x] `GetUID-TREND-macos.zip` (13,1 MB) + `.sha256` tự đính vào release v1.7
- [x] Gói chứa `.app` bundle hợp lệ: `Contents/MacOS/GetUID-TREND`, `Info.plist`,
      `_CodeSignature` — 441 mục
- [x] Bộ cập nhật chọn đúng cặp file: Windows lấy `.exe`+`.exe.sha256`, macOS lấy
      `.zip`+`.zip.sha256`, **không lẫn sang nhau** dù release có đủ 4 file
- [x] Tải thật bản macOS: 13.814.548 byte, **SHA-256 khớp**
- [ ] **Còn lại:** mở `.app` trên máy Mac thật — quét link, nhập cookie, xem bảng.
      Không ai trong dự án có máy Mac nên bước này chờ người dùng.

⚠️ App **chưa ký số**: lần đầu mở trên Mac bị Gatekeeper chặn, phải chuột phải → Open →
Open. Ký số cần tài khoản Apple Developer 99 USD/năm. Đã ghi trong README.

#### [ ] Đa ngôn ngữ (Việt / Anh)
Chỉ làm khi có người dùng nước ngoài thực sự cần.

---

## NHỮNG THỨ KHÔNG LÀM (và lý do)

| Yêu cầu | Lý do từ chối |
|---|---|
| Dùng Selenium/Playwright | Exe phình 200 MB+, không giao khách được |
| Bypass checkpoint Facebook | Không khả thi về kỹ thuật, và dễ mất tài khoản người dùng |
| Tự động đăng nhập bằng user/pass | Rủi ro bảo mật cao, Facebook chặn bằng 2FA |
| Gửi cookie lên server để "xử lý hộ" | Vi phạm bảo mật nghiêm trọng |
| Cam kết "100% lấy được mọi link" | Không trung thực — FB chặn là chuyện thật |

---

## NHẬT KÝ THAY ĐỔI

| Ngày | Phiên bản | Nội dung | Người làm |
|---|---|---|---|
| 20/12/2025 | 1.0 | Bản đầu tiên | — |
| 21/12/2025 | 1.1 | Tách Post ID/UID, sửa cookie, tài liệu AI | — |
| 21/12/2025 | 1.2 | Sửa reel trả Video ID thay Post ID (`POST_KEYS`), viết lại tab HƯỚNG DẪN, bỏ cửa sổ cmd đen | Claude |

---

## GHI CHÚ CHO NGƯỜI TIẾP NHẬN

1. **Đọc `CLAUDE.md` trước.** Luật ở đó không được vi phạm.
2. **Post ID ≠ UID.** Đây là lỗi người dùng gặp nhiều nhất.
3. **Chạy `docs/05-TEST.md` mục 3 trước khi sửa `build()`.**
4. **IP datacenter bị chặn** — đừng cố "sửa" bằng cách đổi user-agent.
5. Có gì không rõ → **hỏi người dùng**, đừng đoán.
