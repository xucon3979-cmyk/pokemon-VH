# Pokémon Boundless Black 2 v1.0.8 — Việt hóa

Mục tiêu: dịch toàn bộ lời thoại cốt truyện, NPC, nhiệm vụ phụ, hậu game, giao diện và mô tả. Giữ nguyên tên Pokémon, Move, Ability, Item tiếng Anh. Không thay đổi cơ chế game.

## Trạng thái
Đang khởi tạo; ROM v1.0.8 chưa đọc được trong môi trường thực thi. Chưa xác minh số lượng lời thoại, chưa có bản dịch v1.0.8, chưa có patch phát hành. R2 dành cho v1.0.6 không được áp trực tiếp vào v1.0.8. Khi có dữ liệu, chỉ tái sử dụng bản dịch đã đối chiếu chính xác văn bản nguồn và ngữ cảnh.

## Quy trình
1. Trích xuất hai kho văn bản Gen V dự kiến `a/0/0/2` (system) và `a/0/0/3` (story), xác minh trên ROM thật.
2. Ghi nhận SHA-256 ROM, số nhóm, số mục, các mã điều khiển và văn bản nén.
3. Dịch theo cảnh, đánh dấu tên riêng không dịch, giữ mã điều khiển, rà soát xưng hô.
4. Kiểm tra toàn bộ mục; kiểm tra font, độ rộng, script và round-trip trước khi đóng gói.
5. Tạo BPS đúng ROM nguồn, xác minh CRC, chạy thử trên giả lập.

Không đưa ROM, save, tài nguyên gốc hay bản dump tiếng Anh lên repository công khai. Dữ liệu trích xuất dùng cục bộ; chỉ phát hành patch khi có quyền và đã kiểm thử. Xem `docs/` và `tools/` khi có các commit tiếp theo.

Tham khảo định dạng Gen V: https://github.com/Dabomstew/universal-pokemon-randomizer/blob/master/src/pptxt/PPTxtHandler.java
