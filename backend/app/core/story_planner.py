import json
import os
import re
import urllib.request


def model(messages, name):
    url = os.getenv('STUDIO_LLM_URL', 'http://127.0.0.1:11434/v1/chat/completions')
    headers = {'Content-Type': 'application/json'}
    if token := os.getenv('STUDIO_LLM_KEY'):
        headers['Authorization'] = 'Bearer ' + token
    body = json.dumps(dict(model=name, messages=messages, response_format={'type': 'json_object'}))
    req = urllib.request.Request(url, data=body.encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=120) as response:
        return json.loads(json.load(response)['choices'][0]['message']['content'])


class StoryError(ValueError):
    pass


def speech_request(voice):
    if not voice or voice.mode not in ('local','muse'):
        return ''
    language='English' if voice.language=='en-us' else 'Vietnamese'
    return (f' Write a short, natural {language} narration in dialogue for each scene. '
            f'Tone: {voice.tone}. No speaker labels. At most two words per second.')


def plan(text, names, duration, target=None, *, voice=None):
    if target:
        count = (target+duration-1)//duration
        if name := os.getenv('STUDIO_PLANNER'):
            return timed_ai(text,names,duration,count,name,voice=voice)
        return timed_local(text,names,duration,count)
    if name := os.getenv('STUDIO_PLANNER'):
        prompt = f"""Write a continuous storyboard in the input language. Return JSON
{{"scenes":[{{"chapter":1,"title":"","location":"","time":"","characters":[],
"emotion_start":"","emotion_end":"","camera":"","action":"","dialogue":"",
"transition":"cut","bridge":"none","duration":{duration},"extend":false}}]}}.
Use only these character names {names}. One action per shot, match previous pose
and emotion, new chapter only on major breaks. transition=cut, dissolve or fade.
bridge=none, J or L. Prefer extend for climaxes. Duration fixed {duration}s."""
        return model([dict(role='system', content=prompt+speech_request(voice)), dict(role='user', content=text)], name)['scenes']
    scenes = []
    for chapter, block in enumerate(re.split(r'\n\s*\n', text.strip()), 1):
        lines = block.splitlines()
        if len(lines) == 1:
            lines = re.split(r'(?<=[.!?…])\s+', block)
        for i, line in enumerate(lines):
            if line.strip():
                scenes.append(dict(chapter=chapter, title=line.strip()[:60], action=line.strip(),
                                   characters=names, duration=duration,
                                   transition='fade' if chapter > 1 and not i else 'cut'))
    return scenes


# Visual beats for a shot list when no language model is configured.
BEATS = [
    ('Mở đầu','Giới thiệu không gian và chủ thể qua một chi tiết đặc trưng.','bình yên'),
    ('Nhịp thường ngày','Theo sát một hành động quen thuộc, cho thấy thói quen của chủ thể.','thư thái'),
    ('Tín hiệu','Một chuyển động nhỏ ở rìa khung hình thu hút sự chú ý.','tò mò'),
    ('Khám phá','Tiến gần nguồn chuyển động, hé lộ một chi tiết chưa thấy trước đó.','háo hức'),
    ('Trở ngại','Một vật cản trong bối cảnh khiến chuyển động khựng lại.','lo lắng'),
    ('Thử sức','Thử vượt vật cản lần đầu, ngập ngừng rồi lùi nhẹ.','do dự'),
    ('Phát hiện','Đổi góc nhìn để nhận ra một lối đi khác trong cùng không gian.','hy vọng'),
    ('Lựa chọn','Dồn sự chú ý vào hướng mới rồi bắt đầu hành động dứt khoát.','quyết tâm'),
    ('Cao trào','Đi vòng qua vật cản, tăng nhịp chuyển động đến khoảnh khắc vượt qua.','căng thẳng'),
    ('Giải tỏa','Chậm lại ở phía bên kia, bộc lộ phản ứng khi đã vượt trở ngại.','nhẹ nhõm'),
    ('Hồi đáp','Nhìn lại chi tiết từng xuất hiện lúc mở đầu từ vị trí mới.','ấm áp'),
    ('Khép lại','Ổn định tư thế, để chuyển động lắng xuống và giữ hình kết.','bình yên')
]
SHOTS = [
    ('Toàn cảnh','Đặt chủ thể trong tương quan với không gian xung quanh.'),
    ('Trung cảnh ngang tầm mắt','Bắt khoảnh khắc bắt đầu chuyển động.'),
    ('Cận cảnh','Nhấn vào phản ứng tinh tế trước thay đổi vừa xảy ra.'),
    ('Máy trượt ngang','Bám theo hướng chuyển động từ cuối cảnh trước.'),
    ('Góc nhìn chủ thể','Cho thấy điều đang thu hút sự chú ý.'),
    ('Đặc tả','Làm rõ một chi tiết nhỏ liên quan trực tiếp đến hành động.'),
    ('Góc thấp','Nhấn vào sự thay đổi tư thế và điểm tựa.'),
    ('Máy lùi chậm','Hé lộ kết quả của chuyển động trong không gian rộng hơn.')
]


def timed_local(text,names,duration,count):
    parts=[]
    for chapter,block in enumerate(re.split(r'\n\s*\n',text.strip()),1):
        lines=block.splitlines()
        if len(lines)==1:
            lines=re.split(r'(?<=[.!?…])\s+',block)
        parts.extend((chapter,line.strip()) for line in lines if line.strip())
    if len(parts)>count:
        raise StoryError(f'Kịch bản có {len(parts)} đoạn nhưng chỉ đủ {count} cảnh. Tăng thời lượng hoặc chọn Theo kịch bản.')
    result=[]
    for idx,(chapter,line) in enumerate(parts):
        n=count//len(parts)+int(idx<count%len(parts))
        for step in range(n):
            i=len(result)
            beat,guide,mood=BEATS[round(i*(len(BEATS)-1)/max(1,count-1))]
            camera,detail=SHOTS[i%len(SHOTS)]
            if len(parts)==1 and count>1:
                action=f'Ý tưởng xuyên suốt: {line}\nCảnh {i+1}/{count}. {guide} {detail}'
                title=f'{beat} · {camera}'
            else:
                action=line if n==1 else f'{line}\nNhịp {step+1}/{n}. {detail} Tiếp diễn, không lặp lại hành động đã xong.'
                title=line[:60]
            result.append(dict(chapter=chapter,title=title,action=action,characters=names,
                               duration=duration,camera=camera,transition='cut',
                               emotion_start=result[-1]['emotion_end'] if result else 'bình yên',
                               emotion_end=mood if len(parts)==1 else 'tự nhiên'))
    return result


def timed_ai(text,names,duration,count,name=None,*,ask=None,voice=None):
    from ..schemas import Scene
    result=[]
    summary=''
    last_chapter=1
    name_map={n.strip().casefold():n for n in names if isinstance(n,str)}
    for start in range(0,count,10):
        size=min(10,count-start)
        system=f"""Write an original coherent film in the language of the user brief.
Total {count} shots, {duration} seconds each. Write ONLY shots {start+1} to {start+size}.
Output JSON {{"continuity":"short running summary with consistent appearance, setting, unresolved goals",
"scenes":[{{"chapter":{last_chapter},"title":"","action":"","camera":"","location":"","time":"","dialogue":"",
"characters":[],"emotion_start":"","emotion_end":""}}]}}. Exactly {size} scenes.
Start chapter at {last_chapter} and increment only on major location or time breaks.
Write concrete visible actions that advance the plot. Maintain identity, costume, lighting and screen direction.
Use only these names for characters: {json.dumps(names,ensure_ascii=False)}.
Pace the beginning, conflict, climax and ending across the entire film. Resolve only on the final shot.
Use a continuous timeline. Do not restate the synopsis or repeat prior actions."""
        context=dict(brief=text,continuity=summary,previous=result[-2:])
        messages=[dict(role='system',content=system+speech_request(voice)),dict(role='user',content=json.dumps(context,ensure_ascii=False))]
        for attempt in range(2):
            response=ask(messages) if ask else model(messages,name)
            batch=response.get('scenes',[])
            try:
                if len(batch)!=size:
                    raise ValueError
                shots=[]
                cur_chapter=last_chapter
                for row in batch:
                    raw_chars=row.get('characters',[])
                    if not isinstance(raw_chars,list):
                        raise ValueError
                    mapped=[]
                    for ch in raw_chars:
                        key=ch.strip().casefold() if isinstance(ch,str) else ''
                        if key not in name_map:
                            raise ValueError
                        mapped.append(name_map[key])
                    raw_chapter=row.get('chapter',cur_chapter)
                    if isinstance(raw_chapter,int) and raw_chapter>=cur_chapter:
                        cur_chapter=raw_chapter
                    scene=Scene.model_validate({**row,'characters':mapped,'duration':duration,'chapter':cur_chapter,'transition':'cut','extend':False})
                    shots.append(scene.model_dump())
            except (TypeError,ValueError):
                if attempt or ask:
                    raise StoryError(f'Model trả sai cấu trúc tại cảnh {start+1}. Chưa gửi yêu cầu tạo video.')
                messages.append(dict(role='user',content=f'Return exactly {size} valid scene objects with nonempty action and allowed names.'))
                continue
            last_chapter=cur_chapter
            result.extend(shots)
            summary=str(response.get('continuity',''))[:2500]
            break
    return result
