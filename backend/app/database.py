from collections import defaultdict
import hashlib
import json
import sqlite3
import time
from contextlib import contextmanager
from .schemas import Voice
from .core.prompt_composer import compose
from .config import DATA, RAW, FRAMES, FINAL, ASSETS, PROFILES


@contextmanager
def db(write=False):
    conn = sqlite3.connect(DATA / 'studio.db', timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute('PRAGMA foreign_keys=ON')
        if write:
            conn.execute('BEGIN IMMEDIATE')
        with conn:
            yield conn
    finally:
        conn.close()


def init():
    for directory in (RAW, FRAMES, FINAL, ASSETS, PROFILES):
        directory.mkdir(parents=True, exist_ok=True)
    with db() as c:
        c.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS projects(
          id INTEGER PRIMARY KEY, title TEXT, config TEXT, status TEXT DEFAULT 'draft',
          final TEXT, error TEXT, created_at INTEGER DEFAULT(unixepoch()));
        CREATE TABLE IF NOT EXISTS characters(
          project_id INTEGER REFERENCES projects, name TEXT, spec TEXT, PRIMARY KEY(project_id,name));
        CREATE TABLE IF NOT EXISTS scenes(
          id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER REFERENCES projects,
          pos INTEGER, chapter INTEGER, spec TEXT, status TEXT DEFAULT 'pending',
          retries INTEGER DEFAULT 0, start_frame TEXT, frame TEXT, video TEXT,
          score REAL, note TEXT, thread_url TEXT, UNIQUE(project_id,pos));
        CREATE TABLE IF NOT EXISTS accounts(
          id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT UNIQUE, status TEXT DEFAULT 'need_login',
          used INTEGER DEFAULT 0, until INTEGER DEFAULT 0, error TEXT, last_used INTEGER DEFAULT 0,
          screenshot TEXT);
        CREATE TABLE IF NOT EXISTS jobs(
          id INTEGER PRIMARY KEY, project_id INTEGER, scene_id INTEGER, account_id INTEGER,
          attempt INTEGER, state TEXT, error TEXT, started INTEGER DEFAULT(unixepoch()), finished INTEGER);
        CREATE TABLE IF NOT EXISTS event_logs(
          id INTEGER PRIMARY KEY, message TEXT, created INTEGER DEFAULT(unixepoch()));
        """)
        cols = {r[1] for r in c.execute('PRAGMA table_info(scenes)')}
        if 'thread_url' not in cols:
            c.execute('ALTER TABLE scenes ADD COLUMN thread_url TEXT')
    with db(True) as c:
        # Only a job that never reached the submit button can be safely resent.
        for job in c.execute("SELECT id,state,account_id,scene_id FROM jobs WHERE finished IS NULL").fetchall():
            phase=job['state']
            if phase=='preparing':
                status,note='pending','Chưa gửi yêu cầu. Đang chờ chạy tiếp.'
            elif phase=='checking':
                status,note='review_needed','Đã lưu MP4 trước khi gián đoạn. Hãy kiểm tra lại clip.'
            else:
                status,note='awaiting_clip','Yêu cầu có thể đã gửi. Kiểm tra lịch sử Muse trước khi tạo lại.'
                c.execute("UPDATE accounts SET status='paused_action',error=? WHERE id=? AND status='busy'",
                          (note,job['account_id']))
            c.execute("UPDATE scenes SET status=?,note=? WHERE id=? AND status='running'",
                      (status,note,job['scene_id']))
            c.execute("UPDATE jobs SET state='interrupted',error=?,finished=unixepoch() WHERE id=?",(note,job['id']))
        c.execute("UPDATE accounts SET status='need_login',error=NULL,screenshot=NULL WHERE status IN ('manual','planning')")
        c.execute("UPDATE accounts SET status='ready' WHERE status='busy'")
        c.execute("UPDATE scenes SET status='awaiting_clip',note='Cảnh bị gián đoạn. Kiểm tra lịch sử Muse.' WHERE status='running'")
        c.execute("UPDATE projects SET status='queued' WHERE status='exporting'")


def log(c, message):
    c.execute('INSERT INTO event_logs(message) VALUES(?)', (message,))


def one(c, sql, *params):
    row = c.execute(sql, params).fetchone()
    if row is None:
        raise ValueError('Không tìm thấy dữ liệu')
    return dict(row)


def project(c, pid):
    row = one(c, 'SELECT * FROM projects WHERE id=?', pid)
    row.update(account_id=None,account_failover=False,target_seconds=None,clip_seconds=5,voice=Voice().model_dump())
    row.update(json.loads(row.pop('config')))
    row['characters'] = [json.loads(r[0]) for r in c.execute(
        'SELECT spec FROM characters WHERE project_id=?', (pid,))]
    row['scenes'] = []
    for item in c.execute('SELECT * FROM scenes WHERE project_id=? ORDER BY pos', (pid,)):
        scene = dict(item)
        scene.update(json.loads(scene.pop('spec')))
        row['scenes'].append(scene)
    # Detect edits made from another tab, including changes to completed clips.
    row['revision']=hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()
    return row


def reusable_scenes(old, data):
    # Match the prefix of each chapter. Later frames depend on the first changed shot.
    chapters=defaultdict(list)
    for scene in old['scenes']:
        chapters[scene['chapter']].append(scene)
    keep={}
    chapter=None
    for pos,scene in enumerate(data['scenes'],1):
        if scene['chapter']!=chapter:
            chapter=scene['chapter']
            previous=chapters[chapter]
            index=0
        if index>=len(previous):
            continue
        prior=previous[index]
        if (prior['extend']!=scene['extend'] or
                compose(old,prior,None)!=compose(data,scene,None)):
            index=len(previous)
            continue
        keep[pos]=prior
        index+=1
    return keep


def save(c, data, pid=None, *, preview=False):
    if data.get('account_id') and not c.execute('SELECT 1 FROM accounts WHERE id=?',(data['account_id'],)).fetchone():
        raise ValueError('Tài khoản đã bị gỡ. Hãy chọn tài khoản khác.')
    keep={}
    removed=[]
    if pid:
        old=project(c,pid)
        if old['status'] in ('queued','exporting') or any(s['status']=='running' for s in old['scenes']):
            raise ValueError('Dự án đang chạy')
        keep=reusable_scenes(old,data)
        retained={s['id'] for s in keep.values()}
        removed=[s for s in old['scenes'] if s['id'] not in retained]
    if preview:
        return dict(kept=sum(s['status']=='done' for s in keep.values()),
                    reset=[s['pos'] for s in removed if s['video'] or s['status']=='awaiting_clip'],
                    pending=len(data['scenes'])-len(keep)+sum(s['status']=='pending' for s in keep.values()))
    scenes,cast=data.pop('scenes'),data.pop('characters')
    args=(data.pop('title'),json.dumps(data))
    if pid:
        same_output=(old['final'] and len(keep)==len(scenes)==len(old['scenes'])
                     and all(old[k]==data[k] for k in ('voice','target_seconds','bgm','aspect'))
                     and all(all(prev[k]==new[k] for k in ('dialogue','transition','bridge'))
                             for prev,new in zip(old['scenes'],scenes)))
        c.execute('UPDATE projects SET title=?,config=?,status=?,error=NULL,final=? WHERE id=?',
                  (*args,'done' if same_output else 'draft',old['final'] if same_output else None,pid))
        c.execute('DELETE FROM characters WHERE project_id=?',(pid,))
        c.executemany('DELETE FROM scenes WHERE id=?',[(s['id'],) for s in removed])
        if keep:
            c.execute('UPDATE scenes SET pos=-pos WHERE project_id=?',(pid,))
            c.executemany('UPDATE scenes SET pos=?,spec=? WHERE id=?',
                          [(pos,json.dumps(scenes[pos-1]),scene['id']) for pos,scene in keep.items()])
    else:
        pid=c.execute('INSERT INTO projects(title,config) VALUES(?,?)',args).lastrowid
    c.executemany('INSERT INTO characters VALUES(?,?,?)',
                  [(pid,a['name'],json.dumps(a)) for a in cast])
    c.executemany('INSERT INTO scenes(project_id,pos,chapter,spec) VALUES(?,?,?,?)',
                  [(pid,i,s['chapter'],json.dumps(s)) for i,s in enumerate(scenes,1) if i not in keep])
    done=sum(s['status']=='done' for s in keep.values())
    log(c,f'Đã lưu dự án #{pid} · Giữ {done}/{len(scenes)} clip đã duyệt')
    return pid


def cleanup_orphans(c, *, dry_run=True, min_age_seconds=3600):
    if not dry_run:
        busy = (
            c.execute("SELECT 1 FROM projects WHERE status IN ('queued','exporting') LIMIT 1").fetchone()
            or c.execute("SELECT 1 FROM scenes WHERE status='running' LIMIT 1").fetchone()
            or c.execute("SELECT 1 FROM jobs WHERE finished IS NULL LIMIT 1").fetchone()
        )
        if busy:
            raise ValueError('Dừng hàng đợi và chờ tác vụ đang chạy kết thúc trước khi dọn file.')
    refs = {'raw': set(), 'frames': set(), 'final': set(), 'assets': set()}
    for video, frame, start_frame in c.execute('SELECT video,frame,start_frame FROM scenes'):
        if video:
            refs['raw'].add(video)
        if frame:
            refs['frames'].add(frame)
        if start_frame:
            refs['frames'].add(start_frame)
    for (screenshot,) in c.execute('SELECT screenshot FROM accounts WHERE screenshot IS NOT NULL'):
        refs['frames'].add(screenshot)
    for final, config in c.execute('SELECT final,config FROM projects'):
        if final:
            refs['final'].add(final)
        data = json.loads(config or '{}')
        if data.get('bgm'):
            refs['assets'].add(data['bgm'])
        voice_file = (data.get('voice') or {}).get('file')
        if voice_file:
            refs['assets'].add(voice_file)
    for (spec,) in c.execute('SELECT spec FROM characters'):
        for name in (json.loads(spec or '{}').get('refs') or []):
            refs['assets'].add(name)
    now = time.time()
    by_kind = {'raw': 0, 'frames': 0, 'final': 0, 'assets': 0}
    total_bytes = 0
    deleted = 0
    for kind, folder in (('raw', RAW), ('frames', FRAMES), ('final', FINAL), ('assets', ASSETS)):
        if not folder.exists():
            continue
        for entry in folder.iterdir():
            if entry.name in refs[kind] or entry.is_symlink() or not entry.is_file():
                continue
            stat = entry.stat()
            if now - stat.st_mtime < min_age_seconds:
                continue
            by_kind[kind] += 1
            total_bytes += stat.st_size
            if not dry_run:
                entry.unlink(missing_ok=True)
                deleted += 1
    total_count = sum(by_kind.values())
    if not dry_run and deleted:
        log(c, f'Đã dọn {deleted} file rác ({total_bytes / 1048576:.1f} MiB)')
    return dict(dry_run=dry_run, count=total_count, bytes=total_bytes, by_kind=by_kind, deleted=deleted)
