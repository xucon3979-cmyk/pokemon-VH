# Quy chuẩn Việt hóa

- Giữ nguyên tên Pokémon, Move, Ability, Item; dịch mô tả và lời thoại. Không tự ý đổi tên địa danh hoặc tên nhân vật nếu chưa có bảng thuật ngữ.
- Bạn bè cùng tuổi: mình/cậu hoặc tớ/cậu nhất quán theo cảnh; người lớn với trẻ: cô/chú/bác/thầy/cháu theo nhân vật; nhân vật phản diện tùy ngữ cảnh. Không thay thế đại từ hàng loạt.
- Giữ thứ tự mã điều khiển và biến động; các chuỗi dạng `\xHHHH` là dữ liệu kỹ thuật, không dịch. Giữ cả các tham số mã điều khiển. Kiểm tra font tiếng Việt thực tế trước khi đóng gói.
- Mỗi mục có ID kho:nhóm:section:entry và mã băm nội dung nguồn. Trạng thái: pending, draft, reviewed, keep. keep chỉ khi đã xác nhận không cần dịch.
- Không tính mục trống hay tên riêng là câu đã dịch; không coi tỷ lệ có dấu tiếng Việt là độ hoàn thiện.
- Bản R2 v1.0.6 chỉ là nguồn tham khảo. Không tái sử dụng theo ID đơn thuần, cần khớp nội dung và ngữ cảnh.

## Chạy trích xuất trên Windows
Cài Python 3.10 trở lên. Mở PowerShell tại repository:

    py -m pip install -r requirements.txt
    py tools/extract.py "D:\Games\Boundless Black 2 v1.0.8.nds" --out work/v108

Sửa đường dẫn ROM cho đúng máy. File work/v108/manifest.json chứa thống kê; story.jsonl và system.jsonl chứa văn bản, mã gốc và trạng thái. Không commit thư mục work lên GitHub. Nếu công cụ báo lỗi, giữ manifest và dòng lỗi để sửa bộ giải mã. Công cụ đang ở giai đoạn thử nghiệm, chưa được chạy với ROM thật.

## Tiêu chí phát hành
Kiểm kê không còn lỗi chưa xử lý; tất cả mục cần dịch đã duyệt; mã điều khiển không đổi; round-trip; font và tràn khung được kiểm tra; ROM đích và BPS đúng checksum; kiểm thử cốt truyện chính, NPC, hậu game, Union Room, chiến đấu và lưu/tải.
