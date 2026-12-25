# Muse Video Studio

Ứng dụng cá nhân chạy một tiến trình trên Linux, Python 3.11+, Chrome desktop. Từ thư mục này chạy `bash start.sh` rồi mở http://127.0.0.1:8000. Dừng bằng Ctrl+C. Giữ một tiến trình duy nhất cho cùng thư mục dữ liệu.

## Ý tưởng, hình ảnh và lồng tiếng

Trong **Kịch bản**, bấm **Tìm ý tưởng**. Chọn thể loại, nhập nhân vật nếu muốn, rồi **Đổi gợi ý**. Ba đề xuất được ghép từ mẫu cục bộ, không gửi dữ liệu ra ngoài. Bấm **Dùng ý tưởng** để đưa ba diễn biến vào kịch bản. Chọn phong cách trước khi tạo video. Mục **Tinh chỉnh** cho phép sửa mô tả hình ảnh, ánh sáng và chuyển động.

- **Âm thanh gốc** giữ cách xử lý cũ.
- **Đọc lời từng cảnh trên máy** dùng thư viện eSpeak NG trên Linux (`libespeak-ng.so.1` và dữ liệu giọng). Nghe thử câu mẫu hoặc từng lời thoại trước khi tạo. Sau khi chia cảnh, kiểm tra lời đọc bên dưới từng hành động. Cảnh trống không đọc. Giọng tổng hợp được tăng tốc tối đa hai lần nếu câu dài. Chọn sắc thái để hướng dẫn AI viết lời, giọng cục bộ điều chỉnh bằng ngôn ngữ, giới tính và tốc độ.
- **Yêu cầu Muse tạo thoại** đưa hướng dẫn giọng và lời vào prompt từng cảnh. Giọng và độ khớp khẩu hình phụ thuộc Muse.
- **Dùng bản thu riêng** nhận MP3, WAV, AAC, OGG hoặc M4A. Bản thu chạy từ đầu, không lặp, cắt ở cuối phim. Với giọng máy và bản thu, có thể hạ âm thanh gốc về 0% để tránh chồng giọng.
- Với dự án đã đủ clip, **Xuất lại âm thanh · Giữ clip cũ** chỉ cập nhật lời, giọng và nhạc nền, không gửi cảnh cho Muse. Thay đổi hình ảnh hoặc muốn Muse tạo lại thoại cần tạo clip mới.

## Phim từ 15 giây đến 10 phút

- Mặc định **3 phút** với **36 cảnh × 5 giây**. Chọn mốc có sẵn, kéo thanh thời lượng hoặc nhập giây. **Theo kịch bản** giữ cách chia từng dòng. Các dự án cũ không bị tự chia lại.
- **Chia cảnh** dùng model đã cấu hình hoặc dàn cảnh mẫu cục bộ. Với một ý tưởng ngắn, chế độ cục bộ áp dụng một diễn biến mẫu. Nên viết mỗi diễn biến trên một dòng để giữ cốt truyện riêng. Khi thay thời lượng, bấm **Chia lại** nếu đã có cảnh.
- **Viết kịch bản bằng Muse Chat** là tùy chọn riêng. Trong Tài khoản, mở Chrome, đăng nhập và bấm Tiếp tục để có trạng thái Đã nhận diện Chat. Quay về Kịch bản, chọn thời lượng và bấm viết bằng Muse. Mỗi nhóm tối đa 10 cảnh dùng một tin nhắn, gồm ý tưởng, tên nhân vật và diễn biến trước. Giữ Chrome mở. Tool chỉ nhận khối JSON có mã của yêu cầu hiện tại. Nếu Muse trả sai định dạng, danh sách cũ vẫn được giữ.
- Xem lại kịch bản trước khi bấm **Tạo video**. Kiểm tra các dự án khác trong hàng đợi trước khi bật tạo qua Chat. Tạm dừng những dự án chưa muốn chạy. Lỗi chất lượng (đen/đứng hình, mờ, lệch nhân vật) có thể thử lại tối đa 2 lần; riêng lỗi **chỉ sai thời lượng** sẽ chuyển thẳng **Cần duyệt** để tránh tốn thêm lượt.
- Kế hoạch theo thời lượng dùng chuyển cảnh cắt thẳng. Nếu mục tiêu không chia hết cho số giây mỗi cảnh, phần dư cuối phim sẽ bị cắt. Fade, dissolve, chỉnh sửa thủ công và sai lệch thời lượng từ Muse có thể thay đổi tổng thời gian. FFmpeg ghép theo nhóm tối đa 10 đầu vào, dùng tệp MOV tạm, trộn nhạc một lần ở bản cuối. Cần đủ chỗ trống cho các tệp trung gian.
- Nếu Muse đã tạo xong nhưng tải thất bại, ở **Dựng & duyệt** chọn **Nhận lại MP4 từ Muse** cho cảnh đang chờ (nếu đã bắt được `thread_url`, Studio mở thẳng cuộc trò chuyện đó và có link **Mở thread Muse ↗** trên thẻ cảnh). Bấm **Tạo lại** sẽ xóa link thread cũ của các cảnh reset trong cùng chương. Trong đúng tab vừa mở, vào cuộc trò chuyện cũ và bấm **… → Download** trong vòng 5 phút.

## Dựng video

1. Vào **Tài khoản**, nhập tên gợi nhớ, thêm tài khoản và chọn **Mở Chrome**. Đăng nhập thủ công trên Muse và chờ ô Message trong Chat hoặc mở trang có ô prompt cùng nút tạo video. Giữ tab mở, quay về Studio bấm **Tiếp tục**. Trình duyệt sẽ đóng sau khi kiểm tra. Mỗi tài khoản có một profile riêng.
2. Nhập nhân vật, ảnh và phong cách trước khi chia cảnh. Có thể chọn lại nhân vật trong từng cảnh. Nhạc nền do người dùng cung cấp. Ảnh tối đa 12 MiB/tệp, nhạc 150 MiB.
3. Nhập kịch bản, chọn tỷ lệ và số giây phù hợp model. Không có LLM thì mỗi dòng là một cảnh, một đoạn đơn được tách theo câu. Dòng trống ngăn chương. Nút **Tạo video** tự chia khi danh sách đang trống. Nếu đã có cảnh, bấm **Chia cảnh** để thay danh sách từ văn bản mới.
4. Kiểm tra bảng **Dựng & duyệt**. Kết quả đạt QC sẽ tự ghép và xuất. Cảnh lỗi QC thử lại tối đa hai lần. Có thể duyệt nếu trích được frame, hoặc chỉnh prompt và tạo lại cả phần sau trong chương. Lưu sửa đổi giữ clip không đổi và làm mới từ cảnh có đầu vào thay đổi đến hết chương tương ứng. Tạm dừng ngăn nhận cảnh mới, cảnh đang tạo sẽ chạy tiếp.
5. Khi mất phiên, hết quota hoặc cần xác minh, xử lý trong **Mở Chrome** rồi bấm **Tiếp tục**. Nếu trình duyệt bị đóng sau khi đã gửi prompt hoặc máy bị tắt, hãy kiểm tra lịch sử Muse trước khi chạy lại vì có thể bị tính thêm lượt.

## Khi mất kết nối

- Studio dùng khóa tiến trình trên Linux để một thư mục dữ liệu chỉ có một bộ điều phối. Trong Kịch bản hoặc Dựng & duyệt có thể chỉ định tài khoản cho từng dự án; tùy chọn **Dùng acc rảnh khác khi acc chính bận/lỗi** (`account_failover`, mặc định tắt) cho phép tự mượn tài khoản `ready` khác khi tài khoản chính tạm bận hoặc lỗi.
- Trong **Tổng quan** có ô lọc và nút **Xem thêm nhật ký** (`GET /api/events?limit&offset&q`) để tra lại log cũ ngoài 40 dòng mới nhất, cùng nút **Kiểm tra file rác** (`POST /api/storage/cleanup`, mặc định `dry_run=true`, chỉ xóa file mồ côi cũ hơn 1 giờ khi không có tác vụ đang chạy).
- Trước khi bấm gửi, Studio ghi trạng thái vào SQLite. Sau sự cố, cảnh chưa tới bước gửi có thể chạy tiếp. Cảnh đã tới bước gửi nhưng chưa xác nhận kết quả sẽ dừng để kiểm tra lịch sử. Nếu đã lưu MP4, dùng **Kiểm tra lại MP4** để chạy lại QC.
- Có thể nhập tệp MP4 đã tải trên máy từ màn hình **Dựng & duyệt** khi phim đang tạm dừng, là bản nháp hoặc cần duyệt. Tệp nhận lại không đạt QC sẽ chờ quyết định của người dùng.

## Kết nối Muse

Trang chia sẻ chưa được xác minh là trang tạo video. Driver khởi động ở https://muse.ai/ và lưu URL tab phù hợp trong profile khi đăng nhập. Chỉ dùng trang HTTPS thuộc muse.ai. Nếu không tìm thấy trang phù hợp, kiểm tra `backend/app/drivers/selectors.json` với giao diện tài khoản. Các selector ban đầu là dự đoán, chưa kiểm chứng với tài khoản thật.

- Ở trang video cần đúng một ô prompt và một nút tạo. Với Muse Chat, sau khi nhận diện, chọn **Bật tạo video qua Chat** để cho phép gửi prompt và ảnh của hàng đợi. Driver dùng nút gửi hoặc Enter. Đã nhận được MP4 qua thao tác tải tay trong Muse Chat. Tải tự động phụ thuộc giao diện Muse. Thời lượng và tỷ lệ được ghi trong prompt. Nếu Muse dùng menu riêng, đặt thông số tương ứng trên web trước. Đầu ra chuẩn hóa theo tỷ lệ đã chọn.
- Hỗ trợ input file trực tiếp. Nếu thiếu ô start frame riêng, frame nối đứng đầu danh sách ảnh và chiếm ưu tiên khi chỉ chọn được một ảnh (nếu input không có `multiple`, nhật ký sẽ ghi cảnh báo số ảnh bị bỏ qua). Không thể đảm bảo model coi ảnh đó là frame mở đầu. Chỉ dùng Extend khi có nút duy nhất trong trang hiện tại, hãy bật khi trang gắn với đúng clip.
- Trong **Tài khoản**, nút **Kiểm tra selector** (`POST /api/accounts/{aid}/probe`) kiểm tra read-only các selector chính trong `selectors.json` mà không gửi prompt hay tốn lượt.
- Chờ nút tải mới hoặc nguồn video MP4 HTTPS mới (chuẩn hóa `content-type`, dừng sớm nếu lỗi DOM liên tiếp). Blob cần nút tải. Không có cơ chế vượt CAPTCHA. Thời gian chờ tối đa 15 phút. Cấu hình bằng `MUSE_WORKERS` (1–2), `MUSE_COOLDOWN` (giây), `MUSE_CHANNEL` (mặc định `chrome`), `MUSE_DURATION_TOLERANCE` (mặc định `0.15`, sai số thời lượng trước khi cảnh báo). Clip sai tỉ lệ khung so với `aspect` được ghi cảnh báo trong ghi chú cảnh (không tự thử lại).
- Mỗi lần tạo thực gửi prompt và ảnh tới Muse và có thể tiêu hao hạn mức. Không chia sẻ thư mục data, nơi chứa phiên trình duyệt, URL riêng, ảnh chẩn đoán, SQLite, tài sản và video. Gỡ tài khoản khỏi danh sách vẫn giữ profile. Không mở cổng cho máy khác. Video lưu tại data/outputs/final.

## Model tùy chọn

Dùng endpoint tương thích OpenAI Chat Completions hỗ trợ JSON. Đặt biến môi trường trước khi chạy. STUDIO_LLM_URL mặc định http://127.0.0.1:11434/v1/chat/completions. STUDIO_PLANNER là tên model viết storyboard, STUDIO_VISION là tên model chấm ba frame và ảnh gốc, STUDIO_LLM_KEY là khóa nếu cần. Để trống tên model để tắt. Endpoint bên ngoài nhận nội dung tương ứng nếu bật. Điểm dưới 7/10 kích hoạt retry.

## Cài trên máy mới

Chỉ chạy khi đã duyệt cài các dependency. Dự án hiện tại đã cài sẵn. Với Linux x64 có sẵn Chrome, Node và npm:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
(cd frontend && npm ci --ignore-scripts)
chmod u+x frontend/node_modules/@ffprobe-installer/linux-x64/ffprobe
bash start.sh
```

Ưu tiên FFmpeg và ffprobe trên PATH, sau đó dùng imageio-ffmpeg và ffprobe cục bộ. Khi thiếu ffprobe dùng OpenCV và FFmpeg để dò stream. Kiểm thử không gửi dữ liệu tới Muse:

```sh
.venv/bin/python -m unittest discover -s tests -v
node tests/ui.cjs
node tests/interaction.cjs
```
