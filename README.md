# Khangnhoem.very.to — Local website + CMS

## Chạy website
- Mở `index.html` bằng Chrome hoặc Edge.

## Mở quản trị riêng trên máy
- Mở `admin.html` bằng Chrome hoặc Edge.
- Nhấp trực tiếp vào phần tử muốn sửa trong khung LIVE PREVIEW.
- Chỉnh HTML, màu chữ, màu nền, cỡ chữ, liên kết, ảnh, alt/title hoặc ẩn/hiện.
- Bấm **Áp dụng thay đổi** để xem ngay.
- Bấm **Lưu trên máy này** để lưu thay đổi trong localStorage của trình duyệt.
- Bấm **Xuất HTML mới** để tải `index-published.html`.

## Đưa bản đã sửa vào sử dụng
- Đổi tên `index-published.html` thành `index.html`.
- Chép đè vào thư mục `Khangnhoem.very.to`, đặt cùng cấp với `style.css`, `script.js`, `cms-bridge.js` và thư mục `assets`.
- Giữ nguyên `style.css`, `script.js`, `cms-bridge.js` và `assets`.

## Lưu ý riêng tư / lưu trữ
- CMS là công cụ local, không có trang đăng nhập online và không được liên kết từ trang chủ.
- Các thay đổi nháp được lưu trong localStorage của trình duyệt đang dùng. Nên dùng cùng một trình duyệt và cùng thư mục website.
- File xuất HTML chứa các chỉnh sửa trực tiếp để có thể thay cho `index.html`.
- Đây là bộ công cụ HTML tĩnh; không có backend hay cơ sở dữ liệu từ xa.


## Kéo thả bố cục (CMS 1.1)
- Mở `admin.html` bằng Chrome hoặc Edge.
- Nhấn nút `↕ Kéo thả: Tắt` trên thanh trên cùng để bật chế độ sắp xếp.
- Kéo một thành phần và thả lên một thành phần cùng cấp để đổi vị trí.
- Tắt chế độ kéo thả, nhấn `Lưu trên máy này`, sau đó `Xuất HTML mới` để tạo bản xuất bản.
- Chỉ kéo các khối cùng cấp; kéo thả không thay thế việc thêm/xóa cấu trúc HTML phức tạp.


## CMS 2.0 — Visual Builder
- Mở `admin.html` bằng Chrome hoặc Edge.
- Thêm widget từ thư viện bên trái: tiêu đề, văn bản, nút, thông báo, card, hai cột, spacer, ảnh và video placeholder.
- Nhấp phần tử trong Live Canvas để chỉnh nội dung, liên kết, màu sắc, cỡ chữ, bo góc, padding, chiều rộng và căn chữ.
- Bật Kéo thả để sắp xếp các phần tử cùng cấp. Có nhân đôi, xóa, sửa chữ trực tiếp, Undo/Redo.
- Tải ảnh từ máy (tối đa 5 MB); ảnh được nhúng vào HTML xuất bản.
- Nhấn Xuất HTML để tải `Khangnhoem-index.html`; đặt file cạnh `style.css`, `script.js`, `cms-bridge.js` và thư mục `assets`. File xuất không cần CMS để hiển thị.
- CMS hoạt động local, không có tài khoản online. Không dùng để bảo vệ nội dung khi website được public.


## CMS 2.1 — Nested Builder
- Thêm vùng chứa (Container), bố cục 2 cột, 3 cột và lưới 2×2.
- Có thể kéo widget thả vào vùng chứa/cột có viền nhận thả để tạo bố cục lồng nhau.
- Thêm widget: trích dẫn, danh sách, nhãn, bộ sưu tập ảnh và nội dung mở rộng.
- Kéo gần mép phần tử để sắp xếp cùng cấp; thả vào vùng chứa để đưa phần tử vào bên trong.
- Mọi thao tác vẫn có Undo/Redo, lưu nháp cục bộ và xuất HTML.

Mở `admin.html` bằng Chrome/Edge. Nên giữ bản CMS 2.0 làm bản dự phòng trước khi thay thế.

## Đăng website lên GitHub Pages

Workflow `.github/workflows/deploy-pages.yml` tự đăng website mỗi khi có commit mới lên nhánh `main`. Workflow chỉ phát hành `index.html`, `style.css`, `script.js`, `cms-bridge.js` và `assets`; trang quản trị `admin.html` không được đưa lên website công khai.

1. Tạo một repository GitHub và đẩy toàn bộ thư mục dự án này lên nhánh `main`.
2. Trong **Settings → Pages**, chọn **GitHub Actions** làm nguồn phát hành.
3. Chờ workflow **Deploy website to GitHub Pages** chạy xong. GitHub sẽ hiển thị địa chỉ website trong phần Pages.

GitHub Pages cần repository public trên gói Free; gói trả phí có thể cho phép Pages từ repository private. Website được phát hành sẽ công khai, trừ cấu hình private Pages dành cho GitHub Enterprise.

## Cập nhật nội dung đã xuất bản

1. Mở `admin.html` cục bộ bằng Chrome hoặc Edge và sửa trang.
2. Bấm **Xuất HTML**. Đổi tên file tải về `Khangnhoem-index.html` thành `index.html`, rồi chép đè `index.html` trong thư mục dự án.
3. Commit và push thay đổi lên nhánh `main`. GitHub Actions sẽ tự phát hành bản mới.

CMS vẫn lưu bản nháp trong trình duyệt hiện tại. GitHub Pages chỉ host website tĩnh; nó không cung cấp đăng nhập CMS hoặc nút lưu trực tiếp lên máy chủ.
