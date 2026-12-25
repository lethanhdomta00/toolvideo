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
