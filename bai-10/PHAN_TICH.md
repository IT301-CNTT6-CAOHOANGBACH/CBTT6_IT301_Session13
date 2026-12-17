# Phân tích và thiết kế: đối soát chuyến đi, thanh toán

## 1. Phân tích Input/Output

| Hàm | Đầu vào | Đầu ra |
|---|---|---|
| `normalize(code)` | `code`: chuỗi mã chuyến | Chuỗi đã bỏ khoảng trắng ở hai đầu và chuyển thành chữ hoa. |
| `reconcile(trips, payments)` | `trips`: list chuỗi mã chuyến; `payments`: list tuple `(mã_chuyến, số_tiền)` | Dict có đúng ba khóa `chua_thanh_toan`, `khong_co_chuyen`, `thanh_toan_trung`; mỗi giá trị là list mã đã chuẩn hóa, không lặp và giữ thứ tự nghiệp vụ. |
| `report(result)` | `result`: dict kết quả của `reconcile` | List ba chuỗi báo cáo. Danh sách rỗng được trình bày bằng `không có`. |

Trong dữ liệu thường, chuyến có ít nhất một khoản thanh toán không nằm trong danh sách chưa thanh toán; mã có giao dịch nhưng không có trong nhật ký chuyến nằm trong danh sách không có chuyến. Từ hai giao dịch trở lên của cùng mã thì mã nằm trong danh sách thanh toán trùng, bất kể có chuyến hay không.

Các trường hợp biên:

- Chuyến lặp trong `trips` được xem là một chuyến, không phải thanh toán trùng.
- Mã ở mọi đầu vào được so sánh sau `strip().upper()`.
- Mã vừa không có chuyến vừa thanh toán trùng xuất hiện trong cả hai kết quả tương ứng.
- Nếu một hoặc cả hai đầu vào rỗng, kết quả vẫn có đủ ba khóa; báo cáo dùng `không có` cho danh sách rỗng.
- Tiền giao dịch được nhận theo tuple nhưng không cần dùng để xác định sự trùng mã.

## 2. Cấu trúc dữ liệu

- `trip_codes` (`set`): tập mã chuyến đã chuẩn hóa, dùng tra cứu sự tồn tại trung bình O(1).
- `trip_order` (`list`): mã chuyến duy nhất theo thứ tự xuất hiện đầu tiên; dùng tạo kết quả chưa thanh toán đúng thứ tự.
- `payment_counts` (`dict`): số giao dịch theo từng mã chuẩn hóa.
- `payment_order` (`list`): mã thanh toán duy nhất theo thứ tự giao dịch đầu tiên; dùng tạo hai kết quả liên quan đến thanh toán đúng thứ tự.
- Ba list kết quả giữ riêng trạng thái chưa thanh toán, thanh toán không có chuyến và thanh toán trùng.

Các set/dict phục vụ tra cứu nhanh, còn list lưu thứ tự nghiệp vụ. Duyệt mỗi nguồn một lần, sau đó duyệt hai danh sách mã duy nhất để tạo kết quả.

## 3. Mô phỏng kịch bản trong `doi_soat.py`

Đầu vào:

```text
trips = ["CX0001", "CX0002", "cx0003 ", "CX0004", "CX0002", "CX0005"]
payments = [
    ("CX0001", 125000), ("CX0003", 48000), ("CX0009", 61000),
    ("cx0001", 125000), ("CX0005", 230000), ("CX0001", 125000),
    ("CX0009", 61000)
]
```

Sau khi duyệt `trips`:

```text
trip_codes = {"CX0001", "CX0002", "CX0003", "CX0004", "CX0005"}
trip_order = ["CX0001", "CX0002", "CX0003", "CX0004", "CX0005"]
```

`cx0003 ` được chuẩn hóa thành `CX0003`; chuyến `CX0002` gửi lại không được thêm lần hai.

Sau khi duyệt `payments`:

```text
payment_counts = {
    "CX0001": 3, "CX0003": 1, "CX0009": 2, "CX0005": 1
}
payment_order = ["CX0001", "CX0003", "CX0009", "CX0005"]
```

Hình thành kết quả:

1. Duyệt `trip_order`, lọc mã không có trong `payment_counts`: `["CX0002", "CX0004"]`.
2. Duyệt `payment_order`, lọc mã không có trong `trip_codes`: `["CX0009"]`.
3. Duyệt `payment_order`, lọc mã có số đếm từ 2: `["CX0001", "CX0009"]`.

## 4. Vì sao không dùng `list(set(...))`

`set` không đảm bảo thứ tự chèn theo yêu cầu nghiệp vụ; chuyển trực tiếp thành list có thể làm sai thứ tự báo cáo. Ví dụ đầu vào `["CX2", "CX1"]` phải giữ kết quả theo thứ tự `CX2, CX1`, nhưng `list(set(...))` không cam kết thứ tự đó và có thể trả về `CX1, CX2`. Cách làm này cũng không biểu đạt rõ quy tắc giữ lần xuất hiện đầu tiên. Vì vậy, dùng set để kiểm tra đã thấy mã hay chưa và list riêng để lưu thứ tự.

## 5. Chi phí tra cứu bằng list

Tra một mã trong list có thể cần so sánh lần lượt với toàn bộ phần tử, tức O(m) cho mỗi mã. Nếu kiểm tra 200.000 mã chuyến với list 200.000 mã thanh toán, trường hợp xấu tốn tối đa:

```text
200.000 × 200.000 = 40.000.000.000 phép so sánh
```

Ngược lại, thao tác tra cứu trong `set`/`dict` có thời gian trung bình O(1), nên thuật toán tránh được vòng lặp lồng nhau.

## 6. Bộ dữ liệu kiểm thử

| Trường hợp | Input | Kết quả mong đợi (3 danh sách) | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|
| Kịch bản mẫu: chuyến gửi lại và mã khác kiểu chữ | `trips=["CX0001","CX0002","cx0003 ","CX0004","CX0002","CX0005"]`; payments như kịch bản trong mã | `["CX0002","CX0004"]`; `["CX0009"]`; `["CX0001","CX0009"]` | `["CX0002","CX0004"]`; `["CX0009"]`; `["CX0001","CX0009"]` | PASS |
| Chuyến bị lặp, chưa thanh toán | `trips=["CX1","CX1","CX1"]`; `payments=[]` | `["CX1"]`; `[]`; `[]` | `["CX1"]`; `[]`; `[]` | PASS |
| Rỗng cả hai nguồn | `trips=[]`; `payments=[]` | `[]`; `[]`; `[]` | `[]`; `[]`; `[]` | PASS |
| Chỉ có giao dịch thanh toán | `trips=[]`; `payments=[("CX7",1)]` | `[]`; `["CX7"]`; `[]` | `[]`; `["CX7"]`; `[]` | PASS |
| Chuẩn hóa, thanh toán ba lần, mã vừa thiếu chuyến vừa trùng | `trips=[" cx1 ","CX1","cx2"]`; payments lần lượt `CX1`, `cx1 `, `CX9`, `cx9`, ` CX9 `, `CX2` | `[]`; `["CX9"]`; `["CX1","CX9"]` | `[]`; `["CX9"]`; `["CX1","CX9"]` | PASS |
| Dữ liệu lớn | 200.000 chuyến `CX000000`…`CX199999`; 200.000 giao dịch `CX001000`…`CX200999` | 1.000 chưa thanh toán; 1.000 không có chuyến; 0 thanh toán trùng | 1.000 chưa thanh toán; 1.000 không có chuyến; 0 thanh toán trùng; 0,560 giây | PASS |

Các kết quả thực tế trong bảng được xác nhận bằng `pytest -q`; kịch bản mẫu cũng được xác nhận bằng `python doi_soat.py`. Thời gian 0,560 giây là một lần đo độc lập trên môi trường hiện tại; thời gian thực tế thay đổi theo phần cứng và tải hệ thống.

## 7. Độ phức tạp

Gọi `n` là số phần tử trong `trips`, `m` là số giao dịch trong `payments`; `u` và `v` lần lượt là số mã duy nhất trong hai nguồn (`u ≤ n`, `v ≤ m`).

| Hàm | Thời gian trung bình | Bộ nhớ phụ | Lý do |
|---|---|---|---|
| `normalize` | O(L) với L là độ dài mã | O(L) cho chuỗi kết quả | Cắt khoảng trắng và chuyển chữ hoa. |
| `reconcile` | O(n + m + u + v), tương đương O(n + m) trung bình | O(u + v), bị chặn bởi O(n + m) | Mỗi phần tử được chuẩn hóa/duyệt một lần; truy vấn và cập nhật set/dict trung bình O(1); các list kết quả tối đa chứa các mã duy nhất. |
| `report` | O(r), ngoài chi phí ghép chuỗi theo tổng độ dài mã | O(r) cho các dòng báo cáo | Có ba danh sách; `r` là tổng số mã được đưa vào báo cáo. |

Trong trường hợp băm thông thường, tổng thời gian đối soát đạt mục tiêu O(n + m) trung bình. Bộ nhớ phụ là O(n + m). Như các cấu trúc băm khác, tra cứu set/dict có thể suy giảm trong trường hợp va chạm bất lợi, nhưng đây không phải trường hợp trung bình.
