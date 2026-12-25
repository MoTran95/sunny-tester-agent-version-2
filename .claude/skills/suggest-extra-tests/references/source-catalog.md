# Danh mục nguồn cho ca test thêm

Đối chiếu trang chính thức ngày 2026-12-25. Cột **Ghi ở Căn cứ** là chữ phải ghi đúng trong file kết quả (script kiểm đọc cột này). Chọn dòng theo cột **Khi requirement có**; không khớp thì bỏ, không làm cho đủ. Cột "Hướng gợi ý" là gợi ý của bộ kit dựa trên mục nguồn, không phải câu chép từ nguồn.

## Ad-hoc

Tester hay gọi là ad-hoc. Giáo trình ISTQB Foundation v4.0.1 không dùng chữ này; phần tương ứng là nhóm kỹ thuật dựa trên kinh nghiệm, mục 4.4: đoán lỗi, test khám phá, test theo checklist.
Nguồn: [ISTQB CTFL v4.0.1](https://istqb.org/certifications/certified-tester-foundation-level-ctfl-v4-0/)

| Ghi ở Căn cứ | Khi requirement có | Hướng gợi ý |
|---|---|---|
| `ISTQB CTFL 4.4.1 (input)` | Ô nhập, chọn tệp, dán chữ | Dữ liệu đúng nhưng ở dạng lạ: dán kèm khoảng trắng, chữ có dấu, biểu tượng cảm xúc, chữ rất dài |
| `ISTQB CTFL 4.4.1 (output)` | Danh sách, số tiền, ngày giờ, thông báo | Trường hợp rỗng, rất nhiều dòng, chữ dài làm vỡ khung, sai định dạng số hoặc ngày |
| `ISTQB CTFL 4.4.1 (logic)` | Nhiều bước, nhiều điều kiện | Bấm lặp nhanh, bấm Back giữa chừng, làm sai thứ tự, tình huống requirement quên nhắc |
| `ISTQB CTFL 4.4.1 (computation)` | Có tính toán, làm tròn, giảm giá | Số lẻ, số 0, nhiều phép tính nối nhau, so tổng với cộng từng dòng |
| `ISTQB CTFL 4.4.1 (interfaces)` | Gọi hệ thống khác, tải dữ liệu, thanh toán | Mất mạng giữa chừng rồi có lại, mở hai tab cùng lúc |
| `ISTQB CTFL 4.4.1 (data)` | Lưu, sửa, xóa dữ liệu | Hai người sửa cùng một thứ, sửa thứ vừa bị xóa, dữ liệu cũ thiếu trường mới |
| `ISTQB CTFL 4.4.2` | Tính năng mới, requirement ít hoặc còn mơ hồ | Một phiên khám phá có mục tiêu rõ và có giới hạn giờ; thời lượng do người test chọn. Cột Kết quả mong đợi ghi điều cần tìm hiểu, xong thì ghi lại điều đã thấy |
| `ISTQB CTFL 4.4.3` | Team có danh sách lỗi hay gặp hoặc bug cũ | Mỗi lỗi cũ thành một câu hỏi kiểm được ngay trên tính năng này |

## Security

Nguồn: [OWASP Web Security Testing Guide v4.2](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/). Đây là bản ổn định; bản 5.0 đang được viết. Chỉ gợi ý ca tester thử được bằng thao tác thường trên trình duyệt. Không gợi ý dò mật khẩu hàng loạt, chèn mã phá dữ liệu hay công cụ quét tự động: việc đó cần người chuyên bảo mật.

| Ghi ở Căn cứ | Khi requirement có | Hướng gợi ý |
|---|---|---|
| `WSTG-IDNT-04` | Đăng nhập, đăng ký, lấy lại mật khẩu | Hệ thống trả lời khác nhau có làm lộ email nào đã có tài khoản không. So thời gian trả lời cần nhập sai nhiều lần: chỉ khi dự án đã chốt không khóa hoặc team cho số lần |
| `WSTG-ATHN-01` | Gửi mật khẩu | Trang và yêu cầu gửi mật khẩu có đi qua `https` không. Trang có phải tự chuyển từ `http` sang `https` không: requirement không ghi thì hỏi |
| `WSTG-ATHN-03` | Giới hạn nhập sai, khóa tài khoản | Khóa đúng số lần, mở khóa đúng cách |
| `WSTG-ATHN-06` | Trang có thông tin riêng, đăng xuất | Đăng xuất rồi bấm Back có thấy lại thông tin riêng không |
| `WSTG-ATHN-07` | Đặt mật khẩu | Mật khẩu yếu có bị từ chối theo đúng quy tắc của requirement không |
| `WSTG-ATHN-09` | Đổi, đặt lại mật khẩu | Link đặt lại dùng lần hai, link đã cũ, đổi mật khẩu có hỏi mật khẩu cũ không |
| `WSTG-ATHZ-02` | Nhiều vai trò | Vai trò thấp mở thẳng địa chỉ của vai trò cao |
| `WSTG-ATHZ-04` | Địa chỉ có mã đơn hàng, mã hồ sơ | Đổi mã sang bản ghi của tài khoản test thứ hai (cũng của mình) |
| `WSTG-SESS-06` | Đăng xuất | Sau khi đăng xuất, phiên cũ còn dùng được không |
| `WSTG-SESS-07` | Thời hạn phiên | Để yên quá thời hạn thì có bị đăng xuất không |
| `WSTG-INPV-02` | Chữ người dùng nhập được hiện lại (tên, bình luận) | Nhập chữ vô hại có dấu ngoặc nhọn như `<b>thu</b>`, xem trang hiện nguyên chữ hay in đậm |
| `WSTG-BUSL-01` | Quy tắc cho dữ liệu nhập | Máy chủ có tự kiểm quy tắc không, hay chỉ có trang web kiểm |
| `WSTG-BUSL-05` | Việc chỉ được làm một số lần (mã giảm giá, gửi lại OTP) | Làm quá số lần cho phép |
| `WSTG-BUSL-06` | Quy trình nhiều bước | Mở thẳng bước sau khi chưa làm bước trước |
| `WSTG-BUSL-08` | Tải tệp lên | Tệp sai loại, tệp đổi đuôi |

[OWASP Top 10 bản 2025](https://top10.owasp.org/2025) là tài liệu nâng cao nhận thức, chỉ dùng để xếp ưu tiên, **không** ghi làm căn cứ cho ca.

## Performance

Nguồn: [ISTQB Performance Testing, giáo trình 2018](https://istqb.org/certifications/certified-tester-performance-testing-ct-pt/), mục 1.2; [ISTQB CTFL v4.0.1](https://istqb.org/certifications/certified-tester-foundation-level-ctfl-v4-0/), mục 2.2.2; [Core Web Vitals](https://web.dev/articles/vitals). Kết quả mong đợi phải gắn với mục tiêu của team, thỏa thuận chất lượng dịch vụ (SLA) hoặc số đo của bản trước.

| Ghi ở Căn cứ | Khi requirement có | Hướng gợi ý |
|---|---|---|
| `ISTQB CTFL 2.2.2` | Thao tác người dùng phải chờ | Một người làm luồng chính, ghi thời gian chờ; so với bản trước nếu có số |
| `Core Web Vitals` | Trang nhiều người mở, trang đầu tiên | Đo tốc độ mở trang bằng Lighthouse trong Chrome. Mức tốt để tham khảo: LCP (phần chính hiện ra) từ 2,5 giây trở xuống, CLS (trang bị xê dịch) từ 0,1 trở xuống. INP (phản hồi khi bấm, từ 200 ms trở xuống) không đo được bằng Lighthouse. Google tính trên 75% lượt mở của người dùng thật, nên một lần đo trên máy mình chỉ để tham khảo |
| `ISTQB CT-PT 1.2 (concurrency)` | Nhiều người làm cùng một việc cùng lúc | Nhiều người đăng nhập, đặt cùng món hàng cuối cùng |
| `ISTQB CT-PT 1.2 (load)` | Có số người dùng dự kiến | Lượng người dùng bình thường đến cao nhất theo dự kiến |
| `ISTQB CT-PT 1.2 (stress)` | Có giới hạn chịu tải | Bằng hoặc vượt mức cao nhất dự kiến |
| `ISTQB CT-PT 1.2 (spike)` | Đợt khuyến mãi, giờ mở bán | Người dùng tăng đột ngột rồi giảm lại |

Bốn dòng `CT-PT` cần công cụ tạo tải và người có kinh nghiệm. Ghi rõ điều này ở cột Trước khi thử.
