const visualPresets={
  'Điện ảnh':['Cinematic live action, 35mm anamorphic lens, natural skin and textures','Teal shadows, warm tungsten lights','Slow dolly, natural expressions'],
  'Hoạt hình 2D':['Hand-drawn 2D animation, expressive ink outlines, cel shading','Soft painted backgrounds, vivid local colors','Fluid poses, clear silhouettes, gentle parallax'],
  'Hoạt hình 3D':['Stylized 3D animation, rounded forms, expressive original characters','Soft bounce light, vibrant warm colors','Fluid character acting, eased tracking shots'],
  'Anime':['Original hand-drawn anime, fine line art, detailed backgrounds','Luminous skies and warm rim lighting','Expressive close-ups, wind in hair and clothes'],
  'Đất nặn':['Clay stop-motion, handmade miniature sets, visible fingerprints','Matte clay, soft studio light','Frame-by-frame movement, locked miniature camera'],
  'Màu nước':['Animated watercolor illustration, visible paper grain, soft edges','Translucent layered washes, pastel hues','Gentle pans, flowing brush strokes'],
  'Tài liệu':['Observational documentary, realistic handheld photography','True-to-life colors, available light','Patient framing, natural unscripted gestures']
}

const stories={
  'Phiêu lưu':[
    ['Đường về trước hoàng hôn','đánh rơi bản đồ khi qua cầu.','Dòng suối cuốn tờ giấy vào một hang đá.','Vệt sáng trên trần hang dẫn ra con đường về nhà.'],
    ['Đỉnh đồi biết hát','nghe tiếng sáo vọng từ đỉnh đồi.','Bão làm gãy chiếc cầu treo duy nhất.','Một lối mòn dẫn tới rừng tre phát nhạc trong gió.'],
    ['Hải đăng cuối cùng','nhìn thấy tín hiệu cầu cứu ngoài vịnh.','Đèn biển tắt khi con tàu tiến gần bãi đá.','Những mảnh gương phản chiếu ánh trăng dẫn tàu vào bờ.'],
    ['Bên kia biển cát','tìm thấy một chiếc la bàn chỉ ngược.','Cơn lốc xóa hết dấu chân trên cát.','Kim la bàn dẫn cả đoàn đến một ốc đảo ngầm.']
  ],
  'Cảm động':[
    ['Chiếc khăn đỏ','nhặt được chiếc khăn còn vương mùi quen thuộc.','Chuyến xe cuối ngày sắp rời bến.','Người bạn năm xưa nhận ra chiếc khăn và chạy tới ôm chầm.'],
    ['Ghế trống bên hiên','ngày nào cũng đợi bên chiếc ghế trống.','Một sáng, chiếc ghế biến mất khỏi hiên.','Ông lão trở về với chiếc ghế đã sửa và một chỗ ngồi bên cạnh.'],
    ['Lá thư không địa chỉ','tìm thấy lá thư cũ kẹp trong một cuốn sách.','Ngôi nhà trong ảnh đã thành một khu vườn.','Dưới gốc cây, người viết thư vẫn chăm những đóa hoa năm ấy.'],
    ['Chung một mái nhà','trú mưa dưới hiên cửa hàng đã đóng.','Một chú chim non run rẩy bên vũng nước.','Khi trời sáng, hai người bạn cùng sưởi nắng trên bậc thềm.']
  ],
  'Hài hước':[
    ['Vụ trộm bánh','phát hiện bánh sinh nhật biến mất.','Dấu kem dẫn thẳng tới một chiếc gương.','Thủ phạm hiện ra với bộ ria mép trắng xóa.'],
    ['Đội trưởng bất đắc dĩ','vô tình dẫn đầu một đàn vịt con.','Cả đàn bắt chước từng động tác vụng về.','Màn diễu hành giành giải nhất hội làng.'],
    ['Cuộc đua kỳ lạ','bắt đầu cuộc đua với một chú ốc sên.','Một giấc ngủ ngắn kéo dài đến tận chiều.','Ốc sên đã về đích và đang ngủ trên bục nhận giải.'],
    ['Quả bóng phản chủ','đuổi theo quả bóng đỏ chạy khắp sân.','Quả bóng cứ quay lại sau mỗi cú đẩy.','Một sợi dây thun buộc vào đuôi áo hé lộ tất cả.']
  ],
  'Kỳ ảo':[
    ['Người vá bầu trời','nhặt được một ngôi sao nhỏ.','Vết rách trên trời nuốt dần ánh sáng.','Sợi chỉ bạc từ ngôi sao khâu lại màn đêm.'],
    ['Thành phố trong giọt mưa','nhìn thấy một thành phố trong giọt nước.','Mặt trời lên khiến giọt nước nhỏ dần.','Một chiếc lá đưa thành phố tới mặt hồ rộng lớn.'],
    ['Chuyến tàu mây','tìm thấy tấm vé tàu giữa tầng mây.','Chuyến tàu dừng trước một khoảng trời trống.','Những nét vẽ trên vé biến thành đường ray cầu vồng.'],
    ['Cửa tiệm ký ức','bước vào tiệm bán những lọ ký ức.','Một chiếc lọ vỡ khiến cả phố quên tên nhau.','Giai điệu ru quen thuộc gọi từng ký ức trở về.']
  ]
}

function newIdeas(genre,subject,previous){
  const heroes=['Một chú chó con','Một cô bé mê vẽ','Một người đưa thư','Một chú rô-bốt nhỏ','Một cậu bé làng chài']
  const pool=genre?stories[genre]:Object.values(stories).flat()
  const choices=pool.filter(([title])=>!previous.some(item=>item.title===title))
  const result=[]
  while(result.length<3){
    const source=choices.length?choices:pool.filter(([title])=>!result.some(item=>item.title===title))
    const [title,first,...rest]=source.splice(Math.floor(Math.random()*source.length),1)[0]
    const hero=subject.trim()||heroes.splice(Math.floor(Math.random()*heroes.length),1)[0]
    result.push({title,lines:[hero+' '+first,...rest]})
  }
  return result
}
