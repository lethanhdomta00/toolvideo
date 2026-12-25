import base64
import wave
import json
import math
import os
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import cv2
import imageio_ffmpeg
import numpy as np

from ..config import ROOT, ASSETS, FINAL, FRAMES, RAW, SIZES
from .story_planner import model
from .narration import speech

FF = shutil.which('ffmpeg') or imageio_ffmpeg.get_ffmpeg_exe()
PROBE = shutil.which('ffprobe') or shutil.which('ffprobe', path=str(ROOT / "frontend/node_modules/@ffprobe-installer/linux-x64"))


def run(*args, timeout=300):
    process = subprocess.run([FF, '-nostdin', '-y', '-hide_banner', '-threads', '2',
                              '-filter_threads', '2', '-filter_complex_threads', '2', *map(str,args)],
                             capture_output=True, timeout=timeout)
    if process.returncode:
        raise ValueError('FFmpeg: ' + process.stderr.decode(errors='replace')[-450:])
    return process


def probe(path):
    if PROBE:
        result = subprocess.check_output([PROBE, '-v','error','-show_streams','-show_format',
                                          '-of','json', path], timeout=20)
        info = json.loads(result)
        stream = next((s for s in info['streams'] if s['codec_type']=='video'), None)
        if not stream:
            raise ValueError('Thiếu video')
        return float(stream.get('duration', info['format'].get('duration'))), any(
            s['codec_type']=='audio' for s in info['streams'])
    cap = cv2.VideoCapture(str(path))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not fps:
            raise ValueError('Không đọc được clip')
        seconds = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps
    finally:
        cap.release()
    info = run('-i',path,'-frames:v','1','-f','null','-').stderr
    return seconds, b'Audio:' in info


def aspect_warning(file, aspect):
    size = SIZES.get(aspect)
    path = RAW / file
    if not size or not path.is_file():
        return ''
    width = height = 0
    if PROBE:
        result = subprocess.check_output([PROBE, '-v', 'error', '-select_streams', 'v:0',
                                          '-show_entries', 'stream=width,height', '-of', 'json', path], timeout=15)
        streams = json.loads(result).get('streams') or []
        if streams:
            width, height = int(streams[0].get('width') or 0), int(streams[0].get('height') or 0)
    else:
        cap = cv2.VideoCapture(str(path))
        try:
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        finally:
            cap.release()
    if width <= 0 or height <= 0:
        return ''
    ew, eh = (int(v) for v in size.split(':'))
    actual, expected = width / height, ew / eh
    if abs(actual - expected) / expected > 0.12:
        return f'Sai tỉ lệ khung {width}x{height} (mong đợi {aspect}).'
    return ''


def vision(paths, action):
    content = [dict(type='text', text=f'First three frames are start, middle and end. Remaining images are cast references. Rate visual continuity and identity 0-10 for {action}. JSON: consistency_score, reason.')]
    for path in paths:
        img = cv2.imread(str(path))
        if img is None:
            raise ValueError('Ảnh không hợp lệ')
        if max(img.shape[:2]) > 768:
            scale = 768 / max(img.shape[:2])
            img = cv2.resize(img, None, fx=scale, fy=scale)
        data = base64.b64encode(cv2.imencode('.jpg',img)[1]).decode()
        content.append(dict(type='image_url',image_url=dict(url='data:image/jpeg;base64,'+data)))
    result = model([dict(role='user',content=content)],os.environ['STUDIO_VISION'])
    score = float(result['consistency_score'])
    if not 0 <= score <= 10:
        raise ValueError('Điểm Vision không hợp lệ')
    return score, str(result.get('reason',''))[:500]


def inspect_clip(file, scene, refs):
    path = RAW / file
    seconds, audio = probe(path)
    target = scene['duration']
    if not math.isfinite(seconds) or seconds <= 0 or seconds > 120:
        raise ValueError('Thời lượng không hợp lệ')
    errors = []
    tolerance = max(0.05, min(1.0, float(os.getenv('MUSE_DURATION_TOLERANCE', '0.15'))))
    if abs(seconds-target) > tolerance * target:
        errors.append(f'Sai thời lượng {seconds:.2f}s')
    analysis = run('-i',path,'-an','-vf','scale=320:-2,blackdetect=d=0.5:pix_th=0.08,freezedetect=n=-50dB:d=1',
                   '-f','null','-').stderr
    if b'black_start:' in analysis or b'freeze_start:' in analysis:
        errors.append('Cảnh đen hoặc đứng hình')
    frames = run('-ss',max(0,seconds-.5),'-i',path,'-vf','fps=24,scale=320:180,format=gray',
                 '-frames:v',12,'-f','rawvideo','-').stdout
    candidates = np.frombuffer(frames,np.uint8).reshape(-1,180,320)
    ranked = []
    for i, img in enumerate(candidates):
        if 12 < img.mean() < 248:
            change = cv2.absdiff(img,candidates[max(i-1,0)]).mean()
            ranked.append((cv2.Laplacian(img,cv2.CV_64F).var() / (1+change/50),i))
    if not ranked:
        return None,0,'Không có frame cuối đủ sáng',False
    sharpness, index = max(ranked)
    if sharpness < 6:
        errors.append('Frame cuối mờ')
    frame = uuid4().hex + '.png'
    def extract(t, dest):
        run('-ss',t,'-i',path,'-frames:v','1',dest)
        return dest.is_file()
    t = max(0,seconds-.5)+index/24
    if not extract(t,FRAMES/frame) and not extract(max(0,t-.1),FRAMES/frame):
        raise ValueError('Thiếu frame cuối')
    score, note = None, ''
    if not errors and os.getenv('STUDIO_VISION'):
        with TemporaryDirectory(dir=FRAMES) as tmp:
            samples = [Path(tmp)/f'{i}.png' for i in range(3)]
            for dest, at in zip(samples,(0,seconds/2,max(0,seconds-.12))):
                extract(at,dest)
            score,note = vision(samples + [ASSETS/r for r in refs],scene['action'])
            if score < 7:
                errors.append('Lệch nhân vật')
    if not audio:
        note += ' Không có audio, sẽ chèn im lặng.'
    return frame,score,' · '.join(filter(None,[*errors,note.strip()])),not errors


def export(project):
    # Bound the number of simultaneous decoders, even for a ten-minute timeline.
    with TemporaryDirectory(dir=FINAL) as tmp:
        voice=project.get('voice',{})
        clips = [(RAW / s['video'], s) for s in project['scenes']]
        while len(clips) > 10:
            groups = []
            for start in range(0,len(clips),10):
                group = clips[start:start+10]
                if len(group)==1:
                    groups.extend(group)
                    continue
                output = Path(tmp)/(uuid4().hex+'.mov')
                render_group(group,project['aspect'],output,intermediate=True,voice=voice)
                groups.append((output,group[0][1]))
            clips = groups
        name = f"studio-{project['id']}-{uuid4().hex[:8]}.mp4"
        output = Path(tmp)/name
        target = project.get('target_seconds')
        if target and sum(s['duration'] for s in project['scenes'][:-1]) >= target:
            target = None  # Never silently drop entire scenes after manual edits.
        render_group(clips,project['aspect'],output,bgm=project['bgm'],target=target,voice=voice)
        output.replace(FINAL/name)
        return name


def render_group(clips,aspect,output,*,intermediate=False,bgm='',target=None,voice=None):
    args, filters = [], []
    voice=voice or {}
    mode=voice.get('mode','original')
    extra=[]
    for file,_ in clips:
        args.extend(['-threads','2','-i',file])
    length = 0
    for i, (file,s) in enumerate(clips):
        seconds,audio = probe(file)
        duration = round(seconds*24)/24
        size = SIZES[aspect]
        filters.append(f'[{i}:v]scale={size}:force_original_aspect_ratio=decrease,pad={size}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=24,format=yuv420p,tpad=stop_mode=clone:stop_duration=1,trim=duration={duration},settb=AVTB,setpts=PTS-STARTPTS[v{i}]')
        normalize = '' if file.suffix=='.mov' else 'loudnorm=I=-16:TP=-1.5:LRA=11,'
        source = f'[{i}:a]{normalize}aresample=48000' if audio else 'anullsrc=r=48000:cl=stereo'
        filters.append(f'{source},aformat=sample_fmts=fltp:channel_layouts=stereo,apad,atrim=duration={duration},asetpts=PTS-STARTPTS[a{i}]')
        audio_label=f'a{i}'
        if mode=='local' and file.suffix!='.mov':
            filters.append(f'[a{i}]volume={voice["bed"]/100}[bed{i}]')
            audio_label=f'bed{i}'
            if s.get('dialogue'):
                wav=output.parent/f'voice-{i}.wav'
                wav.write_bytes(speech(s['dialogue'],voice))
                with wave.open(str(wav),'rb') as track:
                    seconds_spoken=track.getnframes()/track.getframerate()
                tempo=max(1,seconds_spoken/max(.25,duration-.15))
                if tempo>2:
                    raise ValueError(f"Lời đọc quá dài ở cảnh {s.get('pos',i+1)}. Hãy rút ngắn câu.")
                track_index=len(clips)+len(extra)
                extra.append(wav)
                filters.extend([f'[{track_index}:a]atempo={tempo},loudnorm=I=-16:TP=-2:LRA=11,aresample=48000,apad,atrim=duration={duration}[dub{i}]',
                                f'[bed{i}][dub{i}]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:latency=1[spoken{i}]'])
                audio_label=f'spoken{i}'
        if i == 0:
            video,sound,length = 'v0',audio_label,duration
            continue
        overlap = min({'cut':0,'fade':.625,'dissolve':5/24}[s['transition']], duration/2,length/2)
        cut = length-overlap
        effect = f'xfade=transition=fade:duration={overlap}:offset={cut}' if overlap else 'concat=n=2:v=1:a=0,settb=AVTB'
        filters.append(f'[{video}][v{i}]{effect}[x{i}]')
        # Center the audio overlap on the picture edit, preserving total runtime.
        width = min(.4,duration/2,length/2)
        shift = {'none':0,'J':-.15,'L':.15}[s['bridge']]
        end = cut + overlap/2 + width/2 + shift
        lead = end-width-cut
        # Stretch only the boundary audio to supply handles for hard cuts.
        tail = min(.6, length/2)
        if end > length:
            filters.extend([f'[{sound}]asplit[pre{i}][tail{i}]',
                            f'[pre{i}]atrim=end={length-tail}[prefix{i}]',
                            f'[tail{i}]atrim=start={length-tail},asetpts=PTS-STARTPTS,atempo={tail/(tail+end-length)},apad,atrim=duration={tail+end-length}[post{i}]',
                            f'[prefix{i}][post{i}]concat=n=2:v=0:a=1[left{i}]'])
        else:
            filters.append(f'[{sound}]atrim=duration={end}[left{i}]')
        if lead < 0:
            head = min(.6,duration/2)
            filters.extend([f'[{audio_label}]asplit[h{i}][rest{i}]',
                            f'[h{i}]atrim=end={head},atempo={head/(head-lead)},apad,atrim=duration={head-lead}[intro{i}]',
                            f'[rest{i}]atrim=start={head},asetpts=PTS-STARTPTS[body{i}]',
                            f'[intro{i}][body{i}]concat=n=2:v=0:a=1[right{i}]'])
        else:
            filters.append(f'[{audio_label}]atrim=start={lead},asetpts=PTS-STARTPTS[right{i}]')
        filters.append(f'[left{i}][right{i}]acrossfade=d={width}[mix{i}]')
        video,sound,length = f'x{i}',f'mix{i}',cut+duration
    if target:
        length = min(length,target)
    if mode=='file' and not intermediate:
        track_index=len(clips)+len(extra)
        extra.append(ASSETS/voice['file'])
        filters.extend([f'[{sound}]volume={voice["bed"]/100}[ambient]',
                        f'[{track_index}:a]atrim=duration={length},loudnorm=I=-16:TP=-2:LRA=11,aresample=48000[recording]',
                        '[ambient][recording]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:latency=1[spoken]'])
        sound='spoken'
    for path in extra:
        args.extend(['-i',path])
    if bgm:
        args.extend(['-stream_loop','-1','-i',ASSETS/bgm])
        filters.extend([f'[{len(clips)+len(extra)}:a]aresample=48000,volume=0.24,atrim=duration={length}[music]',
                        f'[{sound}]asplit=2[voice][key]',
                        '[music][key]sidechaincompress=threshold=0.025:ratio=8:attack=20:release=450[duck]',
                        '[voice][duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[out]'])
        sound='out'
    encoding = (['-preset','ultrafast','-crf','15','-c:a','pcm_s16le'] if intermediate else
                ['-preset','veryfast','-c:a','aac','-b:a','192k','-movflags','+faststart'])
    run(*args,'-filter_complex',';'.join(filters),'-map',f'[{video}]','-map',f'[{sound}]',
        '-t',length,'-c:v','libx264','-threads','3','-pix_fmt','yuv420p',
        '-r','24',*encoding,output,timeout=3600)
