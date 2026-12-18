# [Appointment booking] Confirm button is still enabled when no time is selected
<!-- source: testing/<dự-án>/<tính-năng>/bug/BUG-001.md sha256:<12 ký tự> (exported from the Vietnamese original; edit the original and re-export) -->

> Ví dụ bản tiếng Anh của `mau-bug-report.md` (đọc kèm `references/xuat-ban-tieng-anh.md`). Dòng `source` lấy bằng `so-ban-tieng-anh.py <bug> --duong-dan`; chữ giao diện giữ nguyên trong ngoặc kép, nghĩa tiếng Anh trong ngoặc đơn. Bản xuất thật không có đoạn `>` này. Dự án viết tài liệu tiếng Anh (hướng 2) dùng file này làm khuôn: bỏ dòng `source` và đoạn `>`.

## Related test case
TC-014 (The Confirm button is disabled when no appointment time is selected).

## Detected
- Date: 2026-12-18 14:05 (+07:00)
- Reported by: Lan (tester)
- During: smoke run 5 on build 2.4.1 (manual run: write "manual run of test case TC-014")

## Environment
- System: appointment booking test environment, address `https://example.test/` (provided by the user)
- Browser: Chrome 126 on Windows 11
- Build: 2.4.1
- Account: `USER-TEST-01`

## Preconditions
- Account `USER-TEST-01` already has a service that needs an appointment (per TC-014)
- There is no appointment on the selected date

## Steps to reproduce
1. Log in with account `USER-TEST-01`.
2. Open the "Đặt lịch hẹn" (Book appointment) screen and select the service "Khám tổng quát" (General check-up).
3. Select the appointment date 20/12/2026 and **do not select a time** (the "Giờ hẹn" (Appointment time) field still shows "Chọn giờ" (Select time)).
4. Observe the "Xác nhận" (Confirm) button and click it.

## Expected result
The "Xác nhận" (Confirm) button is disabled (greyed out, cannot be clicked) until an appointment time is selected.

## Actual result
At step 4, the "Xác nhận" (Confirm) button is enabled and can be clicked. After clicking, the system shows the message "Đặt lịch thành công" (Booking successful), and the appointment list has a new row dated 20/12/2026 with an empty "Giờ" (Time) column. [Assumption: the new row is in the "Chờ xác nhận" (Pending confirmation) status like other appointments, because the note does not mention the status]

## Affected areas
None: only one place.

## Business impact
Users can create an appointment without a time, so staff do not know which time slot to serve. [Assumption: an appointment without a time cannot be assigned to a staff member, because the note does not describe how the system handles such appointments]

## Severity
**Major.** The main function (booking) allows saving incomplete data; the user sees "Đặt lịch thành công" (Booking successful) but the appointment cannot be used. A workaround exists: the user edits the appointment and selects a time [Assumption: there is a function to edit an existing appointment].

## Suggested priority
**High**: appointments without a time can easily end up in real data. (Suggestion; the team or PO decides.)

## Frequency
Always (3/3 attempts).

## Attachments
- [ ] Screenshot of step 3: the "Giờ hẹn" (Appointment time) field is not selected and the "Xác nhận" (Confirm) button is enabled; needs a version with the "Xác nhận" (Confirm) button marked in red (error at step 3): `Needed`
- [ ] Screenshot of the "Đặt lịch thành công" (Booking successful) message and the appointment row without a time: original screenshot `evidence/<dự-án>/bug/BUG-001-thanh-cong.png`; screenshot with the row without a time marked in red (error at step 4 of the steps to reproduce): `evidence/<dự-án>/bug/BUG-001-thanh-cong-loi.png`
- [ ] Data record: the newly created appointment row (appointment ID, empty time column): `Needed`
- [ ] Log / network response of the Confirm click: `Needed`
- [ ] Video of the 4 steps: optional

## Open questions
**For BA** (when the expected result is not in the sources; this example has a source, so it is empty):
- (None)

**For Dev**:
- I see two similar errors: the "Xác nhận" (Confirm) button on the "Đặt lịch hẹn" (Book appointment) screen (this bug) and the "Lưu" (Save) button on the "Đổi lịch hẹn" (Change appointment) screen (BUG-002) both stay enabled when no time is selected. Could you confirm whether these two buttons share the same handling, meaning one cause and one fix covers both? If yes, I will merge them into one bug; if they are separate, I will keep two bugs as they are now.

## Assumptions to verify
1. The new appointment row is in the "Chờ xác nhận" (Pending confirmation) status (Actual result section).
2. An appointment without a time cannot be assigned to a staff member (Business impact section).
3. There is a function to edit an existing appointment (Severity section).
