# Phân tích lỗi cập nhật trạng thái xe

## 1. Mô phỏng sáu lệnh `put` của mã ban đầu

Với bảng mặc định có 8 ô, `_index("XE1001")` và `_index("XE1009")` đều bằng 5; `_index("XE1002")` bằng 6. Mã cũ thêm tuple vào bucket sau mỗi lần gọi, kể cả khi mã xe đã có.

| Lệnh | Nội dung ô 5 sau lệnh | `_size` |
|---|---|---:|
| `put("XE1001", "Sẵn sàng")` | `[("XE1001", "Sẵn sàng")]` | 1 |
| `put("XE1009", "Sẵn sàng")` | `[("XE1001", "Sẵn sàng"), ("XE1009", "Sẵn sàng")]` | 2 |
| `put("XE1002", "Đang sạc")` | `[("XE1001", "Sẵn sàng"), ("XE1009", "Sẵn sàng")]` | 3 |
| `put("XE1001", "Đang chở khách")` | `[("XE1001", "Sẵn sàng"), ("XE1009", "Sẵn sàng"), ("XE1001", "Đang chở khách")]` | 4 |
| `put("XE1001", "Sẵn sàng")` | `[("XE1001", "Sẵn sàng"), ("XE1009", "Sẵn sàng"), ("XE1001", "Đang chở khách"), ("XE1001", "Sẵn sàng")]` | 5 |
| `put("XE1009", "Đang chở khách")` | `[("XE1001", "Sẵn sàng"), ("XE1009", "Sẵn sàng"), ("XE1001", "Đang chở khách"), ("XE1001", "Sẵn sàng"), ("XE1009", "Đang chở khách")]` | 6 |

Ở lệnh thứ ba, `XE1002` được thêm vào ô 6 nên không xuất hiện trong nội dung ô 5, nhưng `_size` vẫn tăng. Sau sáu lệnh, ô 5 có ba cặp mã `XE1001` và hai cặp mã `XE1009`. `_size` bằng 6 trong khi chỉ có ba mã xe khác nhau, vì mỗi lệnh đều thêm một cặp và tăng bộ đếm.

## 2. Vì sao `pair = [code, status]` không sửa bucket

Trong `for pair in bucket`, `pair` là biến cục bộ lần lượt tham chiếu tới từng phần tử của bucket. Gán lại biến này chỉ chuyển tham chiếu của biến cục bộ; không thay thế phần tử ở vị trí tương ứng trong bucket.

Trạng thái tham chiếu khi đang xét phần tử thứ `i`:

```text
Trước phép gán:
bucket[i] ─────┐
               ├──> tuple ("XE1001", "Sẵn sàng")
pair ──────────┘

Sau pair = [code, status]:
bucket[i] ────────> tuple ("XE1001", "Sẵn sàng")  (không đổi)
pair ─────────────> list  ["XE1001", "Đang chở khách"] (đối tượng mới)
```

Mã ban đầu dùng tuple khi thêm phần tử, nên phép gán biến `pair` càng không thể sửa tuple trong bucket. Với bucket lưu các list theo đặc tả, phải sửa phần tử trạng thái của chính cặp đang được tham chiếu:

```python
pair[1] = status
```

## 3. Lỗi luồng thực thi

Sau `pair = [code, status]`, vòng lặp tiếp tục. Không có `break` hoặc `return`, vì vậy hàm đi tới `bucket.append((code, status))` rồi tăng `_size`. Do đó mỗi lần gọi `put` đều tạo cặp mới, kể cả khi mã đã có, và `_size` tăng dù xe không mới.

`get` trả về ngay khi gặp cặp đầu tiên có mã trùng. Cặp đầu tiên vẫn giữ trạng thái cũ nên `get` không thấy các cặp được thêm về sau. Đổi `get` để lấy cặp cuối chỉ che triệu chứng tra cứu; các cặp trùng, `_size` sai, bộ nhớ thừa và việc đếm trạng thái sai vẫn còn.

## 4. Nếu chỉ sửa phép gán

Giả sử đổi `pair = [code, status]` thành `pair[1] = status` nhưng vẫn thêm cặp bằng `bucket.append((code, status))`. Sau lần thêm một xe, phần tử đầu tiên trong bucket là tuple. Lần cập nhật xe đó tiếp theo sẽ cố sửa tuple và Python phát sinh:

```text
TypeError: 'tuple' object does not support item assignment
```

Tuple là bất biến nên không thể gán lại phần tử. Để sửa đúng, phần tử phải được lưu thành list `[code, status]`; nhánh cập nhật sửa `pair[1]` rồi `return`, còn nhánh không tìm thấy mới thêm list và tăng `_size`.

## 5. Số cặp, độ dài bucket và tác động

Với 100 xe khác nhau và 100 lần gọi `put` cho mỗi xe (tính cả lần thêm đầu tiên):

- Mã lỗi tạo **10.000 cặp**; `_size` cũng sai thành 10.000.
- Mã đã sửa giữ **100 cặp**; `_size` bằng 100.
- Mỗi bucket cụ thể chứa bao nhiêu cặp phụ thuộc vào phân bố của `_index` và số bucket. Không thể kết luận bucket dài nhất có một độ dài cố định chỉ từ tổng số xe.

Với dung lượng mặc định 8, gọi `B` là độ dài bucket dài nhất khi phân bố 100 mã xe; `B` ít nhất là `ceil(100 / 8) = 13` và nhiều nhất là 100. Do mã lỗi thêm mỗi mã đúng 100 lần vào cùng bucket, bucket dài nhất khi lỗi có độ dài `100 * B` (từ 1.300 đến 10.000), còn sau sửa vẫn dài `B` (từ 13 đến 100). Đây là giới hạn theo phân bố, không phải dự đoán độ dài chính xác của một bucket.

## 6. Bộ dữ liệu kiểm thử

Các kết quả thực tế dưới đây được chạy sau khi sửa. Tất cả đều **PASS**.

| Trường hợp và input | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|
| **1. Một xe cập nhật ba lần:** gọi `put("XE1001", ...)` lần lượt với `Sẵn sàng`, `Đang chở khách`, `Đang sạc`. | `get("XE1001") == "Đang sạc"`; `_size == 1`; bucket chỉ có `["XE1001", "Đang sạc"]`. | Trạng thái cuối `Đang sạc`, `_size == 1`, một list trong bucket. | PASS |
| **2. Hai xe chung ô:** thêm `XE1001` và `XE1009` ở trạng thái `Sẵn sàng`, sau đó cập nhật `XE1009` thành `Đang sạc`. | Cả hai cùng ô 5; xe đầu vẫn `Sẵn sàng`; xe thứ hai là `Đang sạc`; bucket có đúng hai cặp list. | Ô 5 là `[['XE1001', 'Sẵn sàng'], ['XE1009', 'Đang sạc']]`; `_size == 2`. | PASS |
| **3. Mã chưa tồn tại:** gọi `get("XE7777", "không có")` trên bảng rỗng. | Trả về `không có`. | Trả về `không có`. | PASS |
| **4. Đếm trạng thái hiện tại:** `XE1001`: `Sẵn sàng → Đang chở khách → Sẵn sàng`; `XE1009`: `Đang sạc → Đang chở khách`; `XE1002`: `Sẵn sàng → Đang sạc`. | `Sẵn sàng: 1`, `Đang chở khách: 1`, `Đang sạc: 1`; tổng bằng 3 xe khác nhau. | Các bộ đếm lần lượt là `1, 1, 1`; tổng `3`, `_size == 3`. | PASS |

Ngoài ra, test hiện có chạy 100 mã xe qua 100 vòng cập nhật: sau sửa có đúng 100 cặp list, 100 mã khác nhau và `_size == 100`.

## 7. Độ phức tạp Big-O

Gọi `L` là độ dài mã xe, `n` là số xe khác nhau, `b` là số cặp trong bucket được tra:

- `_index(code)`: **O(L)** vì duyệt từng ký tự mã xe.
- `put(code, status)`: **O(L + b)**; trung bình **O(1)** khi chi phí băm mã được xem là hằng số, bucket phân bố hợp lý và tải bảng phù hợp. Trường hợp xấu nhất **O(L + n)**, thường viết **O(n)**, khi nhiều khóa cùng bucket.
- `get(code)`: **O(L + b)**; trung bình **O(1)** và trường hợp xấu nhất **O(L + n)** (thường viết **O(n)**).
- `size()`: **O(1)** vì chỉ trả về `_size`.
- `count_status(status)`: **O(n)** khi bảng đúng, vì phải duyệt tất cả cặp xe hiện có.

Các cặp trùng do lỗi làm bucket dài dần; `get` và thao tác cập nhật phải duyệt nhiều phần tử hơn. `count_status` cũng duyệt và đếm các bản ghi cũ không còn đại diện cho trạng thái hiện tại, khiến số liệu sai và thời gian xử lý tăng theo tổng số lần cập nhật thay vì số xe. Những cặp thừa còn chiếm bộ nhớ không cần thiết.
