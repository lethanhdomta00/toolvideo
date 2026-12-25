# Hướng dẫn sử dụng Muse Video Studio

**Mục tiêu lần đầu:** làm một phim 30 giây gồm 6 cảnh, nghe thử lời đọc và lưu MP4. Khi đã thử thành công, mày có thể tăng lên 3 phút hoặc 10 phút.

**Mở nhanh** · [Studio trên máy](http://127.0.0.1:8000) · [Bài thực hành](#phim-dau) · [Tìm ý tưởng](#y-tuong) · [Lồng tiếng](#giong) · [Phim dài](#phim-dai) · [Nhận lại clip](#nhan-lai) · [Sửa lỗi](#loi)

> **Trước khi bấm tạo:** Studio mặc định 3 phút, tương đương 36 cảnh nếu mỗi cảnh dài 5 giây. Muốn thử ít lượt, hãy chọn **30 giây**. Khi bật tài khoản, mọi dự án đang chờ đều có thể chạy. Kiểm tra **Tổng quan** trước.

<a id="mo"></a>
## 1. Mở Studio và nhận biết hai cửa sổ

Thử mở [http://127.0.0.1:8000](http://127.0.0.1:8000). Nếu Studio đã hiện thì bỏ qua lệnh dưới đây. Nếu trang không kết nối được, mở Terminal trên máy đã cài tool rồi chạy:

```bash
cd /home/domixi/Downloads/APP_setting/APP_good/TOOL_123/muse-video-studio
bash start.sh
```

Giữ Terminal mở trong lúc làm phim. Khi thấy dòng `Uvicorn running`, mở lại địa chỉ trên. Nếu giao diện còn cũ, lưu bản nháp trước khi nhấn **Ctrl + Shift + R**.

| Cửa sổ | Mày làm gì ở đây? |
|---|---|
| **Studio** tại `127.0.0.1:8000` | Nhập ý tưởng, chọn giọng, quản lý tài khoản, bấm **Tiếp tục**, xem tiến độ và tải phim cuối. |
| **Chrome của Muse** tại `muse.ai` | Đăng nhập, xác minh khi được yêu cầu, xem Muse tạo clip hoặc nhận lại clip cũ. Studio tự mở cửa sổ này. |

Trong Studio, **Tổng quan** có danh sách phim và nhật ký. **Gần đây** mở nhanh dự án đã lưu. **Dự án mới** bắt đầu một phim khác. Lưu công việc đang sửa trước khi chuyển dự án.

<a id="phim-dau"></a>
## 2. Làm thử phim 30 giây từ đầu đến cuối

### Bước 1 · Kiểm tra hàng đợi

Vào **Tổng quan**. Nếu thấy phim cũ ở trạng thái **Trong hàng đợi** mà chưa muốn chạy, bấm tên phim → **Tạm dừng sau cảnh đang chạy**. Cảnh đã gửi vẫn có thể hoàn thành và tính lượt.

### Bước 2 · Soạn phim ngay trong Studio

1. Chọn **Dự án mới** → **Kịch bản**. Đặt tên *Milo và chiếc khăn đỏ*.
2. Chọn **Hoạt hình 3D**, **30 giây**, **Giây / cảnh** bằng **5**, tỷ lệ **16:9**. Nếu làm video dọc, chọn **9:16**.
3. Chọn **Đọc lời từng cảnh trên máy**, tiếng Việt, tốc độ **165 từ/phút**. Bấm **Nghe thử**. Muốn thử hình trước thì chọn **Âm thanh gốc**.
4. Dán sáu dòng sau vào ô kịch bản. Giữ các dòng liền nhau để Studio nối cảnh trong cùng một chương.

```text
Milo ngồi trước hiên nhà, nhìn một chiếc khăn đỏ bay qua cổng.
Milo chạy theo chiếc khăn dọc con đường lát đá sau mưa.
Chiếc khăn mắc trên cành thấp bên bờ suối, Milo dừng lại.
Milo nhón chân, nhẹ nhàng ngậm lấy một góc khăn.
Milo mang khăn về phía cô bé đang tìm bên cổng nhà.
Cô bé nhận khăn và ôm Milo, nắng chiều phủ lên hiên nhà.
```

### Bước 3 · Giữ nhân vật nhất quán

Vào **Nhân vật & phong cách** → **Thêm nhân vật**. Đặt tên `Milo`. Nhập mô tả *Chó con lông vàng nâu, tai cụp, đốm trắng hình giọt nước trên trán*. Ô trang phục ghi *Vòng cổ xanh, thẻ bạc tròn*. Nếu có, thêm một ảnh rõ mặt và một ảnh toàn thân.

Quay lại **Kịch bản** → **Chia cảnh**. Kiểm tra có **6 cảnh · 0:30**. Bấm tên từng cảnh để mở chi tiết, kiểm tra đã chọn Milo. Nếu thêm nhân vật sau khi chia, mày cần tự đánh dấu nhân vật trong các cảnh tương ứng.

### Bước 4 · Kiểm tra lời đọc rồi lưu

Phần mô tả hành động giúp Muse tạo hình. Ô **Lời đọc cảnh** chứa câu sẽ phát thành tiếng. Nếu Studio đã điền câu dài, thay bằng các câu ngắn dưới đây. Bấm **Nghe** cạnh mỗi câu để kiểm tra.

| Cảnh | Lời đọc gợi ý |
|---|---|
| 1 | Một chiếc khăn đỏ bay qua cổng. |
| 2 | Milo lập tức đuổi theo. |
| 3 | Kìa, chiếc khăn mắc bên bờ suối! |
| 4 | Nhẹ thôi, Milo ơi. |
| 5 | Có ai đang tìm nó thế nhỉ? |
| 6 | Hóa ra là cô bạn nhỏ của Milo. |

Trong **Kịch bản** hoặc khi chỉnh phong cách, dùng **Ctrl + S** (Mac dùng **⌘ + S**) để lưu nháp. Studio cũng giữ tạm phần đang sửa trong tab để khôi phục khi tải lại trang. Hãy lưu trước khi đóng tab. Nếu một tab khác đã lưu dự án, chọn **Lưu thành bản sao** để giữ phần đang sửa riêng.

Nếu vừa xóa nhầm một cảnh, bấm **Hoàn tác**. Khi sửa phần kịch bản tổng, bấm **Chia lại** nếu muốn thay danh sách cảnh hiện có.

Bấm **Lưu nháp**. Studio chuyển sang **Dựng & duyệt**. Đến đây mày đã có thể xem lại kế hoạch mà chưa cần gửi cảnh nào cho Muse.

### Bước 5 · Kết nối tài khoản rồi chạy

1. Mở **Tài khoản**. Nếu đã có tài khoản, dùng lại dòng đó. Nếu chưa có, điền tên gợi nhớ, ví dụ `ADMIN`, rồi bấm **Thêm tài khoản**. Ô này chỉ cần tên gợi nhớ.
2. Bấm **Mở Chrome**. Trong cửa sổ vừa mở, đăng nhập Muse và đợi thấy ô **Message**. Làm xác minh nếu Muse yêu cầu.
3. Giữ cửa sổ đó mở, quay về **Studio → Tài khoản → Tiếp tục**. Chrome có thể tự đóng sau khi kiểm tra.
4. Khi thấy **Đã nhận diện Chat**, có thể bấm **Kiểm tra selector** (chỉ đọc, không gửi prompt hay tốn lượt) để xác nhận ô nhập, ảnh ref và cảnh báo phiên khớp trên trang Muse. Sau đó kiểm tra lại hàng đợi rồi chọn **Bật tạo video qua Chat**. Đọc danh sách hiện ra trước khi xác nhận. Nếu đã thấy **Sẵn sàng**, bỏ qua bước bật.
5. Mở *Milo và chiếc khăn đỏ* từ **Gần đây** → **Dựng & duyệt → Tạo video**. Kiểm tra số clip giữ lại, số cảnh cần tạo và tài khoản. Chọn **Quay lại** để hủy hoặc **Tạo video** để xác nhận. Nếu đã thấy **Đang tạo** hoặc **Trong hàng đợi**, đừng bấm tạo lần nữa.

> **Muốn Muse viết kịch bản trước?** Dừng tại **Đã nhận diện Chat** và làm theo [mục 3](#y-tuong). Nút viết kịch bản chỉ hiện khi có tài khoản ở trạng thái này và đã chọn thời lượng cụ thể.

**Chọn tài khoản cho từng phim:** trong **Kịch bản → Tài khoản tạo video**, để **Tự chọn tài khoản rảnh** nếu muốn Studio tự điều phối. Chọn một tài khoản cụ thể để chỉ gửi cảnh của phim đó qua tài khoản này. Khi tài khoản bận hoặc hết phiên, dự án sẽ chờ — hoặc tick **Dùng acc rảnh khác khi acc chính bận/lỗi** trong **Dựng & duyệt** nếu muốn tự chuyển sang tài khoản sẵn sàng khác. Để đổi tài khoản chính mà vẫn giữ clip, tạm dừng phim, đợi các cảnh đang chạy xong rồi đổi trong **Dựng & duyệt**.

### Bước 6 · Xem và tải phim

Trong **Dựng & duyệt**, theo dõi số cảnh hoàn tất. Để Chrome tự làm việc, tránh gửi tin hoặc chuyển cuộc trò chuyện trong cửa sổ đó. Khi đủ cảnh đạt kiểm tra, Studio tự ghép hình và âm thanh. Đợi **Hoàn tất** rồi bấm **Tải MP4**.

Nếu bên Muse đã có clip mà Studio chưa nhận, xem [cách nhận lại clip](#nhan-lai) trước khi chọn **Tạo lại**.

<a id="y-tuong"></a>
## 3. Khi bí ý tưởng hoặc muốn viết phim bằng AI

| Nhu cầu | Thao tác |
|---|---|
| Chưa biết làm phim gì | Vào **Kịch bản → Tìm ý tưởng**. Chọn thể loại, nhập nhân vật chính nếu muốn rồi bấm **Đổi gợi ý**. Chọn một trong ba thẻ → **Dùng ý tưởng**. |
| Có sẵn nội dung | Viết mỗi diễn biến một dòng. Dòng trống mở chương mới. Chọn **Theo kịch bản** nếu muốn giữ cách chia theo nội dung. |
| Muốn AI viết từng cảnh | Kết nối đến **Đã nhận diện Chat**, nhập ý tưởng, chọn thời lượng, giọng và nhân vật, sau đó bấm **Viết kịch bản bằng Muse Chat**. |
| Muốn tự viết | Bấm **Thêm cảnh**, nhập hành động, mở tên cảnh để chỉnh các thông số. |

**Tìm ý tưởng** ghép các mẫu trên máy theo thể loại phiêu lưu, cảm động, hài hước hoặc kỳ ảo. Có thể đổi gợi ý nhiều lần mà không dùng hạn mức Muse. Nếu đang sửa dự án khác, hãy lưu trước khi chọn **Dùng ý tưởng**.

**Chia cảnh** dùng dàn cảnh mẫu khi chưa cấu hình model viết kịch bản. Một ý tưởng ngắn có thể cho nhiều cảnh giống nhau. Để câu chuyện rõ hơn, hãy viết cả mục tiêu, trở ngại và kết thúc. Nếu quá nhiều dòng so với số cảnh, tăng thời lượng hoặc chọn **Theo kịch bản**.

**Viết kịch bản bằng Muse Chat** gửi ý tưởng, tên nhân vật và thông tin nối cảnh theo nhóm tối đa 10 cảnh. Phim 36 cảnh cần 4 tin nhắn viết kịch bản, tách biệt với các lượt tạo video. Giữ Chrome mở. Nếu Muse trả sai định dạng, danh sách hiện có vẫn được giữ. Mày có thể chép các diễn biến vào ô kịch bản rồi chia trên máy.

<a id="hinh"></a>
## 4. Chọn phong cách, góc máy và nhân vật

| Muốn có hình ảnh như thế nào? | Chọn |
|---|---|
| Người và cảnh vật chân thực, ánh sáng có chiều sâu | **Điện ảnh** |
| Nét vẽ rõ, màu phẳng hoặc nhân vật tròn khối | **Hoạt hình 2D** hoặc **Hoạt hình 3D** |
| Biểu cảm nổi bật, bối cảnh vẽ chi tiết | **Anime** |
| Mô hình thủ công, chuyển động từng nhịp | **Đất nặn** |
| Nét cọ mềm, màu nhẹ như tranh | **Màu nước** |
| Quan sát đời sống, ánh sáng tự nhiên | **Tài liệu** |

Chọn **Tinh chỉnh** để thay ống kính, ánh sáng, màu sắc, chuyển động hoặc điều cần tránh. Chọn mẫu khác có thể thay các thông số vừa chỉnh. Giữ một mẫu chính xuyên suốt phim nếu muốn hình ảnh liền mạch.

- **Ảnh nhân vật:** JPG, JPEG, PNG hoặc WebP, tối đa 8 ảnh mỗi nhân vật, mỗi ảnh tối đa 12 MiB. Dùng ảnh cùng ngoại hình và trang phục. Chỉ chọn nhân vật thực sự xuất hiện trong cảnh.
- **Nối hình:** trong cùng chương, Studio lấy một khung hình rõ gần cuối cảnh trước để gửi sang cảnh sau. Nếu Muse chỉ hỗ trợ một ảnh, khung nối được ưu tiên. Bấm **Frame cuối** để kiểm tra. Ngoại hình vẫn có thể thay đổi theo kết quả Muse.
- **Chuyển cảnh:** chọn `cut` để cắt thẳng, `dissolve` để hòa hình ngắn, `fade` để chuyển chậm hơn. Chọn `none` cho nối âm thông thường, `J` để nghe cảnh mới sớm hơn, `L` để kéo âm cảnh cũ sang một chút.
- **Ưu tiên Extend:** dành cho trang tạo video có nút nối dài và đang gắn với đúng clip. Khi dùng Muse Chat, cứ để tắt.
- **Sắp xếp:** kéo tay nắm hoặc dùng ↑ ↓. Số chương cần tăng dần hoặc giữ nguyên. Chỉ tách chương khi muốn ngắt mạch nối hình, ví dụ chuyển từ trong nhà sang một thành phố khác.

<a id="giong"></a>
## 5. Lồng tiếng và nhạc nền

| Chế độ | Cách dùng |
|---|---|
| **Âm thanh gốc** | Giữ tiếng của clip Muse. Nếu clip không có tiếng, Studio chèn khoảng im lặng. |
| **Đọc lời từng cảnh trên máy** | Chọn giọng nam hoặc nữ, Việt Bắc/Trung/Nam hoặc Anh Mỹ. Chỉnh 100–250 từ/phút. Nghe thử, rồi sửa lời bên dưới từng cảnh. |
| **Yêu cầu Muse tạo thoại** | Nhập lời, chọn giọng và sắc thái trước khi tạo. Muse quyết định giọng thực tế và độ khớp khẩu hình. |
| **Dùng bản thu riêng** | Tải một tệp đọc sẵn. Bản thu chạy một lần từ đầu phim, phần vượt thời lượng bị cắt. |

Giọng cục bộ dùng eSpeak NG, nghe hơi máy. **Sắc thái kịch bản** hướng dẫn AI viết lời. Với cảnh 5 giây, thử 7–10 từ và nghe lại. Câu dài có thể được tăng tốc tối đa 2 lần. Nếu vẫn quá dài, hãy rút ngắn. Để trống lời ở những cảnh muốn giữ yên tĩnh. Chế độ đọc trên máy cần ít nhất một cảnh có lời.

Vào **Nhân vật & phong cách → Nhạc nền xuyên suốt** để chọn nhạc. Nhạc được lặp cho đủ phim và tự giảm âm khi có tiếng ở đường âm thanh chính. Nhạc và bản thu nhận MP3, WAV, M4A, AAC, OGG, tối đa 150 MiB mỗi tệp. Với giọng máy hoặc bản thu riêng, thử để **Âm thanh gốc** ở 20%. Nếu nghe hai giọng chồng nhau, hạ về 0%.

**Chỉ đổi tiếng của phim đã làm:** mở dự án đủ clip → **Kịch bản** → sửa lời, chọn giọng máy hoặc bản thu → chọn **Xuất lại âm thanh · Giữ clip cũ**. Có thể đổi nhạc nền trước khi xuất. Nút này chỉ lưu phần âm thanh, các chỉnh sửa hình ảnh chưa lưu sẽ mất. Muốn đổi lời do chính Muse nói trong clip thì cần tạo lại clip.

<a id="phim-dai"></a>
## 6. Dự tính số lượt và quản lý phim dài

Trong **Dựng & duyệt**, mỗi trang có tối đa 12 cảnh. Tìm theo số cảnh, nội dung hoặc lời thoại. Chọn **Cần xử lý** để tập trung vào cảnh đang chờ nhận clip hoặc cần duyệt. Xóa từ khóa và đặt lại bộ lọc để xem đủ phim. Trong **Tổng quan**, có thể tìm tên dự án không dấu.

Với **5 giây mỗi cảnh** và chuyển cảnh `cut`:

| Mục tiêu | Số cảnh dự kiến | Tin nhắn nếu nhờ Muse viết |
|---|---:|---:|
| 15 giây | 3 | 1 |
| 30 giây | 6 | 1 |
| 1 phút | 12 | 2 |
| 3 phút | 36 | 4 |
| 5 phút | 60 | 6 |
| 10 phút | 120 | 12 |

Chọn mốc có sẵn hoặc nhập **15–600 giây**. Số cảnh bằng thời lượng chia cho số giây mỗi cảnh, làm tròn lên. Ví dụ 62 giây cần 13 cảnh 5 giây, cắt 3 giây dư ở cuối nếu các clip đúng thời lượng. Chuyển cảnh hòa hình hoặc clip thực tế ngắn hơn có thể làm phim ngắn hơn dự kiến.

Mỗi cảnh thường cần một lượt tạo. Studio kiểm tra thời lượng, tỉ lệ khung, hình đen, đứng hình và độ nét. Lỗi hình đen, đứng hình, mờ hoặc lệch nhân vật có thể thử lại tối đa **2 lần**. Riêng **chỉ sai thời lượng** (vượt ngưỡng `MUSE_DURATION_TOLERANCE`, mặc định 15%) sẽ chuyển thẳng **Cần duyệt** để tránh tốn thêm lượt; sai tỉ lệ khung chỉ ghi cảnh báo trong ghi chú cảnh. Vì vậy số cảnh chỉ là dự kiến, không phải giới hạn chi phí. Thời gian tạo phim phụ thuộc vào Muse, tốc độ tải và máy của mày.

| Nút | Điều xảy ra |
|---|---|
| **Chia lại** | Thay danh sách phân cảnh trong trình chỉnh sửa. Dùng sau khi đổi thời lượng hoặc nội dung. |
| **Tạm dừng sau cảnh đang chạy** | Ngừng nhận cảnh mới. Đợi cảnh đang chạy kết thúc trước khi đóng máy. |
| **Tiếp tục** trong Dựng & duyệt | Đưa dự án đã dừng trở lại hàng đợi, giữ các cảnh đã xong. |
| **Duyệt** | Chấp nhận cảnh cần xem lại nếu có clip và khung hình hợp lệ. |
| **Tạo lại** | Cho phép sửa mô tả rồi tạo lại từ cảnh đó đến hết chương vì các cảnh sau phụ thuộc hình trước. |
| **Xuất lại MP4** | Ghép lại các clip đã đạt kiểm tra. Không gửi yêu cầu tạo cảnh mới. |

> **Khi lưu:** Studio so sánh nội dung gửi Muse và ảnh tham chiếu. Đổi tên phim, nhạc nền hay hiệu ứng chuyển cảnh vẫn giữ clip. Đổi hành động cảnh 3 sẽ làm mới cảnh 3 và phần sau trong cùng chương. Đổi phong cách toàn phim có thể ảnh hưởng mọi cảnh. Hãy xem số clip giữ lại và các cảnh bị ảnh hưởng trong hộp xác nhận. Nếu chỉ muốn tiếp tục, dùng **Tiếp tục**. Nếu chỉ muốn đổi lời đọc hoặc nhạc, dùng **Xuất lại âm thanh · Giữ clip cũ**.

<a id="nhan-lai"></a>
## 7. Muse đã tạo xong nhưng Studio chưa có video

**Đừng bấm Tạo lại ngay.** Trước hết, kiểm tra cuộc trò chuyện cũ để tránh dùng thêm lượt.

1. Nếu cảnh vẫn **Đang tạo**, để Chrome mở. Có thể bấm ảnh xem trước một lần để hiện trình phát. Studio chờ kết quả tối đa khoảng 15 phút sau khi gửi.
2. Nếu thấy **Kiểm tra lịch sử Muse**, Studio đã dừng vì chưa xác định được yêu cầu có tới Muse hay chưa. Đợi các cảnh đang chạy kết thúc. Mở **Dựng & duyệt** rồi bấm **Mở thread Muse ↗** (nếu cảnh đã lưu link cuộc trò chuyện) hoặc chọn **Nhận lại MP4 từ Muse** (tự mở lại thread đã lưu nếu có). Lưu ý: bấm **Tạo lại** sẽ xóa link thread cũ của các cảnh làm lại trong cùng chương. Tài khoản đã dùng phải còn trong Studio và không bận.
3. Bấm **Nhận lại MP4 từ Muse**. Trong **đúng tab Chrome vừa mở**, chọn **Chats** và mở cuộc trò chuyện chứa clip, ví dụ *Short film about puppy*.
4. Chọn **…** bên cạnh đúng clip → **Download / Tải xuống** trong **5 phút**. Giữ tab mở cho đến khi Studio nhận tệp. Không gửi lại mô tả.
5. Quay về **Dựng & duyệt**. Studio kiểm tra clip và ghép phim khi đủ cảnh. Nếu còn cảnh khác, mở lại tài khoản rồi bật tạo qua Chat khi đã sẵn sàng.

**Đã có tệp trên máy?** Trong **Dựng & duyệt**, tại cảnh đang chờ hoặc cần duyệt, chọn **Dùng MP4 có sẵn**. Tạm dừng dự án trước nếu nó đang chạy. Chọn đúng clip, tối đa 256 MiB và 120 giây. Hoàn thành các cảnh theo thứ tự trong chương. Nếu đang tạm dừng, bấm **Tiếp tục** khi muốn chạy tiếp.

**Đã lưu MP4 nhưng bước kiểm tra bị gián đoạn?** Bấm **Kiểm tra lại MP4** để dùng tệp Studio đã lưu. Cả hai cách đều không gửi lại yêu cầu tạo clip đó. Nếu dự án ở trạng thái **Cần duyệt**, sau khi nhận thành công, các cảnh tiếp theo có thể tự chạy. Chỉ bấm **Tạo lại** sau khi chắc chắn cần một clip mới.

Cách nhận lại bằng tay đã hoạt động với clip Milo dài 5 giây. Việc tải tự động còn phụ thuộc giao diện Muse. Không nên bắt đầu bằng hàng trăm cảnh khi chưa thử vài cảnh liên tiếp.

<a id="loi"></a>
## 8. Xử lý sự cố thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Không mở được Studio | Kiểm tra Terminal và chạy [lệnh khởi động](#mo). Nếu báo cổng 8000 đã dùng, thử mở địa chỉ Studio trước khi chạy thêm. |
| **Cần đăng nhập** hoặc không thấy **Tiếp tục** | Bấm **Mở Chrome**. Đợi ô Message, giữ Chrome mở và quay lại Studio. Nếu báo đã có cửa sổ cũ, chỉ đóng cửa sổ của tài khoản Studio đó khi không có cảnh đang chạy. |
| **Đã nhận diện Chat**, chưa thấy tạo phim | Đây là lúc có thể viết kịch bản. Khi muốn tạo phim, kiểm tra hàng đợi rồi bấm **Bật tạo video qua Chat**. |
| Không thấy nút viết bằng Muse | Chọn thời lượng cụ thể thay cho **Theo kịch bản**. Kiểm tra có tài khoản **Đã nhận diện Chat**. Nếu cần, mở lại Chrome và bấm **Tiếp tục** khi tài khoản rảnh. |
| **Đang nghỉ** | Chờ hết thời gian nghỉ. Xem lý do trong **Tài khoản**. |
| Hết hạn mức, mất phiên hoặc có xác minh | Xử lý thủ công trong Chrome. Đợi hạn mức phục hồi nếu đã hết. Kiểm tra clip cũ trước khi bật lại. |
| **Cần duyệt** | Đọc ghi chú dưới cảnh, xem video và khung cuối. Chọn **Duyệt** nếu dùng được hoặc **Tạo lại** nếu cần sửa. |
| Không nghe thấy lời | Kiểm tra chế độ lồng tiếng, lời của từng cảnh, âm lượng trình phát và bản thu. Thử **Nghe** trước khi xuất. |
| Ghép phim báo lỗi | Xem thông báo trong **Dựng & duyệt** và lọc hoặc bấm **Xem thêm nhật ký** ở **Tổng quan**. Kiểm tra dung lượng trống, clip gốc, tệp nhạc và độ dài lời đọc. Khi đủ clip, ưu tiên xuất lại từ clip cũ. |
| Muốn kiểm tra giao diện Muse trước khi chạy | Vào **Tài khoản** → **Kiểm tra selector** để xem thành phần nào đang khớp, thiếu hoặc có cảnh báo đăng nhập/CAPTCHA (không tốn lượt). |

## 9. Tệp nằm ở đâu và cách tắt Studio

Các đường dẫn sau nằm trong thư mục `muse-video-studio/`:

| Thư mục hoặc tệp | Nội dung |
|---|---|
| [data/outputs/final/](data/outputs/final/) | Phim MP4 hoàn chỉnh. Đây là nơi lấy tệp để chia sẻ. |
| [data/outputs/raw/](data/outputs/raw/) | Clip gốc của từng cảnh. Giữ lại nếu còn muốn dựng lại. |
| [data/outputs/frames/](data/outputs/frames/) | Khung nối cảnh và ảnh chẩn đoán nếu có. |
| `data/assets/` | Ảnh nhân vật, bản thu và nhạc đã tải lên. |
| `data/studio.db` | Dự án, trạng thái cảnh, tài khoản và nhật ký. |
| `data/profiles/` | Phiên đăng nhập Chrome riêng của từng tài khoản. Gỡ tài khoản trong Studio vẫn giữ thư mục này. |

**Dọn file cũ:** khi không có dự án hoặc lượt tạo đang chạy, vào **Tổng quan → Kiểm tra file rác** để xem số lượng và dung lượng file mồ côi cũ hơn 1 giờ (không nằm trong DB) rồi xác nhận xóa nếu cần.

**Khi nghỉ:** lưu bản nháp hoặc tạm dừng, đợi cảnh đang chạy và bước xuất phim kết thúc rồi nhấn **Ctrl + C** ở Terminal. Lần sau chạy lại `bash start.sh`, mở **Tổng quan** và chọn dự án.

**Khi chia sẻ:** chỉ gửi MP4 cần thiết. Giữ riêng thư mục `data/` vì có phiên đăng nhập và dữ liệu cá nhân. Studio chạy trên máy, còn tạo phim qua Muse sẽ gửi mô tả và ảnh liên quan lên Muse. Chỉ dùng nội dung mày có quyền sử dụng.

Nếu cần cài trên máy khác hoặc cấu hình model riêng, xem [phần kỹ thuật trong README](README.md).
