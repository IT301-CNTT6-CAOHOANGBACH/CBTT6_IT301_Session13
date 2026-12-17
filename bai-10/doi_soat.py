"""Đối soát cuối ngày giữa nhật ký chuyến đi và nhật ký thanh toán của Xanh SM."""

import sys


def normalize(code):
    """Có sẵn. Mã chuyến chuẩn: bỏ khoảng trắng hai đầu, chữ in hoa."""
    return code.strip().upper()


def reconcile(trips, payments):
    """Trả dict ba danh sách: "chua_thanh_toan", "khong_co_chuyen", "thanh_toan_trung"."""
    trip_codes = set()
    trip_order = []
    # Set/dict giúp tra cứu trung bình O(1), còn list giữ thứ tự xuất hiện.
    for trip in trips:
        code = normalize(trip)
        if code not in trip_codes:
            trip_codes.add(code)
            trip_order.append(code)

    payment_counts = {}
    payment_order = []
    for trip, _amount in payments:
        code = normalize(trip)
        if code not in payment_counts:
            payment_counts[code] = 0
            payment_order.append(code)
        payment_counts[code] += 1

    unpaid = [code for code in trip_order if code not in payment_counts]
    without_trip = [code for code in payment_order if code not in trip_codes]
    duplicate_payments = [
        code for code in payment_order if payment_counts[code] >= 2
    ]

    return {
        "chua_thanh_toan": unpaid,
        "khong_co_chuyen": without_trip,
        "thanh_toan_trung": duplicate_payments,
    }


def report(result):
    """Các dòng báo cáo đối soát (list chuỗi)."""
    report_rows = (
        ("Chưa thanh toán", "chua_thanh_toan"),
        ("Thanh toán không có chuyến", "khong_co_chuyen"),
        ("Thanh toán trùng", "thanh_toan_trung"),
    )
    lines = []
    for label, key in report_rows:
        codes = result[key]
        code_list = ", ".join(codes) if codes else "không có"
        lines.append(f"{label} ({len(codes)}): {code_list}")
    return lines


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    trips = ["CX0001", "CX0002", "cx0003 ", "CX0004", "CX0002", "CX0005"]
    payments = [("CX0001", 125000), ("CX0003", 48000), ("CX0009", 61000), ("cx0001", 125000),
                ("CX0005", 230000), ("CX0001", 125000), ("CX0009", 61000)]
    for line in report(reconcile(trips, payments)):
        print(line)
    big_trips = ["CX%06d" % i for i in range(200000)]
    big_payments = [("CX%06d" % i, 50000) for i in range(1000, 201000)]
    big = reconcile(big_trips, big_payments)
    print("Ngày lớn:", len(big["chua_thanh_toan"]), len(big["khong_co_chuyen"]), len(big["thanh_toan_trung"]))
