# Phân tích lỗi gom chuyến theo quận

## 1. Mô phỏng mã nguồn ban đầu

Với `districts = ["Ba Đình", "Cầu Giấy", "Hai Bà Trưng"]`, lệnh
`dict.fromkeys(districts, [])` tạo ba khóa cùng tham chiếu tới một list. Bảng
dưới đây ghi trạng thái của `groups` sau mỗi chuyến khi chạy mã cũ:

| Chuyến vừa xử lý | Trạng thái `groups` |
|---|---|
| CX101 – Ba Đình | `{"Ba Đình": [CX101], "Cầu Giấy": [CX101], "Hai Bà Trưng": [CX101]}` |
| CX102 – Cầu Giấy | `{"Ba Đình": [CX101, CX102], "Cầu Giấy": [CX101, CX102], "Hai Bà Trưng": [CX101, CX102]}` |
| CX103 – Ba Đình | `{"Ba Đình": [CX101, CX102, CX103], "Cầu Giấy": [CX101, CX102, CX103], "Hai Bà Trưng": [CX101, CX102, CX103]}` |
| CX104 – Long Biên | Như sau CX103; thêm `"Khác": [CX104]`. |
| CX105 – Cầu Giấy | Cả ba quận theo dõi cùng thành `[CX101, CX102, CX103, CX105]`; `"Khác"` vẫn là `[CX104]`. |
| CX106 – Ba Đình | Cả ba quận theo dõi cùng thành `[CX101, CX102, CX103, CX105, CX106]`; `"Khác"` vẫn là `[CX104]`. |
| CX107 – Gia Lâm | Ba list theo dõi giữ nguyên; `"Khác"` bị ghi đè thành `[CX107]`. |

`CX104` và `CX107` không xuất hiện trong list theo dõi nên không được append
vào list chung. Mỗi lần gặp chuyến như vậy, mã cũ gán một list mới vào
`groups["Khác"]`, vì thế chuyến trước bị mất.

Có **hai đối tượng list khác nhau** trong dictionary cuối cùng của mã cũ:
list dùng chung cho ba quận theo dõi và list riêng của `"Khác"`. Có thể kiểm
chứng bằng `id()` khi mô phỏng lại mã cũ:

```python
list_ids = {district: id(codes) for district, codes in groups.items()}
print(list_ids)
print(len({id(codes) for codes in groups.values()}))  # 2
assert id(groups["Ba Đình"]) == id(groups["Cầu Giấy"])
assert id(groups["Cầu Giấy"]) == id(groups["Hai Bà Trưng"])
assert id(groups["Khác"]) != id(groups["Ba Đình"])
```

Giá trị số do `id()` trả về thay đổi theo lần chạy, nhưng ba quận theo dõi có
cùng `id`, còn `"Khác"` có `id` khác.

## 2. Ba lỗi và cách khắc phục

### 2.1. Các quận dùng chung list

`dict.fromkeys(districts, [])` dùng **cùng một đối tượng giá trị** cho mọi khóa,
không tạo một list mới cho từng quận. Vì list là mutable, gọi
`groups[district].append(code)` thay đổi chính đối tượng mà các khóa khác cũng
tham chiếu đến.

Khởi tạo bằng dictionary comprehension tạo list riêng cho mỗi quận:

```python
groups = {district: [] for district in districts}
```

Trong phiên bản đã sửa, mỗi giá trị khởi tạo có `id()` độc lập. `setdefault`
chỉ lưu list mặc định khi khóa chưa tồn tại; biểu thức `[]` vẫn được đánh giá
mỗi lần gọi, nhưng list mặc định dư thừa không được lưu khi khóa đã có.

### 2.2. `"Khác"` chỉ giữ chuyến cuối

`groups["Khác"] = [code]` gán một list mới vào cùng một khóa ở mỗi lần gặp
quận ngoài danh sách. Giá trị trước bị thay thế. Sửa bằng
`groups.setdefault(group_name, []).append(code)`: `setdefault` trả list hiện
có hoặc tạo và lưu list rỗng nếu khóa chưa tồn tại, sau đó `append` giữ chuyến
mới cùng các chuyến trước theo thứ tự.

Hai cách phổ biến đều có độ phức tạp trung bình O(1) cho tra cứu/cập nhật khóa
và append:

- `setdefault(key, []).append(code)` ngắn gọn; biểu thức `[]` được tạo khi gọi,
  nhưng list đó chỉ được lưu nếu khóa chưa tồn tại.
- `if key not in groups: groups[key] = []; groups[key].append(code)` rõ từng
  bước nhưng thường thực hiện một lần kiểm tra khóa và có thể thêm lần tra cứu
  nữa. Độ phức tạp Big-O không đổi; với dictionary, cả hai đều trung bình O(1).

### 2.3. Chọn sai quận đông nhất

`max(groups, key=len)` lặp qua **các khóa** và gọi `len` trên từng khóa; với
chuỗi tên quận, nó so sánh độ dài tên, không phải số mã chuyến trong list.
Trong kịch bản ban đầu, `"Hai Bà Trưng"` có tên dài nhất nên được trả về,
dù không có chuyến riêng nào.

Hàm `busiest` đã sửa lặp qua `groups.items()` và so sánh
`len(groups[district])`. Chỉ thay quận dẫn đầu khi số chuyến lớn hơn; do đó
trường hợp bằng nhau giữ nguyên quận xuất hiện trước trong dictionary. Với
dictionary rỗng, hàm trả `None`.

## 3. Quy tắc khi số chuyến bằng nhau

- `if count > max_count:` chỉ cập nhật khi tìm thấy số chuyến **lớn hơn**.
  Nếu bằng nhau, quận được gặp trước tiếp tục được chọn.
- `if count >= max_count:` cũng cập nhật khi bằng nhau. Vì vòng lặp đi theo thứ
  tự dictionary, quận xuất hiện sau sẽ thay thế quận trước.

Đặc tả yêu cầu ưu tiên quận xuất hiện trước, nên dùng `>` chứ không dùng `>=`.

## 4. Độ phức tạp

Gọi `n` là số chuyến và `k` là số quận theo dõi:

- Khởi tạo `k` list mất O(k).
- Duyệt `n` chuyến, mỗi chuyến tra khóa trong dictionary và append trung bình
  O(1), nên `group_by_district` có thời gian trung bình O(n + k).
- `district in groups` tra cứu dictionary bằng hash, trung bình O(1); trường
  hợp xấu do va chạm hash có thể lên O(k). Nếu kiểm tra
  `district in districts`, đây là tìm kiếm tuyến tính trên list, O(k) mỗi
  chuyến, dẫn đến O(nk) cho phần gom nhóm.
- Bộ nhớ cho kết quả là O(n + k): tối đa `n` mã chuyến được lưu trong các list
  và có `k` list theo dõi (cộng thêm khóa/list `"Khác"` nếu cần). Ngoài cấu
  trúc kết quả, phần xử lý dùng O(1) bộ nhớ phụ.
- `busiest` duyệt `m` khóa trong `groups`, nên mất O(m) thời gian và O(1) bộ
  nhớ phụ; `m` tối đa là `k + 1`.

Tra cứu dictionary có độ phức tạp **trung bình** O(1) nhờ hash key; O(1) không
phải bảo đảm cho mọi trường hợp xấu nhất.

## 5. Bộ dữ liệu kiểm thử

Các kết quả thực tế dưới đây được chạy trên phiên bản đã sửa. `"Đông nhất"`
được tính bằng `busiest(groups)`.

| Trường hợp và input | Kết quả mong đợi (`groups`; đông nhất) | Kết quả thực tế | Trạng thái |
|---|---|---|---|
| Không có chuyến: `trips=[]`, `districts=["Ba Đình", "Cầu Giấy"]` | `{"Ba Đình": [], "Cầu Giấy": []}`; `"Ba Đình"` | Giống kết quả mong đợi | PASS |
| Tất cả chuyến ngoài danh sách: `trips=[("CX1", "Long Biên"), ("CX2", "Gia Lâm")]`, `districts=["Ba Đình"]` | `{"Ba Đình": [], "Khác": ["CX1", "CX2"]}`; `"Khác"` | Giống kết quả mong đợi | PASS |
| Danh sách theo dõi rỗng: `trips=[("CX1", "Long Biên"), ("CX2", "Gia Lâm")]`, `districts=[]` | `{"Khác": ["CX1", "CX2"]}`; `"Khác"` | Giống kết quả mong đợi | PASS |
| Hai quận bằng số chuyến: `trips=[("CX1", "Q1"), ("CX2", "Q2")]`, `districts=["Q2", "Q1"]` | `{"Q2": ["CX2"], "Q1": ["CX1"]}`; `"Q2"` | Giống kết quả mong đợi | PASS |
| Tên dài nhất có ít chuyến nhất: `trips=[("CX1", "A"), ("CX2", "A"), ("CX3", "Quận có tên dài nhất")]`, `districts=["Quận có tên dài nhất", "A"]` | `{"Quận có tên dài nhất": ["CX3"], "A": ["CX1", "CX2"]}`; `"A"` | Giống kết quả mong đợi | PASS |

## 6. Thứ tự khóa dictionary

Dictionary comprehension thêm các quận theo thứ tự lặp của `districts`, nên
các khóa theo dõi giữ đúng thứ tự đầu vào. `"Khác"` chưa được tạo trong phần
khởi tạo; nó chỉ được thêm bằng `setdefault` khi gặp chuyến ngoài danh sách,
do đó đứng sau các khóa theo dõi. Từ Python 3.7, thứ tự chèn là một phần bảo
đảm của ngôn ngữ (CPython đã duy trì thứ tự này từ Python 3.6). Vì thứ tự đã
đúng ngay lúc tạo, không cần sắp xếp dictionary.
