"""Lỗi dùng chung của thư viện chạy ca. Ba lỗi này làm ca ra `Không kết luận`, không bao giờ ra `Không đạt`."""


class SessionExpired(Exception):
    """Phiên đã lưu không còn dùng được: không kết luận ca, cần đăng nhập lại."""


class WaitTimeout(Exception):
    """Chờ một phần tử quá hạn: có thể do trang chậm hoặc script chờ sai, chưa phải lỗi hệ thống."""


class PreconditionNotMet(Exception):
    """Điều kiện trước của ca chưa có (dữ liệu test, hồ sơ đúng trạng thái…): không kết luận ca."""


class AmbiguousTarget(PreconditionNotMet):
    """Mô tả trong script khớp nhiều phần tử cùng lúc: không đoán phần tử nào, ca ra Không kết luận để sửa script cho rõ."""
