# 04 — BUILD & ĐÓNG GÓI

> App là **1 file exe duy nhất**. Không cần cài Python trên máy khách.

---

## 1. Chuẩn bị (1 lần)

```
pip install pyinstaller requests openpyxl
```

| Gói | Bắt buộc | Dùng để |
|---|---|---|
| `requests` | ✅ | Gọi HTTP |
| `openpyxl` | ⚠️ nên có | Xuất Excel (thiếu thì tự fallback CSV) |
| `pyinstaller` | ✅ | Đóng gói exe |

> `tkinter` có sẵn trong Python bản cài từ python.org.
> Nếu dùng bản Microsoft Store → **không có tkinter**, phải cài lại từ python.org.

---

## 2. Build trên Windows (cách chuẩn)

```bat
cd /d <thư-mục-dự-án>

pyinstaller --onefile --windowed ^
  --name GetUID-TREND ^
  --icon icon.ico ^
  --hidden-import openpyxl ^
  --collect-submodules openpyxl ^
  hguid.py
```

Kết quả: `dist\GetUID-TREND.exe` (~14 MB)

### `--windowed` từ bản 1.2 (trước là `--console`)

Chủ yêu cầu 21/12/2025: **không được có cửa sổ cmd đen** khi mở app.

Bản 1.1 build `--console` rồi gọi `hide_console()` (`ShowWindow(hwnd, 0)`) để giấu đi.
Cách đó **không đủ**: với `--onefile`, bootloader phải giải nén ~14 MB vào thư mục tạm
**trước khi** code Python chạy, nên cửa sổ đen vẫn **nháy lên vài giây** rồi mới biến mất.
Muốn hết hẳn thì phải không tạo console ngay từ đầu.

Hai lý do cũ để giữ `--console` đều đã được bù:

| Lý do cũ | Nay giải quyết bằng |
|---|---|
| Mất traceback khi lỗi | `_excepthook` vốn đã hiện **hộp thoại Tkinter**; bản 1.2 ghi thêm traceback vào `%APPDATA%\HGUidTool\error.log` |
| Mất chế độ CLI | `attach_console()` gọi `AttachConsole(-1)` để mượn console của cmd đã gõ lệnh |

- `attach_console()` phải chạy **trước** `_fix_stdio()` trong `main()`, và chỉ khi
  `len(sys.argv) > 1`. Đảo thứ tự là `print()` ghi vào stdout cũ (None) → mất output.
- 🐞 **`attach_console()` phải thoát sớm khi `sys.stdout` KHÁC None.** Bản vá đầu mở
  `CONOUT$` vô điều kiện, nên khi người dùng chạy
  `GetUID-TREND.exe ... --json > ket-qua.json` từ **cmd thật** thì `AttachConsole(-1)`
  thành công, stdout bị ghi đè bằng console → **kết quả ra màn hình, file rỗng**.
  Có stdout rồi (pipe hoặc file) thì không được đụng vào.
  ⚠️ Git Bash **không tái hiện** được lỗi này: nó không có console Windows thật nên
  `AttachConsole` thất bại và mọi thứ trông vẫn đúng. Muốn kiểm phải chạy từ `cmd.exe`.
  Triệu chứng phụ nhận ra sớm: chuỗi tiếng Việt in ra bị méo (`thử` → `th\xad`).
- `_fix_stdio()` nay đổi `sys.stdout/stderr` **None → devnull**. Exe `--windowed` không
  có stdout; thiếu bước này thì mọi `print()` ném `AttributeError` giữa chừng.
- `hide_console()` **giữ lại**, phục vụ khi chạy thẳng `python hguid.py` từ cmd.

## Bản macOS — build bằng GitHub Actions, KHÔNG build từ Windows

⛔ **PyInstaller không build chéo.** Muốn ra bản macOS thì phải chạy build trên chính
macOS; từ Windows không có cách nào. Đây là lý do mục "Bản macOS" treo ở P3 suốt.

✅ Cách đang dùng: **runner macOS của GitHub Actions** (miễn phí vì repo công khai) —
`.github/workflows/build-macos.yml`. Không cần mua máy Mac.

```bash
# Phat hanh ban moi: tao release cho Windows nhu cu, roi day tag
git tag v1.8 && git push origin v1.8
```

Workflow tự: build `.app` → `ditto` đóng thành `GetUID-TREND-macos.zip` → tính SHA-256
→ `gh release upload` đính vào release của **đúng tag đó**. Chạy tay được ở tab Actions
(`workflow_dispatch`, nhập tag).

| Điểm khác Windows | Vì sao |
|---|---|
| Không truyền `--icon` | `icon.ico` là định dạng Windows; macOS cần `.icns`. Thiếu icon app vẫn chạy |
| Đóng gói bằng `ditto`, không `zip` | `zip` thường làm hỏng thuộc tính của `.app` bundle |
| Tên file `GetUID-TREND-macos.zip` | `kiem_ban_moi()` chọn asset theo đuôi: `.exe` cho Windows, `.zip` cho macOS |
| File băm là `...zip.sha256` | Một release có nhiều `.sha256`; hàm chọn đúng cái đi kèm file của mình |

### Tự cập nhật trên macOS: CỐ Ý không tự thay file

Trên Windows app tự đổi file `.exe` rồi mở lại. Trên macOS **không làm vậy**: app là một
`.app` bundle (cả thư mục), thay nóng còn vướng Gatekeeper và chữ ký. Thay vào đó app
tải bản mới, kiểm SHA-256, rồi `open -R` mở Finder ngay tại file đó để người dùng kéo
vào Applications — đúng thói quen trên macOS.

⚠️ **Chưa chạy thử trên máy Mac thật** (dự án không có máy). Workflow và nhánh code
macOS mới chỉ kiểm bằng đọc + chạy phần logic trên Windows.

### 🐞 `--onefile` chạy HAI tiến trình — đừng đợi theo PID khi tự cập nhật

Bootloader của PyInstaller đẻ thêm một tiến trình con để chạy code Python. Mở app
luôn thấy **2 PID**; đóng app phải giết cả hai.

Hệ quả cho `thay_file_va_chay_lai()`: bản đầu viết file `.bat` đợi **PID của tiến
trình cha** thoát rồi mới `move` file mới đè lên. Chạy thử trong thư mục tạm:
**`move` thất bại** vì tiến trình con vẫn giữ khoá `.exe` — mà `.bat` không kiểm mã
lỗi nên vẫn chạy tiếp `start` và tự xoá. **Hỏng hoàn toàn im lặng**: người dùng thấy
app mở lại bình thường, vẫn bản cũ.

✅ Cách đúng (đã đo lại, thành công): **không theo dõi PID nào cả** — cứ thử `move`
lại mỗi 2 giây cho tới khi Windows nhả khoá, tối đa 40 lần (~80 giây). Quá hạn thì
`.bat` dừng lại và in đường dẫn file đã tải về để người dùng tự chép, **không** im lặng.

⚠️ Test tính năng này **phải chạy thật trên một bản copy trong thư mục tạm**, đừng
chỉ đọc code: cả hai lỗi trên đều trông hoàn toàn hợp lý khi đọc.

### Cách kiểm chứng exe đã hết console (không cần mở app)

Đọc trường **subsystem** trong PE header: `2` = GUI (không console), `3` = Console.

```bash
python -c "import struct; d=open('dist/GetUID-TREND.exe','rb').read(1024); off=struct.unpack_from('<I',d,0x3C)[0]; print(struct.unpack_from('<H',d,off+0x5C)[0])"
```

Đo thật 21/12/2025: bản 1.2 ra **2**, bản 1.1 ra **3**. Bootloader trong log build cũng
đổi từ `run.exe` sang **`runw.exe`**.

Và phải smoke test lại CLI sau mỗi lần build — đây là thứ dễ vỡ nhất khi đổi sang windowed:

```bash
dist\GetUID-TREND.exe --html test\fixture1.html --json
```

Không in ra gì = `attach_console()` hỏng, **không phải** lỗi logic bóc ID.

---

## 3. Build trên Linux (dùng wine — khi không có máy Windows)

```bash
# Prefix wine có sẵn Python 3.12 + PyInstaller
WINPY="$HOME/.wine/drive_c/Program Files/Python312/python.exe"

cd ~/.wine/drive_c/hgbuild
cp <dự-án>/hguid.py .
wine "$WINPY" -m PyInstaller HGUidTool.spec --noconfirm

cp dist/GetUID-TREND.exe <dự-án>/pkg/
```

> Đường dẫn Python nằm trong `Program Files`, **không phải** `C:\Python312`.
> Dùng sai → lỗi `c0000135` (DLL not found).

### File `HGUidTool.spec`

```python
hiddenimports = ['openpyxl']
hiddenimports += collect_submodules('openpyxl')

a = Analysis(['hguid.py'], hiddenimports=hiddenimports, ...)
exe = EXE(..., name='GetUID-TREND', console=True, icon=['icon.ico'])
```

**Không sửa `hiddenimports`** — thiếu `openpyxl` thì nút "Xuất Excel" chết im lặng.

---

## 4. Smoke test sau khi build (BẮT BUỘC)

```bash
# 1. Chạy được không? (dùng file HTML mẫu, không cần mạng)
GetUID-TREND.exe --html test\fixture1.html --json

# 2. Có ra Post ID đúng không?
#    → phải thấy "post": "998877665544" và "post_conf": "Cao (bóc từ trang)"

# 3. Mở giao diện lên, kiểm tra:
#    - Bảng có đủ 8 cột, không bị cắt chữ
#    - Nút "Copy tất cả Post ID" hiện đủ chữ
#    - Không có ô vuông □ nào (lỗi font emoji)
```

Trên Linux có thể chụp ảnh bằng Xvfb:

```bash
Xvfb :95 -screen 0 1600x1000x24 &
DISPLAY=:95 wine "C:\Program Files\Python312\python.exe" hguid.py &
sleep 12
DISPLAY=:95 import -window $(DISPLAY=:95 xdotool search --name "HG UID" | head -1) /tmp/gui.png
```

---

## 5. Đóng gói zip giao khách

Cấu trúc bắt buộc:

```
HGUidTool-v1.1.zip
├── GetUID-TREND.exe            ← chương trình chính
├── HUONG-DAN-NHANH.txt      ← 5 dòng, đọc là dùng được
├── README-VI.md             ← hướng dẫn đầy đủ
├── CLAUDE.md                ← luật dự án (cho AI/dev)
├── TASKS.md
├── PROMPTS.md
├── hguid.py                 ← mã nguồn
├── icon.ico
└── docs/
    ├── 01-ID-FACEBOOK.md
    ├── 02-KIEN-TRUC-CODE.md
    ├── 03-COOKIE-VA-BI-CHAN.md
    ├── 04-BUILD.md
    └── 05-TEST.md
```

```bash
cd pkg && zip -r ../HGUidTool-v1.1.zip . -x "*.pyc" -x "__pycache__/*"
```

### Kiểm tra trước khi giao

- [ ] `unzip -l HGUidTool-v1.1.zip` thấy đủ file
- [ ] File `.exe` > 10 MB (nếu nhỏ hơn → build lỗi)
- [ ] Không có `config.json` trong zip (đừng giao cookie của mình!)
- [ ] Không có `__pycache__`, `.pyc`
- [ ] **Không có cookie / token / key thật** trong bất kỳ file nào

> ⚠️ **Kiểm tra cookie trước khi zip.** File `config.json` chứa cookie thật của bạn,
> giao nhầm = mất tài khoản Facebook.

---

## 6. Quy ước phiên bản

| Kiểu đổi | Ví dụ | Tăng số |
|---|---|---|
| Sửa lỗi | Cookie báo sai | `1.1` → `1.1.1` |
| Thêm tính năng | Thêm cột | `1.1` → `1.2` |
| Đổi lớn | Đổi giao diện | `1.x` → `2.0` |

Số phiên bản nằm ở **2 chỗ**, phải sửa cả hai:
```python
APP_VER = "1.1"                       # đầu file
root.title(f"{APP_NAME}  v{APP_VER}") # tự động lấy biến
```
Và trong `HELP_TEXT` (dòng đầu) + `README-VI.md` (tiêu đề).
