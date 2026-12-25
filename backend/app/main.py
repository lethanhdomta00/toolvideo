import json
import fcntl
import shutil
from functools import partial
import os
import re
import sqlite3
import threading
from contextlib import asynccontextmanager
from uuid import uuid4

from markdown_it import MarkdownIt
from starlette.concurrency import run_in_threadpool
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .config import ROOT, DATA, ASSETS, FRAMES, FINAL, RAW
from .database import db, one, project, save, log, init, cleanup_orphans
from .schemas import Plan, Project, Scene, Preview
from .core.narration import speech
from .core.media import probe
from .core.story_planner import plan, StoryError, timed_ai
from .core.scheduler import schedule, run_worker
from .drivers.muse_web_driver import MuseDriver, Pause

UI = ROOT/'frontend'
manual = {}


@asynccontextmanager
async def lifespan(app):
    DATA.mkdir(parents=True,exist_ok=True)
    with (DATA/'studio.lock').open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError('Studio đang chạy với thư mục dữ liệu này.') from exc
        init()
        stop = threading.Event()
        worker = threading.Thread(target=schedule,args=(stop,),daemon=True)
        worker.start()
        try:
            yield
        finally:
            stop.set()
            worker.join()


app = FastAPI(lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1','testserver'])


@app.middleware('http')
async def local(request: Request, call_next):
    if request.method not in ('GET','HEAD') and request.headers.get('x-studio')!='1':
        return JSONResponse({'detail':'Local only'},403)
    response = await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Cross-Origin-Resource-Policy']='same-origin'
    return response


@app.exception_handler(ValueError)
async def invalid(request,exc):
    return JSONResponse(dict(detail=str(exc)[:300]),400)


@app.get('/')
def index():
    return FileResponse(UI/'index.html')


@app.get('/{file}')
def static(file: str):
    if file not in ('app.js','creative.js','studio.css','vue.js'):
        raise HTTPException(404)
    return FileResponse(UI/('node_modules/vue/dist/vue.global.prod.js' if file=='vue.js' else file))


@app.get('/api/guide')
def guide():
    source=(ROOT/'HUONG_DAN_SU_DUNG.md').read_text(encoding='utf-8')
    source=re.sub(r'\[([^]]+)\]\(data/outputs/[^)]+\)',r'`\1`',source)
    source=source.replace('](README.md)','](/api/guide/readme)')
    parser=MarkdownIt('commonmark',{'html':False}).enable('table').disable('image')
    chapters=[]
    parts=re.split(r'^(?:<a id="([a-z0-9-]+)"></a>\n)?## (.+)$',source,flags=re.M)
    for i in range(1,len(parts),3):
        anchor,title,body=parts[i:i+3]
        chapters.append(dict(id=anchor or f'part-{len(chapters)+1}',title=title,html=parser.render(body)))
    return dict(intro=parser.render(parts[0]),chapters=chapters)


@app.get('/api/guide/readme')
def readme():
    return FileResponse(ROOT/'README.md',filename='README.md')


@app.get('/media/{kind}/{name}')
def media(kind:str,name:str):
    directory = {'assets':ASSETS,'frames':FRAMES,'raw':RAW,'final':FINAL}.get(kind)
    if not directory or not re.fullmatch(r'[a-z0-9-]+\.[a-z0-9]+',name) or not (directory/name).is_file():
        raise HTTPException(404)
    return FileResponse(directory/name)


@app.post('/api/upload/{ext}')
async def upload(request:Request,ext:str):
    image=ext in ('jpg','jpeg','png','webp')
    if not image and ext not in ('mp3','wav','m4a','aac','ogg'):
        raise ValueError('Định dạng không hỗ trợ')
    name=uuid4().hex+'.'+ext
    size=0
    try:
        with (ASSETS/name).open('xb') as file:
            async for part in request.stream():
                size+=len(part)
                if size>(12 if image else 150)*1024**2:
                    raise ValueError('File quá lớn')
                file.write(part)
        if not size:
            raise ValueError('File rỗng')
    except Exception:
        (ASSETS/name).unlink(missing_ok=True)
        raise
    return name


@app.get('/api/state')
def state():
    with db() as c:
        return dict(projects=[dict(r) for r in c.execute("""SELECT p.id,p.title,p.status,p.final,p.error,
                     json_extract(p.config,'$.account_id') account_id,
                     coalesce(json_extract(p.config,'$.account_failover'),0) account_failover,
                     count(s.id) total,sum(s.status='done') done FROM projects p JOIN scenes s
                     ON p.id=s.project_id GROUP BY p.id ORDER BY p.id DESC LIMIT 100""")],
                    accounts=[dict(r) for r in c.execute('SELECT * FROM accounts ORDER BY id')],
                    events=[dict(r) for r in c.execute('SELECT * FROM event_logs ORDER BY id DESC LIMIT 40')],
                    disk_free=shutil.disk_usage(RAW).free,
                    jobs=[dict(r) for r in c.execute('''SELECT j.*,s.pos FROM jobs j LEFT JOIN scenes s ON s.id=j.scene_id
                         WHERE j.finished IS NULL OR j.id IN (SELECT id FROM jobs ORDER BY id DESC LIMIT 30)
                         ORDER BY j.id DESC''')],
                    planner=bool(os.getenv('STUDIO_PLANNER')),vision=bool(os.getenv('STUDIO_VISION')))


@app.get('/api/events')
def events(limit:int=100, offset:int=0, q:str=''):
    limit = max(1, min(200, limit))
    offset = max(0, offset)
    query = q.strip()
    with db() as c:
        if query:
            rows = c.execute('SELECT * FROM event_logs WHERE message LIKE ? ORDER BY id DESC LIMIT ? OFFSET ?',
                             (f'%{query}%', limit, offset))
        else:
            rows = c.execute('SELECT * FROM event_logs ORDER BY id DESC LIMIT ? OFFSET ?', (limit, offset))
        return [dict(r) for r in rows]


@app.post('/api/voice/preview')
def preview(data:Preview):
    return Response(speech(data.text,data.voice.model_dump()),media_type='audio/wav',
                    headers={'Cache-Control':'no-store'})


@app.post('/api/plan')
def storyboard(data:Plan):
    try:
        return [Scene.model_validate(s) for s in plan(data.premise,data.names,data.duration,data.target_seconds,voice=data.voice)]
    except StoryError:
        raise
    except Exception as exc:
        raise ValueError('Không tạo được storyboard. Kiểm tra cấu hình model và JSON trả về') from exc


@app.post('/api/plan/muse/{aid}')
def muse_story(aid:int,data:Plan):
    if not data.target_seconds:
        raise ValueError('Chọn thời lượng phim trước khi viết với Muse.')
    with db(True) as c:
        if not c.execute("UPDATE accounts SET status='planning',error=NULL WHERE id=? AND status='chat_connected'",(aid,)).rowcount:
            raise ValueError('Cần tài khoản ở trạng thái Đã nhận diện Chat.')
    status,error='chat_connected',None
    try:
        driver=MuseDriver()
        count=(data.target_seconds+data.duration-1)//data.duration
        with driver.browser(aid) as (_,page,config):
            return timed_ai(data.premise,data.names,data.duration,count,ask=partial(driver.ask_story,page),voice=data.voice)
    except Pause as exc:
        status = 'need_login' if exc.status=='need_login' else 'paused_action'
        error=str(exc)
        raise ValueError(error) from exc
    except StoryError as exc:
        error=str(exc)
        raise
    except Exception as exc:
        error='Không đọc được kịch bản Muse. Kiểm tra Chrome và phản hồi Chat.'
        raise ValueError(error) from exc
    finally:
        with db(True) as c:
            c.execute("UPDATE accounts SET status=?,error=? WHERE id=? AND status='planning'",(status,error,aid))
            log(c,f'Tài khoản {aid} · {error or "Đã viết kịch bản"}')


@app.get('/api/projects/{pid}')
def read(pid:int):
    with db() as c:
        return project(c,pid)


@app.post('/api/projects')
def create(data:Project,pid:int|None=None,run:bool=False,preview:bool=False,revision:str|None=None):
    with db(not preview) as c:
        if pid and revision and project(c,pid)['revision']!=revision:
            raise HTTPException(409,'Dự án đã thay đổi ở nơi khác. Lưu thành bản sao để giữ các chỉnh sửa của bạn.')
        if preview:
            return save(c,data.model_dump(),pid,preview=True)
        pid=save(c,data.model_dump(),pid)
        if run:
            c.execute("UPDATE projects SET status='queued' WHERE id=? AND status!='done'",(pid,))
        return project(c,pid)


@app.post('/api/projects/{pid}/receive/{sid}')
def receive(pid:int,sid:int):
    with db(True) as c:
        p=project(c,pid)
        scene=next((s for s in p['scenes'] if s['id']==sid),None)
        if (p['status'] not in ('queued','review','paused','draft') or not scene
                or scene['status'] not in ('pending','awaiting_clip','review_needed')):
            raise ValueError('Cảnh chưa thể nhận lại clip.')
        last=one(c,'SELECT account_id,attempt FROM jobs WHERE project_id=? AND scene_id=? AND account_id IS NOT NULL ORDER BY id DESC LIMIT 1',pid,sid)
        aid=last['account_id']
        if not c.execute("UPDATE accounts SET status='busy',error=NULL WHERE id=? AND status IN ('paused_action','need_login','chat_connected','ready')",(aid,)).rowcount:
            raise ValueError('Tài khoản chưa sẵn sàng nhận lại clip.')
        if p['status']=='review':
            c.execute("UPDATE projects SET status='queued' WHERE id=?",(pid,))
        c.execute("UPDATE scenes SET status='running',note=? WHERE id=?",
                  ('Trong tab Muse vừa mở, chọn cuộc trò chuyện cũ và tải clip MP4 trong 5 phút.',sid))
        job=c.execute("INSERT INTO jobs(project_id,scene_id,account_id,attempt,state) VALUES(?,?,?,?,'receiving')",
                      (pid,sid,aid,last['attempt'])).lastrowid
        log(c,f'#{pid} · Đang nhận lại clip cảnh {scene["pos"]}')
    threading.Thread(target=run_worker,args=(p,scene,None,aid,job),kwargs={'recover':True},daemon=True).start()


def start_check(pid,sid,file=None):
    with db(True) as c:
        p=project(c,pid)
        s=next((s for s in p['scenes'] if s['id']==sid),None)
        if not s or p['status'] not in ('review','paused','draft'):
            raise ValueError('Đợi dự án dừng trước khi kiểm tra clip.')
        if file:
            if s['status'] not in ('awaiting_clip','review_needed','pending'):
                raise ValueError('Cảnh này đã có clip hợp lệ.')
            if s['pos']>1:
                prev=p['scenes'][s['pos']-2]
                if prev['chapter']==s['chapter'] and prev['status']!='done':
                    raise ValueError('Hoàn thành cảnh trước trong chương trước khi nhập MP4.')
            s['video']=file
        elif s['status']!='review_needed' or not s['video'] or not (RAW/s['video']).is_file():
            raise ValueError('Không có clip để kiểm tra. Hãy nhận lại MP4 từ Muse.')
        if p['status']=='review':
            c.execute("UPDATE projects SET status='queued' WHERE id=?",(pid,))
        c.execute("UPDATE scenes SET status='running',video=?,frame=NULL,score=NULL,note='Kiểm tra MP4 trên máy' WHERE id=?",
                  (s['video'],sid))
        job=c.execute("INSERT INTO jobs(project_id,scene_id,attempt,state) VALUES(?,?,0,'checking')",
                      (pid,sid)).lastrowid
        log(c,f'#{pid} · Kiểm tra cảnh {s["pos"]} từ MP4 trên máy')
    threading.Thread(target=run_worker,args=(p,s,None,None,job),kwargs={'recheck':True},daemon=True).start()


@app.post('/api/projects/{pid}/check/{sid}')
def check_existing(pid:int,sid:int):
    start_check(pid,sid)


@app.post('/api/projects/{pid}/clip/{sid}')
async def import_clip(pid:int,sid:int,request:Request):
    name=uuid4().hex+'.mp4'
    path=RAW/name
    try:
        with path.open('xb') as stream:
            size=0
            async for chunk in request.stream():
                size+=len(chunk)
                if size>256*1024**2:
                    raise ValueError('MP4 vượt 256 MiB.')
                await run_in_threadpool(stream.write,chunk)
        with path.open('rb') as stream:
            if stream.read(8)[4:]!=b'ftyp':
                raise ValueError('Tệp không có định dạng MP4.')
        try:
            seconds,_=await run_in_threadpool(probe,path)
        except Exception as exc:
            raise ValueError('Không đọc được video MP4.') from exc
        if not 0<seconds<=120:
            raise ValueError('Clip cần có thời lượng tối đa 120 giây.')
        await run_in_threadpool(start_check,pid,sid,name)
    except BaseException:
        path.unlink(missing_ok=True)
        raise


@app.post('/api/projects/{pid}/{action}')
def control(pid:int,action:str,sid:int=0,body:dict|None=None):
    with db(True) as c:
        p=project(c,pid)
        if body and body.get('revision') and body['revision']!=p['revision']:
            raise HTTPException(409,'Dự án đã thay đổi. Mở lại dự án để xem trạng thái mới nhất.')
        if action=='pause' and p['status']=='queued':
            c.execute("UPDATE projects SET status='paused' WHERE id=?",(pid,))
            log(c,f'#{pid} · Đã ngừng nhận cảnh mới')
            return project(c,pid)
        if p['status'] in ('queued','exporting') or any(s['status']=='running' for s in p['scenes']):
            raise ValueError('Đang xử lý')
        if action=='assign':
            aid=(body or {}).get('account_id')
            if aid is not None:
                if type(aid)!=int:
                    raise ValueError('Tài khoản không hợp lệ')
                one(c,'SELECT id FROM accounts WHERE id=?',aid)
            config=json.loads(one(c,'SELECT config FROM projects WHERE id=?',pid)['config'])
            config['account_id']=aid
            if body and 'account_failover' in body:
                if not isinstance(body['account_failover'],bool):
                    raise ValueError('Tùy chọn failover không hợp lệ')
                config['account_failover']=body['account_failover']
            c.execute('UPDATE projects SET config=? WHERE id=?',(json.dumps(config),pid))
            fail_label=' (cho phép chuyển acc)' if config.get('account_failover') and aid else ''
            log(c,f'#{pid} · Chọn tài khoản {aid or "tự động"}{fail_label}')
            return project(c,pid)
        if action=='audio':
            if not body or p['status'] not in ('done','error') or any(s['status']!='done' for s in p['scenes']):
                raise ValueError('Chỉ lồng lại tiếng khi đã có tất cả clip.')
            if body.get('ids')!=[s['id'] for s in p['scenes']]:
                raise ValueError('Danh sách cảnh đã thay đổi. Hãy mở lại dự án.')
            lines=body.get('lines')
            if not isinstance(lines,list) or len(lines)!=len(p['scenes']):
                raise ValueError('Danh sách lời đọc không khớp.')
            for s,line in zip(p['scenes'],lines):
                s['dialogue']=line
            updated=Project.model_validate({**p,'voice':body.get('voice'),'bgm':body.get('bgm')})
            if updated.voice.mode=='muse':
                raise ValueError('Thoại do Muse tạo cần tạo lại clip.')
            config=json.loads(one(c,'SELECT config FROM projects WHERE id=?',pid)['config'])
            config.update(voice=updated.voice.model_dump(),bgm=updated.bgm)
            c.execute('UPDATE projects SET config=? WHERE id=?',(json.dumps(config),pid))
            c.executemany('UPDATE scenes SET spec=? WHERE id=?',
                          [(s.model_dump_json(),row['id']) for s,row in zip(updated.scenes,p['scenes'])])
        elif action in ('retry','approve'):
            s=one(c,'SELECT * FROM scenes WHERE project_id=? AND id=?',pid,sid)
            if action=='approve':
                if (s['status']!='review_needed' or not s['video'] or not s['frame']
                        or not (RAW/s['video']).is_file() or not (FRAMES/s['frame']).is_file()):
                    raise ValueError('Cần clip có frame hợp lệ')
                c.execute("UPDATE scenes SET status='done' WHERE id=?",(sid,))
            else:
                spec=json.loads(s['spec'])
                if body and 'action' in body:
                    spec['action']=body['action']
                c.execute('UPDATE scenes SET spec=? WHERE id=?',(Scene.model_validate(spec).model_dump_json(),sid))
                c.execute("""UPDATE scenes SET status='pending',video=NULL,frame=NULL,start_frame=NULL,
                          thread_url=NULL,retries=0,note=NULL,score=NULL WHERE project_id=? AND chapter=? AND pos>=?""",
                          (pid,s['chapter'],s['pos']))
        elif action=='export':
            if any(s['status']!='done' for s in p['scenes']):
                raise ValueError('Chưa đủ cảnh')
        elif action!='run':
            raise HTTPException(404)
        c.execute("UPDATE projects SET status='queued',final=NULL,error=NULL WHERE id=?",(pid,))
        log(c,f'#{pid} · {action}')
        return project(c,pid)


@app.post('/api/storage/cleanup')
def storage_cleanup(body:dict|None=None):
    dry_run = True if not body else bool(body.get('dry_run', True))
    with db(not dry_run) as c:
        return cleanup_orphans(c, dry_run=dry_run)


@app.post('/api/accounts')
def add_account(body:dict):
    label=str(body.get('label','')).strip()
    if not 1<=len(label)<=80:
        raise ValueError('Cần tên tài khoản')
    with db(True) as c:
        try:
            c.execute('INSERT INTO accounts(label) VALUES(?)',(label,))
        except sqlite3.IntegrityError:
            raise ValueError('Tên đã có')


def login(aid,event):
    try:
        status = MuseDriver().open_for_manual_login(aid,event)
        msg = None
    except Pause as exc:
        status,msg=exc.status,str(exc)
    except Exception as exc:
        status='need_login'
        operation = str(exc).partition(':')[0]
        msg = {
            'BrowserType.launch_persistent_context': 'Không mở được Chrome. Kiểm tra cửa sổ cũ của tài khoản.',
            'Page.goto': 'Chrome không tải được trang Muse. Kiểm tra kết nối.',
            'Locator.count': 'Không đọc được các thành phần trên trang Muse.',
            'Page.wait_for_timeout': 'Tab Muse đã đóng hoặc ngắt kết nối.',
        }.get(operation, f'Lỗi kết nối phiên Muse ({type(exc).__name__})')
    with db(True) as c:
        c.execute('UPDATE accounts SET status=?,error=?,screenshot=NULL,until=unixepoch()+300 WHERE id=?',(status,msg,aid))
        log(c,f'Tài khoản {aid} · {msg or status}')
        manual.pop(aid,None)


@app.post('/api/accounts/{aid}/probe')
def probe_account(aid:int):
    with db(True) as c:
        row=one(c,'SELECT status FROM accounts WHERE id=?',aid)
        if row['status'] in ('busy','manual','planning'):
            raise ValueError('Tài khoản đang bận')
        prev=row['status']
        if not c.execute("UPDATE accounts SET status='manual' WHERE id=? AND status=?",(aid,prev)).rowcount:
            raise ValueError('Tài khoản đang bận')
    try:
        result=MuseDriver().probe_selectors(aid)
    except Pause as exc:
        raise ValueError(str(exc)) from exc
    except Exception as exc:
        raise ValueError(f'Không kiểm tra được selector ({type(exc).__name__}).') from exc
    finally:
        with db(True) as c:
            c.execute("UPDATE accounts SET status=? WHERE id=? AND status='manual'",(prev,aid))
    with db(True) as c:
        summary='OK' if result['ok'] else f"thiếu {len(result['missing'])}, cảnh báo {len(result['warnings'])}"
        log(c,f"Tài khoản {aid} · Kiểm tra selector ({result['mode']}): {summary}")
    return result


@app.post('/api/accounts/{aid}/{action}')
def account(aid:int,action:str):
    with db(True) as c:
        row=one(c,'SELECT status FROM accounts WHERE id=?',aid)
        if action=='resume' and aid in manual:
            manual[aid].set()
            return
        if row['status'] in ('busy','manual','planning'):
            raise ValueError('Tài khoản đang bận')
        if action=='delete':
            if c.execute("SELECT 1 FROM projects WHERE json_extract(config,'$.account_id')=? LIMIT 1",(aid,)).fetchone():
                raise ValueError('Đổi tài khoản của dự án trước khi gỡ.')
            c.execute('DELETE FROM accounts WHERE id=?',(aid,))
        elif action=='enable_chat' and row['status']=='chat_connected':
            c.execute("UPDATE accounts SET status='ready' WHERE id=?",(aid,))
            log(c,f'Tài khoản {aid} · Đã bật tạo video qua Muse Chat')
        elif action=='login':
            c.execute("UPDATE accounts SET status='manual',error=NULL,screenshot=NULL WHERE id=?",(aid,))
            event=manual[aid]=threading.Event()
            threading.Thread(target=login,args=(aid,event),daemon=True).start()
        else:
            raise ValueError('Mở trình duyệt trước khi tiếp tục')
