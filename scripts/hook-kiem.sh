#!/bin/sh
# Lối vào hook của Claude Code (Windows: Git Bash; Mac/Linux: sh). Tìm một Python chạy được rồi gọi hook-kiem.py.
# Không tìm thấy Python 3.10+ thì CHẶN (mã 2) và nói cách sửa: quy tắc không được lặng lẽ bỏ qua vì máy thiếu Python.
# Thứ tự: Python của .venv (có đủ thư viện) → python3 → python → py. Mỗi ứng viên được chạy thử, nên lối tắt giả
# "python3" của Microsoft Store (chỉ mở Store) không bị chọn nhầm.
DIR="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
for PY in "$DIR/.venv/Scripts/python.exe" "$DIR/.venv/bin/python" python3 python py; do
  "$PY" -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" </dev/null >/dev/null 2>&1 || continue
  exec "$PY" -X utf8 "$DIR/scripts/hook-kiem.py"
done
echo "Bộ kiểm tự động không chạy được vì máy chưa có Python 3.10 trở lên, nên thao tác bị chặn để không có gì sai lọt qua. Báo người dùng: cài Python theo docs/cai-dat-may-moi.md (Windows: winget install --id Python.Python.3.14 -e; Mac: brew install python@3.14), chạy scripts/cai-dat-may-moi.py, rồi mở lại thư mục." >&2
exit 2
