# Bộ mẫu bản tiếng Anh cho `scripts/kiem-truoc-khi-push.py`

Dự án ecommerce-lite viết bằng tiếng Anh, thu nhỏ: 5 test case Login và 5 script smoke tương ứng với 5 ca smoke của bản tiếng Việt.
Lệnh kiểm trước khi push chép thư mục `en/` này vào `testing/ecommerce-lite/` của một bản sao tạm, chạy smoke thật trên trang staging,
rồi kiểm mọi trang HTML không còn chữ Việt. Nằm trong `_src` nên `build_docs.py` không sinh trang từ đây.
Sửa test case hay script của bản Việt thì sửa tương ứng ở đây.
