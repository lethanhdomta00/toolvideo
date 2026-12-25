import threading
import logging
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from ..config import COOLDOWN, WORKERS, FRAMES
from ..database import db, log, project
from ..drivers.base import Pause
from ..drivers.muse_web_driver import MuseDriver, muse_url
from .media import inspect_clip, export, aspect_warning
from .prompt_composer import compose


def has_scheduler_work(c):
    return bool(
        c.execute("SELECT 1 FROM projects WHERE status='queued' LIMIT 1").fetchone()
        or c.execute("SELECT 1 FROM accounts WHERE status='cooldown' AND until<=unixepoch() LIMIT 1").fetchone()
        or c.execute("SELECT 1 FROM accounts WHERE used>0 AND date(last_used,'unixepoch','localtime')<>date('now','localtime') LIMIT 1").fetchone()
    )


def claim(c):
    c.execute("UPDATE accounts SET status='ready', error=NULL WHERE status='cooldown' AND until<=unixepoch()")
    c.execute("UPDATE accounts SET used=0 WHERE used>0 AND date(last_used,'unixepoch','localtime')<>date('now','localtime')")
    ready = [r[0] for r in c.execute("SELECT id FROM accounts WHERE status='ready' ORDER BY last_used,id")]
    for pid,assigned,failover,done,blocked,running in c.execute('''
            SELECT p.id,json_extract(p.config,'$.account_id'),coalesce(json_extract(p.config,'$.account_failover'),0),
                   min(s.status='done'),max(s.status IN ('review_needed','awaiting_clip')),max(s.status='running')
            FROM projects p JOIN scenes s ON p.id=s.project_id
            WHERE p.status='queued' GROUP BY p.id ORDER BY p.id'''):
        if done:
            c.execute("UPDATE projects SET status='exporting' WHERE id=?", (pid,))
            return (project(c,pid),None,None,None,None)
        if blocked:
            if not running:
                c.execute("UPDATE projects SET status='review' WHERE id=?", (pid,))
            continue
        if not ready:
            continue
        if assigned and assigned not in ready:
            if not failover:
                continue
            aid=ready[0]
        else:
            aid=assigned or ready[0]
        p = project(c,pid)
        previous = None
        for s in p['scenes']:
            if previous and s['chapter']!=previous['chapter']:
                previous = None
            if s['status']=='pending' and (not previous or previous['status']=='done'):
                if previous and (not previous['frame'] or not (FRAMES/previous['frame']).is_file()):
                    c.execute("UPDATE scenes SET status='review_needed',frame=NULL,note=? WHERE id=?",
                              ('Thiếu khung nối. Kiểm tra lại clip để trích lại hình.',previous['id']))
                    log(c,f"#{pid} · Thiếu khung cuối cảnh {previous['pos']}")
                    break
                c.execute("UPDATE accounts SET status='busy',last_used=unixepoch() WHERE id=?", (aid,))
                s['start_frame'] = previous['frame'] if previous else None
                c.execute("UPDATE scenes SET status='running',start_frame=? WHERE id=?", (s['start_frame'],s['id']))
                job = c.execute("""INSERT INTO jobs(project_id,scene_id,account_id,attempt,state)
                    VALUES(?,?,?,(SELECT count(*)+1 FROM jobs WHERE scene_id=?),'preparing')""",
                    (pid,s['id'],aid,s['id'])).lastrowid
                log(c,f"#{pid} · Cảnh {s['pos']} → tài khoản {aid}")
                return p,s,previous,aid,job
            previous = s


def render(p):
    try:
        file = export(p)
        state,error = 'done',None
    except Exception as exc:
        file,state,error = None,'error',str(exc)[:500]
    with db(True) as c:
        c.execute('UPDATE projects SET status=?,final=?,error=? WHERE id=?',(state,file,error,p['id']))
        log(c,f"#{p['id']} · {error or 'Đã xuất MP4'}")


def duration_only_issue(note):
    parts = [part.strip() for part in (note or '').split(' · ')
             if part.strip() and part.strip() != 'Không có audio, sẽ chèn im lặng.']
    return bool(parts) and all(part.startswith('Sai thời lượng ') for part in parts)


def checkpoint(job, sid, stage, video=None):
    with db(True) as c:
        if not c.execute('''UPDATE jobs SET state=? WHERE id=? AND scene_id=? AND finished IS NULL
                             AND (?!='submitted' OR state='preparing')''',
                         (stage,job,sid,stage)).rowcount:
            raise RuntimeError('Lượt tạo không còn hoạt động')
        if stage=='submitted':
            c.execute('UPDATE accounts SET used=used+1 WHERE id=(SELECT account_id FROM jobs WHERE id=?)',(job,))
        if stage=='checking':
            c.execute("UPDATE scenes SET video=?,frame=NULL,score=NULL,note=NULL WHERE id=?", (video,sid))
        log(c,f"Lượt {job} · "+('Đang kiểm tra MP4' if stage=='checking' else 'Bắt đầu gửi tới Muse'))


def execute(p,s,prev,aid,job,driver=MuseDriver,*,recover=False,recheck=False):
    if s is None:
        return render(p)
    prompt,refs = compose(p,s,prev)
    video = frame = score = screenshot = error = None
    account,delay = 'cooldown',COOLDOWN
    retries = s['retries']
    saved=False

    def downloaded(name):
        nonlocal saved
        checkpoint(job,s['id'],'checking',name)
        saved=True

    def record_thread(url):
        if not url or not muse_url(url):
            return
        with db(True) as c:
            c.execute('UPDATE scenes SET thread_url=? WHERE id=?', (url, s['id']))
            log(c, f"#{p['id']} · Cảnh {s['pos']} · Thread Muse: {url}")

    def record_warning(msg):
        if not msg:
            return
        with db(True) as c:
            log(c, f"#{p['id']} · Cảnh {s['pos']} · {msg}")

    try:
        if recheck:
            video=s['video']
        else:
            instance=driver()
            instance.before_submit=lambda: checkpoint(job,s['id'],'submitted')
            instance.after_download=downloaded
            instance.on_thread_url=record_thread
            instance.on_warning=record_warning
            if recover:
                saved_thread=s.get('thread_url')
                video=instance.receive_download(aid, saved_thread) if saved_thread else instance.receive_download(aid)
                account='paused_action'
                error='Đã nhận clip. Mở Chrome để bật lại tài khoản khi cần tạo cảnh mới.'
            else:
                video=instance.generate_scene(aid,prompt,refs,s['start_frame'],s['extend'])
    except Exception as exc:
        issue = exc if isinstance(exc,Pause) else Pause(f'Lỗi trình duyệt ({type(exc).__name__}). Kiểm tra Chrome, phiên và selectors.json')
        account,error,screenshot = issue.status,str(issue),issue.screenshot
        with db() as c:
            phase=c.execute('SELECT state FROM jobs WHERE id=?',(job,)).fetchone()[0]
        status,note,delay = 'pending',error,300
        if phase=='checking':
            raise
        if recover or phase=='submitted':
            status='awaiting_clip'
            note=error+' · Kiểm tra cuộc trò chuyện cũ. Studio sẽ không tự gửi lại.'
            if account!='need_login':
                account='paused_action'
    else:
        if not saved and not recheck:
            downloaded(video)
        try:
            frame,score,note,passed = inspect_clip(video,s,refs)
            ratio_note = aspect_warning(video, p.get('aspect')) if video else ''
            if ratio_note:
                note = ' · '.join(filter(None, [note, ratio_note]))
        except Exception as exc:
            status='review_needed'
            note=f'Chưa kiểm tra được MP4 ({type(exc).__name__}). Kiểm tra lại clip hoặc nhận lại MP4.'
        else:
            if passed:
                status='done'
            elif not recover and not recheck and retries<2 and not duration_only_issue(note):
                status='pending'
                retries+=1
            else:
                status='review_needed'
    with db(True) as c:
        if aid is not None:
            c.execute('UPDATE accounts SET status=?,error=?,screenshot=?,until=unixepoch()+? WHERE id=?',
                      (account,error,screenshot,delay,aid))
        c.execute('UPDATE scenes SET status=?,retries=?,frame=?,video=?,score=?,note=? WHERE id=?',
                  (status,retries,frame,video,score,note,s['id']))
        c.execute('UPDATE jobs SET state=?,error=?,finished=unixepoch() WHERE id=?',
                  (status,note,job))
        log(c,f"#{p['id']} · Cảnh {s['pos']} · {status} {note}")


def run_worker(p,s,prev,aid,job,**kwargs):
    try:
        execute(p,s,prev,aid,job,**kwargs)
    except Exception as exc:
        message=f'Lỗi xử lý ({type(exc).__name__}). Kiểm tra tiến độ trước khi tiếp tục.'
        logging.error('Project %s job %s: %s',p['id'],job,type(exc).__name__)
        with db(True) as c:
            if s is None:
                c.execute("UPDATE projects SET status='error',error=? WHERE id=?",(message,p['id']))
            else:
                phase=c.execute('SELECT state FROM jobs WHERE id=?',(job,)).fetchone()[0]
                status='review_needed' if phase=='checking' else 'awaiting_clip'
                c.execute("UPDATE scenes SET status=?,note=? WHERE id=? AND status='running'",(status,message,s['id']))
                c.execute("UPDATE jobs SET state='interrupted',error=?,finished=unixepoch() WHERE id=?",(message,job))
                c.execute("UPDATE accounts SET status='paused_action',error=? WHERE id=? AND status='busy'",(message,aid))
            log(c,f"#{p['id']} · {message}")


def schedule(stop: threading.Event):
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        active = set()
        while not stop.wait(.8):
            for task in list(active):
                if task.done():
                    active.remove(task)
                    if task.exception():
                        logging.error('Không lưu được trạng thái worker: %s',type(task.exception()).__name__)
            try:
                with db() as c:
                    if not has_scheduler_work(c):
                        continue
                while len(active)<WORKERS:
                    with db(True) as c:
                        work = claim(c)
                    if not work:
                        break
                    active.add(pool.submit(run_worker,*work))
            except sqlite3.Error as exc:
                logging.error('SQLite scheduler: %s',type(exc).__name__)
                stop.wait(3)
