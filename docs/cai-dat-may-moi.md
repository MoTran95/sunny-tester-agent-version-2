# Cài đặt repo trên máy mới (Windows hoặc Mac)

Mục tiêu: lần đầu mở repo trên máy khác, Claude bắt tay làm việc ngay, không mất thời gian dò lỗi cài đặt hay chờ bạn bấm cho phép từng lệnh. Làm một lần, khoảng 10–15 phút.

Lệnh trong tài liệu này viết cho cả hai hệ điều hành. Chỗ khác nhau được ghi riêng **Windows (PowerShell)** và **Mac (Terminal)**. Trên Mac, lệnh `python` thường là `python3`; mọi chỗ trong repo viết `python` thì Mac gõ `python3`.

## 0. Cách nhanh: nhờ Claude cài qua chat
Chỉ cần tự cài **app Claude** (desktop, claude.ai/download). Phần còn lại Claude làm, bạn chỉ bấm cho phép từng lệnh và bấm Yes nếu Windows hỏi quyền quản trị.

1. Tạo một thư mục trống có đường dẫn ngắn (ví dụ `D:\AI`), mở thư mục đó trong tab Code của app Claude.
2. Dán vào khung chat (giữ nguyên):

```text
Giúp mình cài bộ Sunny Testing Toolkit trên máy này. Lấy repo bằng lệnh:
git clone https://github.com/sunny-nhan-ra/sunny-testing-toolkit.git sunny-testing-toolkit
Lấy xong thì đọc file sunny-testing-toolkit/docs/cai-dat-may-moi.md, làm đúng mục "Việc của AI khi cài qua chat", đến khi kiểm tra máy báo 0 mục THIẾU. Lệnh nào cài phần mềm thì hỏi mình trước.
```

3. Claude báo xong thì mở thư mục `sunny-testing-toolkit` (thư mục có `CLAUDE.md`) trong tab Code, chọn tin cậy thư mục khi app hỏi (mục 5). Từ đây làm việc trong thư mục này; Claude sẽ hỏi bạn đang làm dự án nào.

Repo riêng tư nên lần đầu clone có thể hiện cửa sổ đăng nhập GitHub: bạn tự đăng nhập, Claude không nhập mật khẩu.

### Việc của AI khi cài qua chat
Claude đọc mục này và làm theo thứ tự. Mỗi lệnh chạy riêng, đọc kết quả rồi mới sang lệnh sau; lỗi thì đọc dòng ERROR, sửa đúng nguyên nhân, không đoán "do mạng".
1. **Git:** chạy `git --version`. Không có thì xin phép cài: Windows `winget install --id Git.Git -e --source winget`; Mac `xcode-select --install`. Cài xong terminal cũ chưa thấy lệnh mới: mở terminal mới (Windows có thể gọi thẳng `"C:\Program Files\Git\cmd\git.exe"`).
2. **Lấy repo:** chạy lệnh clone người dùng đưa. Windows: trước đó chạy `git config --global core.longpaths true`.
3. **Python 3.10–3.14** (MarkItDown chưa hỗ trợ 3.15): Windows chạy `py -0`, Mac chạy `python3 --version` và `ls /opt/homebrew/bin/python3.1* /usr/local/bin/python3.1*`. Chưa có bản 3.10–3.14 thì xin phép cài 3.14: Windows `winget install --id Python.Python.3.14 -e --source winget`; Mac `brew install python@3.14` (không có brew thì gửi link python.org, người dùng tự cài). Không gỡ bản Python đang có. Mã gói không đúng thì tìm bằng `winget search Python.Python`.
4. **Thư viện:** trong thư mục `sunny-testing-toolkit` chạy `python scripts/cai-dat-may-moi.py` (Windows chưa có lệnh `python` thì `py -3.14 scripts/cai-dat-may-moi.py`; Mac `python3`). Script tự chọn Python 3.10–3.14 cho `.venv`.
5. **Kiểm tra:** `python -X utf8 scripts/kiem-tra-may-moi.py`. Còn mục THIẾU thì làm theo "cách sửa" script in ra, rồi chạy lại. Mục LƯU Ý về dự án, `.env` thì bỏ qua: làm sau khi mở repo.
6. **Tên người test:** chưa có `.nguoi-test` thì hỏi tên người dùng, ghi một dòng vào `.nguoi-test` ở gốc `sunny-testing-toolkit`. Không tự điền tên ai, không lấy tên tài khoản Git.
7. **Báo người dùng:** kết quả kiểm tra (số mục THIẾU), những gì đã cài, tên đã ghi vào `.nguoi-test`, và nhắc mở thư mục `sunny-testing-toolkit` trong tab Code. Không tự commit, push, không sửa `.claude/settings.json`.

Muốn tự làm bằng tay thì theo mục 1 đến 7 dưới đây.

## 1. Cài phần mềm (một lần cho mỗi máy)
| Cần | Để làm gì | Windows | Mac |
|---|---|---|---|
| Git | Lấy repo, commit, push | git-scm.com → Git for Windows | gõ `git --version` trong Terminal, máy tự đề nghị cài công cụ dòng lệnh |
| Python 3.10 đến 3.14 (3.15 chưa được: MarkItDown chưa hỗ trợ; máy đã có 3.15 thì cài thêm 3.14, không cần gỡ) | Chạy các script | python.org (tick "Add python.exe to PATH") hoặc Microsoft Store | python.org hoặc `brew install python` |
| Chrome hoặc Edge | Playwright dùng lại trình duyệt có sẵn, không tải thêm | thường đã có | cài Google Chrome |
| App Claude (desktop) | Làm việc với Claude | claude.ai/download | claude.ai/download |

Pillow, fonttools, brotli (build báo cáo, cắt font), Playwright (chạy test tự động) và MarkItDown (đọc Word/PDF thành Markdown) cài **một lần bằng một lệnh** ở mục 3, vào thư mục `.venv` trong repo (không commit, không đụng Python hệ thống).

Windows: gõ `python` mà mở Microsoft Store thay vì chạy nghĩa là Python chưa được cài, hoặc bị "App execution aliases" chặn. Cài Python rồi mở lại PowerShell.

## 2. Lấy repo
Windows giới hạn đường dẫn 260 ký tự, repo có tên ảnh dài: đặt `core.longpaths` **trước khi clone** và nên clone vào thư mục ngắn.

**Windows (PowerShell):**
```powershell
git config --global core.longpaths true
```
```powershell
git clone <địa-chỉ-repo-của-bạn> D:\AI\sunny-tester-kit
```

**Mac (Terminal):**
```bash
git clone <địa-chỉ-repo-của-bạn> ~/AI/sunny-tester-kit
```

## 3. Cài thư viện (một lần)
Mở Terminal trong thư mục repo rồi chạy (cần mạng, vài phút):

**Windows:**
```powershell
python scripts/cai-dat-may-moi.py
```

**Mac:**
```bash
python3 scripts/cai-dat-may-moi.py
```

Lệnh này tạo `.venv`, cài thư viện trong `scripts/requirements-tu-dong.txt`, bật hook git và `core.longpaths` cho repo (Mac: thêm quyền chạy cho hook). Chạy lại nhiều lần được. Sau đó gõ `python -X utf8 scripts/run_tests.py …` ở đâu cũng được: script thấy Python hệ thống chưa có Playwright thì tự chạy lại bằng `.venv`. Máy cũ đã có venv ở `~/.venvs/playwright` thì vẫn dùng được, không cần cài lại.

## 4. Chọn dự án và tạo file tài khoản test `.env`
Repo chứa nhiều dự án (mỗi dự án là một hệ thống đang test, danh sách ở `memories/project/overview.md`). Mở phiên Claude đầu tiên trên máy mới, **Claude sẽ hỏi bạn đang làm dự án nào** rồi ghi vào file `.du-an-hien-tai` (chỉ nằm trên máy này, không commit). Các phiên sau không hỏi lại; muốn đổi thì nói tên dự án khác.

**Tên người test:** tạo file `.nguoi-test` ở gốc repo, một dòng là tên của bạn (cũng không commit). Tên này được ghi vào cột Người viết của test case, người chạy của mỗi lượt và lịch sử thay đổi. Chưa có file thì ghi "Chưa ghi tên" (không lấy tên tài khoản Git).
- Dự án đã có: chọn trong danh sách.
- Dự án mới: Claude hỏi tên, URL, tên thư mục ngắn rồi tạo thư mục riêng (`scripts/tao-du-an.py`). Claude **không dùng kiến thức của dự án khác** (nghiệp vụ, tài khoản, từ ngữ, con số) cho dự án mới.

`.env` không đi theo git (để không lộ mật khẩu). Chọn dự án xong, **Claude hỏi tên đăng nhập và mật khẩu của tài khoản test trong chat rồi tự tạo `.env`** (trang đăng nhập có sẵn tài khoản thử thì Claude đề nghị dùng luôn; địa chỉ môi trường thử chỉ hỏi khi chưa biết). Bạn không cần đặt "mã tài khoản": đó là nhãn Claude tự đặt (như `KH01`) để phân biệt nhiều tài khoản. Claude cho bạn chọn một trong hai cách: **gõ thẳng vào chat** (dễ nhất, nên chọn; nhược: mật khẩu nằm lại trong lịch sử chat, nên chỉ dùng tài khoản test) hoặc **gõ ẩn ở terminal** (Claude không thấy mật khẩu; nhược: phải mở terminal, dán lệnh, gõ mật khẩu không hiện chữ). Chưa có tài khoản thì nói "để sau". Cách gõ ẩn tự làm:

```powershell
python -X utf8 scripts/nhap-tai-khoan.py --url <địa chỉ> --user <tên đăng nhập> --go-mat-khau
```

## 5. Việc phải tự làm trong app Claude
1. Mở thư mục repo trong tab Code. Khi app hỏi có tin cậy thư mục không, chọn tin cậy: app mới đọc `.claude/settings.json`, nơi đã cho phép sẵn các lệnh an toàn (sửa file trong `memories/`, `srs/`, `testing/`, `evidence/`, `docs/`, skill; chạy script soát; `git status/diff/log/show`). `git commit`, `git push`, xóa file vẫn hỏi bạn trước.
2. (Tùy chọn, ít tác dụng) Tắt tay trong phần quản lý plugin/skill của app những thứ không dùng cho kiểm thử. Đã đo: nạp sẵn ~74 nghìn token, phần của plugin/skill tài khoản chỉ vài nghìn, và **script/cấu hình trong repo không tắt được** chúng (`memories/user/connectors-and-plugins.md`).
3. Lần đầu Claude mở trang của hệ thống đang test trong trình duyệt của app: bấm cho phép trang, rồi Claude tự đăng nhập bằng tài khoản test (mật khẩu không hiện ra trong chat).

## 6. Kiểm tra máy đã sẵn sàng
```bash
python -X utf8 scripts/kiem-tra-may-moi.py
```
(Mac: `python3`.) Chạy trong thư mục repo. Script kiểm Python, Git, Playwright, MarkItDown, ffmpeg, Chrome/Edge, `core.longpaths` (Windows), quyền chạy của hook (Mac), `.env` (không in mật khẩu), skill, quyền trong `.claude/settings.json`, và chạy thử các script soát. "0 mục THIẾU" là xong. Hoặc nhờ Claude: "chạy kiểm tra máy mới".

## 7. Thói quen để phiên nào cũng nhanh
- **Mỗi việc một phiên mới.** Phiên dài làm mỗi bước sau chậm hơn.
- **Nói rõ việc và feature ngay câu đầu** (ví dụ "ghi câu trả lời BA cho CART: A7 …"). Skill đã ghi sẵn cần đọc file nào cho từng việc, không cần bảo Claude "đọc hết bộ nhớ".
- **Việc đơn giản** (push git, ghi câu trả lời BA, sửa chữ) thì hạ mức suy nghĩ (effort) trong app; phân tích requirement, khám phá thì để mức cao.

## Điều không đi theo repo (bình thường)
- Lịch sử chat và bộ nhớ tự động của Claude nằm ở thư mục `.claude` trong thư mục người dùng của từng máy. Bộ nhớ quan trọng của dự án đã nằm trong `memories/` nên máy mới vẫn đủ ngữ cảnh. **Điều bạn dặn trong chat mà chưa ghi vào `memories/` hoặc skill thì không đi theo**: vì vậy mỗi quy tắc bạn đưa ra phải được ghi vào đó ngay trong lượt.
- Đăng nhập trình duyệt, cho phép trang web, bật/tắt plugin: làm lại trên từng máy (mục 5).
- Trạng thái bộ đếm nhập sai (`.phien-dang-nhap/`): chỉ đếm những gì máy này đã gửi; máy khác hoặc người khác nhập sai thì không thấy được.

## Hook git để trang HTML luôn khớp file md
`scripts/cai-dat-may-moi.py` đã bật hook (hoặc tự chạy một lần trong mỗi bản clone: `git config core.hooksPath .githooks`; Mac thêm `chmod +x .githooks/pre-commit`). Từ đó mỗi lần commit, hook tự chạy `scripts/build_docs.py --all --stage` để sinh lại mọi trang HTML (tài liệu, kết quả chạy, bug, trang tổng) và đưa vào commit. `scripts/kiem-tra-may-moi.py` kiểm hook đã bật chưa. Giao diện và font: `docs/thuong-hieu/README.md`.
