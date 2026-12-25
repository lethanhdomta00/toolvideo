"""Standalone integration check with isolated synthetic clips and real FFmpeg."""
import json
import os
import subprocess
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
    os.environ['STUDIO_DATA']=tmp
    from backend.app.core.media import RAW,FINAL,PROBE,SIZES,run,export
    RAW.mkdir(parents=True)
    FINAL.mkdir()
    run('-f','lavfi','-i','testsrc2=size=320x180:rate=24:duration=5',
        '-f','lavfi','-i','sine=frequency=330:duration=5','-c:v','libx264','-c:a','aac',RAW/'shot.mp4')
    for count in [36,120]:
        if count==120:
            SIZES['16:9']='160:90'
        project=dict(id=count,aspect='16:9',bgm='',target_seconds=count*5,
                     scenes=[dict(video='shot.mp4',duration=5,transition='cut',bridge='none') for _ in range(count)])
        file=FINAL/export(project)
        info=json.loads(subprocess.check_output([PROBE,'-v','error','-show_streams','-of','json',file]))
        streams=info['streams']
        print(count,[(s['codec_name'],s.get('width'),s['duration']) for s in streams],flush=True)
        assert len(streams)==2 and all(abs(float(s['duration'])-count*5)<.06 for s in streams)
