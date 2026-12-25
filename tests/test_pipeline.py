import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

tmp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1])
os.environ['STUDIO_DATA']=tmp.name
os.environ.pop('STUDIO_PLANNER',None)
os.environ.pop('STUDIO_VISION',None)

from fastapi.testclient import TestClient
from backend.app.main import app,init,db
from backend.app.config import ASSETS,RAW,FRAMES,FINAL
assert RAW.is_relative_to(Path(tmp.name)), "Tests require isolated workspace"
from backend.app.core.media import run,probe,inspect_clip
from backend.app.core.scheduler import claim,execute
from backend.app.drivers.base import Pause


class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init()
        cls.client=TestClient(app,headers={'x-studio':'1'})
        run('-f','lavfi','-i','testsrc2=size=320x180:rate=24:duration=2',
            '-c:v','libx264',RAW/'sample.mp4')
        run('-i',RAW/'sample.mp4','-f','lavfi','-i','sine=frequency=440:duration=2',
            '-c:v','copy','-c:a','aac',RAW/'sound.mp4')
        run('-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t',1,ASSETS/('a'*32+'.wav'))

    def post(self,path,body):
        r=self.client.post('/api/'+path,json=body)
        self.assertEqual(r.status_code,200,r.text)
        return r.json()

    def test_chain(self):
        for account in ['one','two']:
            self.post('accounts',dict(label=account))
        scenes=self.post('plan',dict(premise='a\nb\nc\n\nd\ne',names=['An'],duration=2))
        self.assertEqual([s['chapter'] for s in scenes],[1,1,1,2,2])
        scenes[1].update(bridge='J',transition='dissolve')
        scenes[2].update(bridge='L')
        p=self.post('projects?run=true',dict(title='Test',characters=[dict(name='An',visual='green jacket')],
                                             bgm='a'*32+'.wav',scenes=scenes))
        self.assertEqual(self.post(f"projects/{p['id']}/pause",{})['status'],'paused')
        with db(True) as c:
            self.assertIsNone(claim(c))
        self.post(f"projects/{p['id']}/run",{})
        with db(True) as c:
            c.execute("UPDATE accounts SET status='ready'")
            first=claim(c)
            second=claim(c)
            self.assertEqual(second[1]['pos'],4)
            self.assertIsNone(claim(c))
        init()
        calls=[]
        class Driver:
            def generate_scene(self,aid,prompt,refs,start,extend):
                calls.append((aid,prompt,start))
                if len(calls)==2:
                    raise Pause('login','need_login')
                name=f'{len(calls)}.mp4'
                shutil.copy(RAW/('sample.mp4' if len(calls)%2 else 'sound.mp4'),RAW/name)
                return name
        for i in range(7):
            with db(True) as c:
                c.execute("UPDATE accounts SET status='ready' WHERE status='cooldown'")
                work=claim(c)
            self.assertIsNotNone(work)
            execute(*work,driver=Driver)
        result=self.client.get('/api/projects/'+str(p['id'])).json()
        self.assertEqual(result['status'],'done',result.get('error'))
        self.assertNotEqual(calls[1][0],calls[2][0])
        self.assertEqual(calls[1][2],calls[2][2])
        self.assertTrue((FRAMES/calls[2][2]).is_file())
        self.assertIsNone(calls[4][2])
        self.assertIn('green jacket',calls[-1][1])
        duration,audio=probe(FINAL/result['final'])
        self.assertTrue(audio)
        self.assertAlmostEqual(duration,10-.625-5/24,delta=.09)
        with db(True) as c:
            c.execute("UPDATE accounts SET status='ready'")
        sid=result['scenes'][2]['id']
        self.post(f"projects/{p['id']}/retry?sid={sid}",{'action':'retake'})
        with patch('backend.app.core.scheduler.inspect_clip',return_value=('frame.png',5,'drift',False)):
            for i in range(3):
                with db(True) as c:
                    c.execute("UPDATE accounts SET status='ready'")
                    work=claim(c)
                execute(*work,driver=Driver)
        with db(True) as c:
            self.assertIsNone(claim(c))
        review=self.client.get('/api/projects/'+str(p['id'])).json()
        self.assertEqual(review['status'],'review')
        self.assertEqual(review['scenes'][2]['retries'],2)
        self.assertEqual(review['scenes'][3]['status'],'done')

    def test_qc(self):
        run('-f','lavfi','-i','color=black:size=320x180:duration=2',RAW/'black.mp4')
        self.assertFalse(inspect_clip('black.mp4',{'duration':2},[])[3])
        self.assertFalse(inspect_clip('sample.mp4',{'duration':5},[])[3])

    def test_ui(self):
        for url in ['/','/studio.css','/vue.js','/creative.js','/app.js','/api/state']:
            self.assertEqual(self.client.get(url).status_code,200,url)
        self.assertEqual(self.client.get('/media/profiles/file.txt').status_code,404)
        self.assertEqual(TestClient(app).post('/api/accounts',json={'label':'evil'}).status_code,403)
        self.assertEqual(self.client.post('/api/projects',json={'title':'x','scenes':[{'action':'A'}],'bgm':'../file'}).status_code,422)

    def test_prompt_case_and_ai_chapters(self):
        from backend.app.core.prompt_composer import compose
        from backend.app.core.story_planner import timed_ai
        project={'aspect':'16:9','style':{'visual':'film','palette':'warm','motion':'slow','forbidden':''},
                 'characters':[{'name':'Milo','visual':'yellow puppy','wardrobe':'blue collar','voice':'soft','refs':['milo.png']}],
                 'voice':{'mode':'muse','language':'unknown-lang','gender':'male','tone':'warm'}}
        scene={'duration':5,'characters':[' milo '],'location':'porch','time':'day','camera':'wide',
               'emotion_start':'calm','emotion_end':'happy','action':'runs','dialogue':''}
        prompt,refs=compose(project,scene,None)
        self.assertIn('Lock Milo:',prompt)
        self.assertEqual(refs,['milo.png'])
        self.assertIn('Vietnamese',prompt)
        scenes=timed_ai('story',['Milo'],5,3,ask=lambda _:{'continuity':'ok','scenes':[
            {'action':'a','chapter':1,'characters':['milo']},
            {'action':'b','chapter':2,'characters':['Milo ']},
            {'action':'c','chapter':1,'characters':['Milo']}]})
        self.assertEqual([s['chapter'] for s in scenes],[1,2,2])
        self.assertEqual([s['characters'] for s in scenes],[['Milo'],['Milo'],['Milo']])

    def test_thread_url_saved_and_used_on_recover(self):
        self.post('accounts',dict(label='thread-acc'))
        p=self.post('projects',dict(title='ThreadTest',scenes=[dict(action='walk',duration=2)]))
        pid=p['id']
        scene=p['scenes'][0]
        with db(True) as c:
            aid=c.execute("SELECT id FROM accounts WHERE label='thread-acc'").fetchone()[0]
            c.execute("UPDATE scenes SET status='running' WHERE id=?",(scene['id'],))
            job=c.execute("INSERT INTO jobs(project_id,scene_id,account_id,attempt,state) VALUES(?,?,?,1,'preparing')",(pid,scene['id'],aid)).lastrowid
        url='https://muse.ai/thread/xyz-999'
        received=[]
        class ThreadDriver:
            on_thread_url=None
            def generate_scene(self,aid,prompt,refs,start,extend):
                self.on_thread_url(url)
                raise Pause('timeout','paused_action')
            def receive_download(self,aid,thread_url=None):
                received.append(thread_url)
                shutil.copy(RAW/'sample.mp4',RAW/'recovered_thread.mp4')
                return 'recovered_thread.mp4'
        execute(p,scene,None,aid,job,driver=ThreadDriver)
        saved=self.client.get(f'/api/projects/{pid}').json()['scenes'][0]
        self.assertEqual(saved['thread_url'],url)
        with db(True) as c:
            c.execute("UPDATE scenes SET status='running' WHERE id=?",(saved['id'],))
            job=c.execute("INSERT INTO jobs(project_id,scene_id,account_id,attempt,state) VALUES(?,?,?,2,'receiving')",(pid,saved['id'],aid)).lastrowid
        execute(self.client.get(f'/api/projects/{pid}').json(),saved,None,aid,job,driver=ThreadDriver,recover=True)
        self.assertEqual(received,[url])

    def test_receive_existing(self):
        from backend.app.drivers.muse_web_driver import MuseDriver
        from backend.app.database import project
        self.post('accounts',dict(label='recover'))
        p=self.post('projects?run=true',dict(title='Recover',scenes=[dict(action='test',duration=2)]))
        pid=p['id']
        sid=p['scenes'][0]['id']
        with db(True) as c:
            aid=c.execute("SELECT id FROM accounts WHERE label='recover'").fetchone()[0]
            c.execute("INSERT INTO jobs(project_id,scene_id,account_id,attempt,state) VALUES(?,?,?,1,'pending')",(pid,sid,aid))
        def start(**kwargs):
            thread=type('Inline',(),{})()
            thread.start=lambda: kwargs['target'](*kwargs['args'],**kwargs['kwargs'])
            return thread
        from backend.app.main import receive
        with patch('backend.app.main.threading.Thread',side_effect=start), \
             patch.object(MuseDriver,'generate_scene') as generate, \
             patch.object(MuseDriver,'receive_download',return_value='sample.mp4') as download:
            receive(pid,sid)
            download.assert_called_once_with(aid)
            generate.assert_not_called()
        with db() as c:
            scene=project(c,pid)['scenes'][0]
            self.assertEqual(scene['status'],'done')
            self.assertTrue((FRAMES/scene['frame']).is_file())

    def test_timed_story(self):
        for seconds,num in [(15,3),(61,13),(180,36),(600,120)]:
            shots=self.post('plan',dict(premise='Một chú chó tìm đường về nhà',names=['Milo'],duration=5,target_seconds=seconds))
            self.assertEqual(len(shots),num)
            self.assertTrue(all(s['characters']==['Milo'] and s['duration']==5 for s in shots))
            self.assertTrue(all(s['emotion_end']==t['emotion_start'] for s,t in zip(shots,shots[1:])))
            self.assertTrue(all(s['action']!=t['action'] for s,t in zip(shots,shots[1:])))
        p=self.post('projects',dict(title='Long',characters=[dict(name='Milo')],target_seconds=600,clip_seconds=5,scenes=shots))
        saved=self.client.get('/api/projects/'+str(p['id'])).json()
        self.assertEqual((600,5,120),(saved['target_seconds'],saved['clip_seconds'],len(saved['scenes'])))
        for t in [14,601]:
            self.assertEqual(self.client.post('/api/plan',json=dict(premise='a',target_seconds=t)).status_code,422)
        self.assertEqual(self.client.post('/api/plan',json=dict(premise='a\nb\nc\nd',target_seconds=15)).status_code,400)
        shots=self.post('plan',dict(premise='A\nB\n\nC',duration=5,target_seconds=30))
        self.assertEqual([s['chapter'] for s in shots],[1,1,1,1,2,2])

    def test_ai_batches(self):
        def batch(n):
            return dict(continuity='Milo is wet',scenes=[dict(action=f'step {i}',characters=['Milo']) for i in range(n)])
        with patch.dict(os.environ,STUDIO_PLANNER='test'),patch('backend.app.core.story_planner.model',side_effect=[batch(10),batch(2)]) as ai:
            result=self.post('plan',dict(premise='Milo chạy',names=['Milo'],duration=5,target_seconds=60))
            self.assertEqual(len(result),12)
            self.assertIn('Milo is wet',ai.call_args.args[0][1]['content'])
            self.assertTrue(all(s['duration']==5 for s in result))

    def test_target_trim(self):
        from backend.app.core.media import export
        scenes=[dict(video='sound.mp4',transition='cut',bridge='none',duration=2) for i in range(8)]
        name=export(dict(id=99,aspect='16:9',scenes=scenes,target_seconds=15,bgm=''))
        self.assertAlmostEqual(probe(FINAL/name)[0],15,delta=.05)

    def test_muse_writer(self):
        from backend.app.drivers.muse_web_driver import MuseDriver
        self.post('accounts',{'label':'writer'})
        with db(True) as c:
            aid=c.execute("SELECT id FROM accounts WHERE label='writer'").fetchone()[0]
        path='plan/muse/'+str(aid)
        payload=dict(premise='Milo',duration=5,target_seconds=60)
        self.assertEqual(self.client.post('/api/'+path,json=payload).status_code,400)
        with db(True) as c:
            c.execute("UPDATE accounts SET status='chat_connected' WHERE id=?",(aid,))
        with patch.object(MuseDriver,'browser') as browser,patch.object(MuseDriver,'ask_story') as ask, \
             patch.object(MuseDriver,'generate_scene') as gen:
            browser.return_value.__enter__.return_value=(None,None,None)
            ask.side_effect=[dict(scenes=[dict(action='walking')]*10),dict(scenes=[dict(action='home')]*2),dict(scenes=[])]
            result=self.post(path,payload)
            self.assertEqual(len(result),12)
            self.assertEqual(self.client.post('/api/'+path,json=payload).status_code,400)
            gen.assert_not_called()
        with db() as c:
            self.assertEqual(c.execute("SELECT status FROM accounts WHERE id=?",(aid,)).fetchone()[0],'chat_connected')

    def test_voice_mix(self):
        from backend.app.core.media import export
        from backend.app.schemas import Voice
        voice=Voice(mode='local',gender='male',language='vi-vn-x-south').model_dump()
        response=self.client.post('/api/voice/preview',json=dict(voice=voice,text='Xin chào'))
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.content.startswith(b'RIFF'))
        recording='b'*32+'.wav'
        (ASSETS/recording).write_bytes(response.content)
        for mode in ['local','file']:
            scenes=[dict(video='sample.mp4',dialogue=line,duration=2,transition='cut',bridge='none') for line in ['Xin chào','']]
            vid=export(dict(id=109,aspect='16:9',scenes=scenes,bgm='a'*32+'.wav',voice=dict(voice,mode=mode,file=recording)))
            seconds,has_audio=probe(FINAL/vid)
            self.assertTrue(has_audio)
            self.assertAlmostEqual(seconds,4,delta=.05)
            pcm=run('-i',FINAL/vid,'-vn','-ac','1','-ar','16000','-f','s16le','-').stdout
            import numpy as np
            samples=np.frombuffer(pcm,dtype=np.int16).astype(float)
            self.assertGreater(samples[:24000].std(),100)
            self.assertLess(samples[-16000:].std(),10)

    def test_style_and_speech_prompt(self):
        from backend.app.core.prompt_composer import compose
        data=dict(title='Voice',style=dict(preset='Hoạt hình 2D',visual='2D animation'),
                  voice=dict(mode='local'),scenes=[dict(action='Smile',dialogue='Chào bạn')])
        result=self.post('projects',data)
        self.assertEqual(result['style']['preset'],'Hoạt hình 2D')
        text,_=compose(result,result['scenes'][0],None)
        self.assertIn('2D animation',text)
        self.assertNotIn('Chào bạn',text)
        result['voice']['mode']='muse'
        text,_=compose(result,result['scenes'][0],None)
        self.assertIn('Vietnamese',text)
        self.assertIn('Chào bạn',text)
        data['voice']=dict(mode='file',file='../bad.wav')
        self.assertEqual(self.client.post('/api/projects',json=data).status_code,422)

    def test_redub_existing_clips(self):
        from backend.app.core.scheduler import render
        p=self.post('projects',dict(title='Dub',scenes=[dict(action='Run',duration=2)]))
        sid=p['scenes'][0]['id']
        with db(True) as c:
            c.execute("UPDATE scenes SET status='done',video='sample.mp4' WHERE id=?",(sid,))
            c.execute("UPDATE projects SET status='done' WHERE id=?",(p['id'],))
        path=f"projects/{p['id']}/audio"
        payload=dict(voice=dict(mode='local'),ids=[sid],lines=['Đi nào!'],bgm='')
        self.assertEqual(self.client.post('/api/'+path,json={**payload,'ids':[sid+1]}).status_code,400)
        updated=self.post(path,payload)
        self.assertEqual(updated['scenes'][0]['video'],'sample.mp4')
        self.assertEqual(updated['scenes'][0]['dialogue'],'Đi nào!')
        render(updated)
        result=self.client.get('/api/projects/'+str(p['id'])).json()
        self.assertEqual(result['status'],'done',result['error'])
        with db() as c:
            self.assertEqual(c.execute('SELECT count(*) FROM jobs WHERE project_id=?',(p['id'],)).fetchone()[0],0)

    def test_guide(self):
        import re
        data=self.client.get('/api/guide').json()
        chapters=data['chapters']
        ids={c['id'] for c in chapters}
        self.assertEqual(len(ids),9)
        html=data['intro']+''.join(c['html'] for c in chapters)
        self.assertIn('<table>',html)
        self.assertIn('<pre>',html)
        self.assertNotIn('href="data/',html)
        self.assertTrue(set(re.findall('href="#([^"]+)"',html))<=ids)
        self.assertEqual(self.client.get('/api/guide/readme').status_code,200)


class Reliability(unittest.TestCase):
    def setUp(self):
        from backend.app import database
        self.folder=tempfile.TemporaryDirectory(dir=tmp.name)
        self.addCleanup(self.folder.cleanup)
        isolator=patch.object(database,'DATA',Path(self.folder.name))
        isolator.start()
        self.addCleanup(isolator.stop)
        init()
        self.client=TestClient(app,headers={'x-studio':'1'})
        with db(True) as c:
            c.executemany("INSERT INTO accounts(label,status) VALUES(?,'ready')",[('a',),('b',)])
        self.data=dict(title='Film',scenes=[dict(action='Walk',duration=2),dict(action='Sit',duration=2),
                                            dict(chapter=2,action='Jump',duration=2)])

    def create(self):
        self.data['account_id']=1
        res=self.client.post('/api/projects?run=true',json=self.data)
        self.assertEqual(res.status_code,200,res.text)
        with db(True) as c:
            return claim(c)

    def test_crash_after_submit(self):
        from backend.app.core.scheduler import checkpoint
        p,s,prev,aid,job=self.create()
        checkpoint(job,s['id'],'submitted')
        with self.assertRaises(RuntimeError):
            checkpoint(job,s['id'],'submitted')
        init()
        with db(True) as c:
            c.execute("UPDATE accounts SET status='ready'")
            self.assertIsNone(claim(c))
        project=self.client.get('/api/projects/1').json()
        self.assertEqual(project['status'],'review')
        self.assertEqual(project['scenes'][0]['status'],'awaiting_clip')
        self.assertEqual(self.client.post('/api/projects/1/retry?sid=1',json={'action':'New'}).status_code,200)
        with db(True) as c:
            self.assertEqual(claim(c)[1]['id'],s['id'])

    def test_timeout_after_click(self):
        class Driver:
            def generate_scene(self,*args):
                self.before_submit()
                raise Pause('timeout')
        execute(*self.create(),driver=Driver)
        with db(True) as c:
            self.assertIsNone(claim(c))
            self.assertEqual(c.execute("SELECT status FROM scenes WHERE id=1").fetchone()[0],'awaiting_clip')

    def test_preserve_chapters(self):
        self.create()
        with db(True) as c:
            c.execute("UPDATE projects SET status='done'")
            c.execute("UPDATE jobs SET state='done',finished=unixepoch()")
            c.execute("UPDATE scenes SET status='done',frame='a.png',video='a.mp4'")
        self.data['scenes'][0]['transition']='fade'
        self.data['scenes'][1]['action']='Turn'
        self.data['title']='New title'
        preview=self.client.post('/api/projects?pid=1&preview=true',json=self.data).json()
        self.assertEqual(preview,{'kept':2,'reset':[2],'pending':1})
        self.assertEqual(self.client.get('/api/projects/1').json()['title'],'Film')
        updated=self.client.post('/api/projects?pid=1',json=self.data).json()
        self.assertEqual([s['id'] for s in updated['scenes']],[1,4,3])
        self.assertEqual([s['video'] for s in updated['scenes']],['a.mp4',None,'a.mp4'])
        self.data['scenes'][0]['action']='Changed'
        self.data['scenes'].insert(2,dict(action='Added'))
        updated=self.client.post('/api/projects?pid=1',json=self.data).json()
        self.assertEqual([s['status'] for s in updated['scenes']],['pending']*3+['done'])
        self.assertEqual(updated['scenes'][-1]['id'],3)
        self.data['style']=dict(visual='A different style')
        preview=self.client.post('/api/projects?pid=1&preview=true',json=self.data).json()
        self.assertEqual(preview['kept'],0)

    def test_worker_error_and_account_isolation(self):
        from backend.app.core.scheduler import run_worker
        work=self.create()
        with db(True) as c:
            self.assertIsNone(claim(c))
        with patch('backend.app.core.scheduler.compose',side_effect=RuntimeError),self.assertLogs(level='ERROR'):
            run_worker(*work)
        with db(True) as c:
            self.assertIsNone(claim(c))
            self.assertEqual(c.execute("SELECT status FROM accounts WHERE id=1").fetchone()[0],'paused_action')
        self.client.post('/api/projects?run=true',json={'title':'Next','scenes':[dict(action='Next')]})
        with db(True) as c:
            self.assertEqual(claim(c)[3],2)

    def test_qc_error_keeps_download(self):
        class Driver:
            def generate_scene(self,*args):
                self.before_submit()
                self.after_download('sample.mp4')
                return 'sample.mp4'
        with patch('backend.app.core.scheduler.inspect_clip',side_effect=OSError):
            execute(*self.create(),driver=Driver)
        with db(True) as c:
            self.assertIsNone(claim(c))
            scene=c.execute('SELECT status,video,retries FROM scenes WHERE id=1').fetchone()
            self.assertEqual(tuple(scene),('review_needed','sample.mp4',0))

    def test_restart_during_qc(self):
        from backend.app.core.scheduler import checkpoint
        p,s,prev,aid,job=self.create()
        checkpoint(job,s['id'],'checking','sample.mp4')
        init()
        with db(True) as c:
            self.assertIsNone(claim(c))
            scene=c.execute('SELECT status,video FROM scenes WHERE id=1').fetchone()
            self.assertEqual(tuple(scene),('review_needed','sample.mp4'))

    def test_import_mp4(self):
        run('-f','lavfi','-i','testsrc2=size=320x180:rate=24:duration=2','-c:v','libx264',RAW/'import.mp4')
        self.client.post('/api/projects',json=self.data)
        url='/api/projects/1/clip/'
        self.assertEqual(self.client.post(url+'1',content=b'bad').status_code,400)
        content=(RAW/'import.mp4').read_bytes()
        self.assertEqual(self.client.post(url+'2',content=content).status_code,400)
        with patch('backend.app.main.run_worker') as worker:
            self.assertEqual(self.client.post(url+'1',content=content).status_code,200)
            import time
            for _ in range(30):
                if worker.called:
                    break
                time.sleep(.01)
            self.assertTrue(worker.call_args.kwargs['recheck'])
            args=worker.call_args.args
        execute(*args,recheck=True)
        first=self.client.get('/api/projects/1').json()['scenes'][0]
        self.assertEqual(first['status'],'done')
        self.assertTrue((FRAMES/first['frame']).is_file())

    def test_hundred_shot_queue(self):
        shots=100
        calls=[]
        class Driver:
            def generate_scene(self,aid,prompt,refs,start,extend):
                self.before_submit()
                calls.append((aid,start))
                return 'shot.mp4'

        def inspect(name,s,refs):
            frame=f"frame-{s['pos']}.png"
            (FRAMES/frame).touch()
            return frame,None,'',True

        self.data['scenes']=[dict(action=f'Action {i}') for i in range(shots)]
        task=self.create()
        with patch('backend.app.core.scheduler.inspect_clip',side_effect=inspect):
            for n in range(shots):
                self.assertEqual(task[1]['pos'],n+1)
                execute(*task,driver=Driver)
                if n==48:
                    init()
                with db(True) as c:
                    c.execute("UPDATE accounts SET until=0 WHERE status='cooldown'")
                    task=claim(c)
        self.assertIsNone(task[1])
        self.assertEqual(calls,[(1,None)]+[(1,f'frame-{i}.png') for i in range(1,shots)])
        with db() as c:
            self.assertEqual(tuple(c.execute("SELECT count(*),count(DISTINCT scene_id) FROM jobs WHERE state='done'").fetchone()),(100,100))

    def test_assignment_change(self):
        self.client.post('/api/projects',json=self.data)
        self.assertEqual(self.client.post('/api/projects/1/assign',json={'account_id':88}).status_code,400)
        self.assertEqual(self.client.post('/api/projects/1/assign',json={'account_id':2}).json()['account_id'],2)
        self.assertEqual(self.client.post('/api/accounts/2/delete',json={}).status_code,400)
        self.client.post('/api/projects/1/run',json={})
        with db(True) as c:
            c.execute("UPDATE accounts SET status='need_login' WHERE id=2")
            self.assertIsNone(claim(c))
            c.execute("UPDATE accounts SET status='ready' WHERE id=2")
            self.assertEqual(claim(c)[3],2)

    def test_single_instance(self):
        import fcntl
        with (Path(self.folder.name)/'studio.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with patch('backend.app.main.DATA',Path(self.folder.name)):
                with self.assertRaisesRegex(RuntimeError,'Studio đang chạy'):
                    with TestClient(app):
                        pass

    def test_wrong_download_stops_resubmit(self):
        from backend.app.drivers.muse_web_driver import MuseDriver
        from unittest.mock import MagicMock
        page=MagicMock(url='https://muse.ai/')
        driver=MuseDriver()
        driver.browser=MagicMock()
        cfg=MagicMock()
        cfg.with_name.return_value.exists.return_value=False
        driver.browser.return_value.__enter__.return_value=(None,page,cfg)
        def bad_download(*args,**kwargs):
            driver.before_submit()
            (RAW/'bad.mp4').write_bytes(b'<html>Login required</html>')
            return 'bad.mp4'
        driver.generate=bad_download
        execute(*self.create(),driver=lambda:driver)
        with db(True) as c:
            self.assertIsNone(claim(c))
            self.assertEqual(tuple(c.execute('SELECT status,video FROM scenes WHERE id=1').fetchone()),('awaiting_clip',None))
            self.assertEqual(c.execute('SELECT used FROM accounts WHERE id=1').fetchone()[0],1)

    def test_rename_preserves_final(self):
        data={'title':'Film','scenes':[dict(action='A')]}
        self.client.post('/api/projects',json=data)
        with db(True) as c:
            c.execute("UPDATE scenes SET video='sample.mp4',status='done'")
            c.execute("UPDATE projects SET final='film.mp4',status='done'")
        result=self.client.post('/api/projects?pid=1',json={**data,'title':'Rename'}).json()
        self.assertEqual(result['final'],'film.mp4')
        self.assertEqual(result['status'],'done')

    def test_stale_editor_cannot_overwrite_or_run(self):
        first=self.client.post('/api/projects',json=self.data).json()
        url='/api/projects?pid=1&revision='+first['revision']
        updated=self.client.post(url,json={**self.data,'title':'New title'}).json()
        self.assertNotEqual(first['revision'],updated['revision'])
        for suffix in ('&preview=true','&run=true'):
            self.assertEqual(self.client.post(url+suffix,json=self.data).status_code,409)
        self.assertEqual(self.client.post('/api/projects/1/run',json={'revision':first['revision']}).status_code,409)
        self.assertEqual(self.client.get('/api/projects/1').json(),updated)

    def test_retry_clears_thread_probe_and_duration_only(self):
        from backend.app.core.scheduler import duration_only_issue
        res = self.client.post('/api/projects', json={'title': 'RetryProbe', 'scenes': [
            dict(action='one', duration=5, chapter=1),
            dict(action='two', duration=5, chapter=1),
            dict(action='three', duration=5, chapter=2),
        ]})
        self.assertEqual(res.status_code, 200, res.text)
        p = res.json()
        s1, s2, s3 = p['scenes']
        with db(True) as c:
            c.executemany('UPDATE scenes SET thread_url=? WHERE id=?', [
                ('https://muse.ai/thread/old-1', s1['id']),
                ('https://muse.ai/thread/old-2', s2['id']),
                ('https://muse.ai/thread/keep-3', s3['id']),
            ])
        res = self.client.post(f"/api/projects/{p['id']}/retry?sid={s1['id']}", json={'action': 'one updated'})
        self.assertEqual(res.status_code, 200, res.text)
        retried = res.json()
        self.assertIsNone(retried['scenes'][0]['thread_url'])
        self.assertIsNone(retried['scenes'][1]['thread_url'])
        self.assertEqual(retried['scenes'][2]['thread_url'], 'https://muse.ai/thread/keep-3')
        with db(True) as c:
            c.execute("UPDATE projects SET status='draft' WHERE id=?", (p['id'],))
            aid = c.execute("INSERT INTO accounts(label,status) VALUES('probe-acc','paused_action')").lastrowid

        sample_report = {'ok': True, 'url': 'https://muse.ai/thread/new', 'mode': 'chat',
                         'matched': {'chat_input': 1}, 'missing': [], 'optional_missing': [], 'warnings': []}
        with patch('backend.app.main.MuseDriver.probe_selectors', return_value=sample_report):
            resp = self.client.post(f'/api/accounts/{aid}/probe', json={})
            self.assertEqual(resp.status_code, 200, resp.text)
            self.assertEqual(resp.json()['ok'], True)
        with db() as c:
            self.assertEqual(c.execute('SELECT status FROM accounts WHERE id=?', (aid,)).fetchone()[0], 'paused_action')

        with patch('backend.app.main.MuseDriver.probe_selectors', side_effect=RuntimeError('boom')):
            resp = self.client.post(f'/api/accounts/{aid}/probe', json={})
            self.assertEqual(resp.status_code, 400)
        with db() as c:
            self.assertEqual(c.execute('SELECT status FROM accounts WHERE id=?', (aid,)).fetchone()[0], 'paused_action')
            c.execute("UPDATE accounts SET status='busy' WHERE id=?", (aid,))
        with patch('backend.app.main.MuseDriver.probe_selectors') as mock_probe:
            self.assertEqual(self.client.post(f'/api/accounts/{aid}/probe', json={}).status_code, 400)
            mock_probe.assert_not_called()
        with db(True) as c:
            c.execute("UPDATE accounts SET status='ready' WHERE id=?", (aid,))

        self.assertTrue(duration_only_issue('Sai thời lượng 8.00s'))
        self.assertTrue(duration_only_issue('Sai thời lượng 8.00s · Không có audio, sẽ chèn im lặng.'))
        self.assertFalse(duration_only_issue('Sai thời lượng 8.00s · Cảnh đen hoặc đứng hình'))
        self.assertFalse(duration_only_issue('drift'))

        class FakeDriver:
            def generate_scene(self, *args):
                return 'sample.mp4'

        with db(True) as c:
            j1 = c.execute("INSERT INTO jobs(project_id,scene_id,account_id,attempt,state) VALUES(?,?,?,1,'preparing')",
                           (p['id'], s1['id'], aid)).lastrowid
            j2 = c.execute("INSERT INTO jobs(project_id,scene_id,account_id,attempt,state) VALUES(?,?,?,1,'preparing')",
                           (p['id'], s2['id'], aid)).lastrowid
        with patch('backend.app.core.scheduler.inspect_clip',
                   return_value=('frame.png', None, 'Sai thời lượng 8.00s · Không có audio, sẽ chèn im lặng.', False)):
            execute(p, s1, None, aid, j1, driver=FakeDriver)
        with patch('backend.app.core.scheduler.inspect_clip',
                   return_value=('frame.png', None, 'Sai thời lượng 8.00s · Cảnh đen hoặc đứng hình', False)):
            execute(p, s2, None, aid, j2, driver=FakeDriver)
        with db() as c:
            r1 = c.execute('SELECT status,retries FROM scenes WHERE id=?', (s1['id'],)).fetchone()
            r2 = c.execute('SELECT status,retries FROM scenes WHERE id=?', (s2['id'],)).fetchone()
        self.assertEqual(tuple(r1), ('review_needed', 0))
        self.assertEqual(tuple(r2), ('pending', 1))

        with patch.dict(os.environ, {'MUSE_DURATION_TOLERANCE': '0.9'}):
            _, _, note, _ = inspect_clip('sample.mp4', {'duration': 5}, [])
            self.assertNotIn('Sai thời lượng', note)

    def test_idle_check_and_cleanup(self):
        import time
        from backend.app.core.scheduler import has_scheduler_work
        from backend.app.database import cleanup_orphans
        # Clear queued projects from earlier tests in this class
        with db(True) as c:
            c.execute("UPDATE projects SET status='paused' WHERE status='queued'")
            c.execute("UPDATE accounts SET status='paused_action', used=0, until=0")
            self.assertFalse(has_scheduler_work(c))
            c.execute("UPDATE accounts SET status='cooldown', until=unixepoch()-5 WHERE id=1")
            self.assertTrue(has_scheduler_work(c))
            c.execute("UPDATE accounts SET status='ready', until=0 WHERE id=1")
            self.assertFalse(has_scheduler_work(c))

        res = self.client.post('/api/projects', json={'title': 'CleanupTest', 'scenes': [
            dict(action='ch1-a', duration=5, chapter=1),
            dict(action='ch2-a', duration=5, chapter=2),
        ]})
        self.assertEqual(res.status_code, 200, res.text)
        p = res.json()
        s1, s2 = p['scenes']
        with db(True) as c:
            c.execute("UPDATE projects SET status='queued' WHERE id=?", (p['id'],))
            self.assertTrue(has_scheduler_work(c))
            c.execute("UPDATE scenes SET status='review_needed' WHERE id=?", (s1['id'],))
            self.assertIsNone(claim(c))
            self.assertEqual(c.execute('SELECT status FROM projects WHERE id=?', (p['id'],)).fetchone()[0], 'review')

        # Storage cleanup dry-run, busy guard, and selective delete
        kept_raw = RAW / 'kept_clip.mp4'
        kept_raw.write_bytes(b'kept')
        fresh_orphan = FRAMES / 'fresh_orphan.png'
        fresh_orphan.write_bytes(b'fresh')
        old_orphan = FRAMES / 'old_orphan.png'
        old_orphan.write_bytes(b'x' * 128)
        old_ts = time.time() - 7200
        os.utime(old_orphan, (old_ts, old_ts))
        os.utime(kept_raw, (old_ts, old_ts))
        with db(True) as c:
            c.execute('UPDATE scenes SET video=? WHERE id=?', ('kept_clip.mp4', s2['id']))
            preview = cleanup_orphans(c, dry_run=True)
            self.assertGreaterEqual(preview['by_kind']['frames'], 1)
            self.assertTrue(old_orphan.exists())
            c.execute("UPDATE projects SET status='queued' WHERE id=?", (p['id'],))
        self.assertEqual(self.client.post('/api/storage/cleanup', json={'dry_run': False}).status_code, 400)
        with db(True) as c:
            c.execute("UPDATE projects SET status='review' WHERE id=?", (p['id'],))
        resp = self.client.post('/api/storage/cleanup', json={'dry_run': False})
        self.assertEqual(resp.status_code, 200, resp.text)
        self.assertFalse(old_orphan.exists())
        self.assertTrue(fresh_orphan.exists())
        self.assertTrue(kept_raw.exists())

    def test_aspect_warning_events_and_failover(self):
        from backend.app.core.media import aspect_warning
        # sample.mp4 is 320x180 (16:9)
        self.assertEqual(aspect_warning('sample.mp4', '16:9'), '')
        warn = aspect_warning('sample.mp4', '9:16')
        self.assertIn('320x180', warn)
        self.assertIn('9:16', warn)
        self.assertEqual(aspect_warning('missing.mp4', '9:16'), '')

        # /api/events filter & paging
        with db(True) as c:
            c.executemany('INSERT INTO event_logs(message) VALUES(?)', [
                (f'ev-tag-{i}',) for i in range(45)
            ])
        first_page = self.client.get('/api/events?limit=20&offset=0&q=ev-tag-').json()
        second_page = self.client.get('/api/events?limit=20&offset=20&q=ev-tag-').json()
        self.assertEqual(len(first_page), 20)
        self.assertEqual(len(second_page), 20)
        self.assertFalse({e['id'] for e in first_page} & {e['id'] for e in second_page})

        # account_failover opt-in only
        with db(True) as c:
            c.execute("UPDATE projects SET status='paused' WHERE status='queued'")
            c.execute("UPDATE accounts SET status='paused_action'")
            a1 = c.execute("INSERT INTO accounts(label,status) VALUES('fo-1','paused_action')").lastrowid
            a2 = c.execute("INSERT INTO accounts(label,status) VALUES('fo-2','ready')").lastrowid
        res = self.client.post('/api/projects', json={'title': 'FailoverTest', 'account_id': a1, 'aspect': '9:16',
                                                      'scenes': [dict(action='clip', duration=2)]})
        self.assertEqual(res.status_code, 200, res.text)
        p = res.json()
        self.assertFalse(p['account_failover'])
        with db(True) as c:
            c.execute("UPDATE projects SET status='queued' WHERE id=?", (p['id'],))
            self.assertIsNone(claim(c))
            c.execute("UPDATE projects SET status='draft' WHERE id=?", (p['id'],))
        updated = self.client.post(f"/api/projects/{p['id']}/assign",
                                   json={'account_id': a1, 'account_failover': True})
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertTrue(updated.json()['account_failover'])
        self.assertEqual(self.client.post(f"/api/projects/{p['id']}/assign",
                                          json={'account_id': a1, 'account_failover': 'yes'}).status_code, 400)
        with db(True) as c:
            c.execute("UPDATE projects SET status='queued' WHERE id=?", (p['id'],))
            work = claim(c)
        self.assertIsNotNone(work)
        self.assertEqual(work[3], a2)

        class FakeDriver:
            def generate_scene(self, *args):
                return 'sample.mp4'

        with patch('backend.app.core.scheduler.inspect_clip', return_value=('frame.png', None, '', True)):
            execute(*work, driver=FakeDriver)
        with db() as c:
            note = c.execute('SELECT note FROM scenes WHERE id=?', (work[1]['id'],)).fetchone()[0]
        self.assertIn('Sai tỉ lệ khung 320x180', note)
