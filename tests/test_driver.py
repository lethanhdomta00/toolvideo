import unittest
from unittest.mock import MagicMock


class Driver(unittest.TestCase):
    def test_markers(self):
        from backend.app.drivers.muse_web_driver import MuseDriver,Pause,muse_url
        driver=MuseDriver()
        page=MagicMock(url='https://muse.ai/')
        for key,status in [('quota_marker','paused_action'),('captcha_marker','paused_action'),
                           ('login_marker','need_login'),('rate_marker','cooldown')]:
            page.locator.side_effect=lambda selector: MagicMock(count=lambda:int(selector==driver.sel[key]))
            with self.assertRaises(Pause) as issue:
                driver.generate(page,'scene',[],None,False)
            self.assertEqual(issue.exception.status,status)
        self.assertFalse(muse_url('https://muse.ai.example.org'))
        self.assertTrue(muse_url('https://app.muse.ai/'))

    def test_chain_upload(self):
        from backend.app.drivers.muse_web_driver import MuseDriver
        from backend.app.config import ASSETS,FRAMES
        driver=MuseDriver()
        page=MagicMock(url='https://muse.ai/')
        fields={key: MagicMock() for key in driver.sel}
        for key,field in fields.items():
            field.count.return_value=int(key in ['prompt_input','upload_ref_btn','submit_btn'])
        page.locator.side_effect=lambda selector: next(fields[k] for k,v in driver.sel.items() if v==selector)
        fields['video_element'].evaluate_all.side_effect=[['old'],['old','new']]
        fields['download_btn'].count.side_effect=[0,1]
        driver.generate(page,'scene',['ref.png'],'frame.png',False)
        fields['upload_ref_btn'].set_input_files.assert_called_once_with([FRAMES/'frame.png',ASSETS/'ref.png'])
        fields['submit_btn'].click.assert_called_once()
        fields['download_btn'].click.assert_called_once()

    def test_chat_login_without_generate(self):
        from backend.app.drivers.muse_web_driver import MuseDriver
        driver=MuseDriver()
        tab=MagicMock(url='https://muse.ai/')
        fields={key:MagicMock() for key in driver.sel}
        for key,field in fields.items():
            field.count.return_value=int(key in ('chat_marker','chat_input','prompt_input'))
        tab.locator.side_effect=lambda selector: next(fields[k] for k,v in driver.sel.items() if v==selector)
        browser=MagicMock()
        config=MagicMock()
        browser.return_value.__enter__.return_value=(MagicMock(pages=[tab]),tab,config)
        driver.browser=browser
        self.assertEqual(driver.open_for_manual_login(1,MagicMock()),'chat_connected')
        fields['chat_input'].fill.assert_not_called()
        fields['chat_input'].press.assert_not_called()
        fields['download_btn'].count.side_effect=[0,1]
        fields['video_element'].evaluate_all.return_value=[]
        driver.generate(tab,'scene',[],None,False,chat=True)
        fields['chat_input'].press.assert_called_once_with('Enter')
        fields['submit_btn'].click.assert_not_called()
        fields['submit_btn'].count.return_value=1
        self.assertEqual(driver.open_for_manual_login(1,MagicMock()),'ready')

    def test_session_selectors(self):
        from backend.app.drivers.muse_web_driver import MuseDriver, Pause, Error
        driver = MuseDriver()
        self.assertIn('iframe[src*="challenges.cloudflare"]', driver.sel['captcha_marker'])
        page = MagicMock(url='https://muse.ai/')
        page.is_closed.return_value = False
        page.locator.return_value.count.side_effect = Error('Locator.count: invalid CSS')
        with self.assertRaisesRegex(Pause, 'captcha_marker'):
            driver.check_session(page)

    def test_chat_preview_and_blob(self):
        from backend.app.drivers.muse_web_driver import MuseDriver,Pause
        from backend.app.config import RAW
        driver=MuseDriver()
        page=MagicMock(url='https://muse.ai/')
        preview=page.locator.return_value
        preview.evaluate_all.side_effect=[['old','clip','other'], ['old','clip']]
        self.assertFalse(driver.open_preview(page,{'old'}))
        preview.nth.return_value.click.assert_not_called()
        item=preview.nth.return_value
        container=MagicMock()
        item.locator.return_value=container
        container.locator.return_value.count.return_value=0
        container.locator.side_effect=lambda key: container if key==driver.sel['media_parent'] else container.locator.return_value
        self.assertTrue(driver.open_preview(page,{'old'}))
        item.click.assert_called_once()
        preview.nth.assert_called_once_with(1)
        with self.assertRaises(Pause):
            driver.save_blob(page,'blob:https://other.example/uuid','test.mp4')
        page.expect_download.assert_not_called()
        driver.save_blob(page,'blob:https://muse.ai/uuid','test.mp4')
        event=page.expect_download.return_value.__enter__.return_value
        event.value.save_as.assert_called_once_with(RAW/'test.mp4')

    def test_more_menu(self):
        from backend.app.drivers.muse_web_driver import MuseDriver
        driver=MuseDriver()
        page,item=MagicMock(),MagicMock()
        parent=item.locator.return_value
        buttons=MagicMock()
        buttons.count.return_value=1
        video=MagicMock()
        video.count.return_value=1
        parent.locator.side_effect=lambda key: buttons if key==driver.sel['more_btn'] else video
        page.locator.return_value.count.return_value=0
        self.assertTrue(driver.menu_download(page,item))
        buttons.click.assert_called_once()
        page.locator.return_value.wait_for.assert_called_once()

    def test_story_reply(self):
        from backend.app.drivers.muse_web_driver import MuseDriver
        from unittest.mock import patch
        driver=MuseDriver()
        page=MagicMock(url='https://muse.ai/')
        fields={key:MagicMock() for key in driver.sel}
        for key,field in fields.items():
            field.count.return_value=int(key in ('chat_marker','chat_input'))
        page.locator.side_effect=lambda selector: next(fields[k] for k,v in driver.sel.items() if v==selector)
        fields['chat_input'].evaluate.return_value=0
        reply=fields['story_reply'].filter.return_value
        reply.count.return_value=1
        reply.inner_text.side_effect=['{"request_id":"old","scenes":[]}', '{"request_id":"test","scenes":[{"action":"A"}]}']
        with patch('backend.app.drivers.muse_web_driver.uuid4') as nonce:
            nonce.return_value.hex='test'
            result=driver.ask_story(page,[{'content':'My story'}])
        self.assertEqual(result['scenes'][0]['action'],'A')
        fields['chat_input'].press.assert_called_once_with('Enter')

    def test_chat_multiple_downloads_and_closed_tab(self):
        from backend.app.drivers.muse_web_driver import MuseDriver, Pause, Error
        driver = MuseDriver()
        page = MagicMock(url='https://muse.ai/')
        fields = {key: MagicMock() for key in driver.sel}
        for key, field in fields.items():
            field.count.return_value = int(key in ('chat_marker', 'chat_input'))
        page.locator.side_effect = lambda selector: next(fields[k] for k, v in driver.sel.items() if v == selector)
        fields['download_btn'].count.side_effect = [1, 2]
        fields['video_element'].evaluate_all.return_value = []
        driver.generate(page, 'scene', [], None, False, chat=True)
        fields['download_btn'].nth.assert_called_once_with(1)
        fields['download_btn'].nth.return_value.click.assert_called_once()
        # Closed tab error becomes Pause instead of raw Playwright crash
        browser = MagicMock()
        config = MagicMock()
        page.is_closed.return_value = True
        browser.return_value.__enter__.return_value = (MagicMock(pages=[page]), page, config)
        driver.browser = browser
        driver.generate = MagicMock(side_effect=Error('TargetClosedError: Target page, context or browser has been closed'))
        with self.assertRaises(Pause) as ctx:
            driver.generate_scene(1, 'scene', [], None, False)
        self.assertEqual(ctx.exception.status, 'paused_action')

    def test_contenteditable_upload_and_thread_url(self):
        from backend.app.drivers.muse_web_driver import MuseDriver
        driver = MuseDriver()
        page = MagicMock(url='https://muse.ai/thread/new')
        # contenteditable uses keyboard insert_text
        editor = MagicMock()
        editor.evaluate.side_effect = [True, 10]
        driver.fill_editor(page, editor, 'line1\nline2')
        editor.click.assert_called_once()
        page.keyboard.insert_text.assert_called_once_with('line1\nline2')
        editor.fill.assert_not_called()
        # multiple file inputs fall back to accept*=image
        multi = MagicMock()
        multi.count.return_value = 2
        img_only = MagicMock()
        img_only.count.return_value = 1
        page.locator.return_value = img_only
        self.assertIs(driver.resolve_upload(page, multi), img_only)
        # capture_thread_url triggers callback once URL leaves /thread/new
        captured = []
        driver.on_thread_url = captured.append
        self.assertIsNone(driver.capture_thread_url(page, 'https://muse.ai/thread/new', None))
        page.url = 'https://muse.ai/thread/abc-123'
        self.assertEqual(driver.capture_thread_url(page, 'https://muse.ai/thread/new', None), 'https://muse.ai/thread/abc-123')
        self.assertEqual(driver.capture_thread_url(page, 'https://muse.ai/thread/new', 'https://muse.ai/thread/abc-123'), 'https://muse.ai/thread/abc-123')
        self.assertEqual(captured, ['https://muse.ai/thread/abc-123'])
        # receive_download forwards saved thread_url to browser()
        browser = MagicMock()
        page.wait_for_event.return_value = MagicMock(page=MagicMock(url='https://muse.ai/thread/abc-123'), suggested_filename='clip.mp4')
        browser.return_value.__enter__.return_value = (MagicMock(), page, MagicMock())
        driver.browser = browser
        driver.downloaded = lambda name: name
        driver.receive_download(1, 'https://muse.ai/thread/abc-123')
        browser.assert_called_once_with(1, target_url='https://muse.ai/thread/abc-123')

    def test_probe_selectors_chat_and_non_muse(self):
        from backend.app.drivers.muse_web_driver import MuseDriver
        from playwright.sync_api import Error
        driver = MuseDriver()
        # Non-muse redirect exits early without querying selectors
        non_muse = MagicMock(url='https://accounts.google.com/signin')
        cfg = MagicMock()
        cfg.with_name.return_value.exists.return_value = False
        browser = MagicMock()
        browser.return_value.__enter__.return_value = (MagicMock(), non_muse, cfg)
        driver.browser = browser
        report = driver.probe_selectors(1)
        self.assertFalse(report['ok'])
        self.assertTrue(report['warnings'])
        non_muse.locator.assert_not_called()

        # Chat mode: required present, optional absent, one broken selector warned
        chat_page = MagicMock(url='https://muse.ai/thread/new')
        cfg.with_name.return_value.exists.return_value = True
        cfg.with_name.return_value.read_text.return_value = 'chat'
        counts = {'chat_marker': 1, 'chat_input': 1, 'upload_ref_btn': 2, 'chat_send': 0}
        def locator(sel):
            key = next(k for k, v in driver.sel.items() if v == sel)
            if key == 'download_item':
                return MagicMock(count=MagicMock(side_effect=Error('bad selector')))
            return MagicMock(count=lambda: counts.get(key, 0))
        chat_page.locator.side_effect = locator
        browser.return_value.__enter__.return_value = (MagicMock(), chat_page, cfg)
        report = driver.probe_selectors(1)
        self.assertFalse(report['ok'])
        self.assertEqual(report['mode'], 'chat')
        self.assertEqual(report['matched'], {'chat_marker': 1, 'chat_input': 1, 'upload_ref_btn': 2})
        self.assertEqual(report['missing'], [])
        self.assertIn('chat_send', report['optional_missing'])
        self.assertTrue(any('download_item' in w for w in report['warnings']))

        # Missing required input + login marker flagged
        counts.update(chat_input=0, login_marker=1)
        chat_page.locator.side_effect = lambda sel: MagicMock(
            count=lambda: counts.get(next(k for k, v in driver.sel.items() if v == sel), 0))
        report = driver.probe_selectors(1)
        self.assertFalse(report['ok'])
        self.assertIn('chat_input', report['missing'])
        self.assertIn('Chưa đăng nhập Muse', report['warnings'])

    def test_upload_warning_content_type_and_dom_error_limit(self):
        from backend.app.drivers.muse_web_driver import MuseDriver
        from backend.app.drivers.base import Pause
        from backend.app.config import FRAMES, ASSETS, RAW
        from playwright.sync_api import Error
        from unittest.mock import patch
        import time

        driver = MuseDriver()
        warnings = []
        driver.on_warning = warnings.append
        upload = MagicMock()
        upload.count.return_value = 1
        upload.get_attribute.return_value = None
        start_input = MagicMock()
        start_input.count.return_value = 0
        progress = MagicMock()
        progress.count.return_value = 0
        download = MagicMock()
        download.count.return_value = 0
        prompt_input = MagicMock()
        prompt_input.count.return_value = 1
        submit_btn = MagicMock()
        submit_btn.count.return_value = 1
        video_el = MagicMock()
        video_el.evaluate_all.side_effect = [[], ['https://cdn.muse.ai/v.mp4']]
        fields = {
            'prompt_input': prompt_input, 'start_frame': start_input,
            'upload_ref_btn': upload, 'progress_indicator': progress,
            'video_element': video_el, 'download_btn': download, 'submit_btn': submit_btn,
        }
        page = MagicMock(url='https://muse.ai/')
        page.is_closed.return_value = False
        page.locator.side_effect = lambda sel: fields.get(
            next((k for k, v in driver.sel.items() if v == sel), ''), MagicMock(count=lambda: 0))
        page.request.get.return_value = MagicMock(
            ok=True, headers={'content-type': ' Video/MP4; charset=utf-8 '}, body=lambda: b'\x00\x00\x00\x18ftypmp42')
        driver.check_session = lambda p: None
        with patch.object(RAW.__class__, 'write_bytes', return_value=12):
            name = driver.generate(page, 'test', ['r1.png'], 's1.png', False, chat=False)
        self.assertTrue(name.endswith('.mp4'))
        upload.set_input_files.assert_called_once_with(FRAMES / 's1.png')
        self.assertTrue(any('bỏ qua 1 ảnh' in w for w in warnings))

        # 5 consecutive non-closed DOM errors abort instead of spinning for 900s
        video_el.evaluate_all.side_effect = [[]] + [Error('stale element')] * 6
        page.wait_for_timeout.reset_mock()
        with self.assertRaises(Pause) as ctx:
            driver.generate(page, 'test', [], None, False, chat=False)
        self.assertEqual(ctx.exception.status, 'paused_action')
        self.assertIn('DOM liên tiếp', str(ctx.exception))
        self.assertLessEqual(page.wait_for_timeout.call_count, 10)
