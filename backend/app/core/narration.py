import ctypes as ct
import io
import threading
import wave
from functools import lru_cache

# eSpeak uses a process-wide callback and voice. Serialize changes and synthesis.
_lock = threading.Lock()


@lru_cache(maxsize=1)
def _engine():
    try:
        lib = ct.CDLL('libespeak-ng.so.1')
    except OSError as exc:
        raise ValueError('Máy chưa có eSpeak NG. Chọn bản thu hoặc giọng Muse.') from exc
    rate = lib.espeak_Initialize(2, 0, None, 0x8000)  # synchronous PCM, do not exit on error
    if rate <= 0:
        raise ValueError('Không khởi tạo được eSpeak NG.')
    lib.espeak_Synth.argtypes = [ct.c_char_p, ct.c_size_t, ct.c_uint, ct.c_int,
                                 ct.c_uint, ct.c_uint, ct.c_void_p, ct.c_void_p]
    return lib,rate


def speech(text, voice):
    encoded = text.strip().encode('utf-8')
    if not encoded or len(text)>600 or b'\0' in encoded:
        raise ValueError('Lời đọc mỗi cảnh cần từ 1 đến 600 ký tự.')
    chunks = []

    @ct.CFUNCTYPE(ct.c_int,ct.c_void_p,ct.c_int,ct.c_void_p)
    def receive(samples,count,events):
        if samples and count>0:
            chunks.append(ct.string_at(samples,count*2))
        return 0

    with _lock:
        lib,rate = _engine()
        name = voice['language'] + ('+f3' if voice['gender']=='female' else '+m3')
        if lib.espeak_SetVoiceByName(name.encode()) or lib.espeak_SetParameter(1,voice['speed'],0):
            raise ValueError('Không đặt được giọng hoặc tốc độ đọc.')
        lib.espeak_SetSynthCallback(receive)
        try:
            result=lib.espeak_Synth(encoded,len(encoded)+1,0,1,0,1,None,None)
        finally:
            lib.espeak_SetSynthCallback(None)
        if result or not chunks:
            raise ValueError('Không tổng hợp được lời đọc.')
    output=io.BytesIO()
    with wave.open(output,'wb') as wav:
        wav.setparams((1,2,rate,0,'NONE',''))
        wav.writeframes(b''.join(chunks))
    return output.getvalue()
