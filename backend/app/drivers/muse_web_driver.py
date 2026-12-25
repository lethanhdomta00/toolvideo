import json
import os
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from playwright.sync_api import sync_playwright, Error
from .base import BaseVideoDriver, Pause
from ..config import PROFILES, ASSETS, FRAMES, RAW


def muse_url(url):
    parts = urlsplit(url)
    return parts.scheme == 'https' and (parts.hostname == 'muse.ai' or (parts.hostname or '').endswith('.muse.ai'))


class MuseDriver(BaseVideoDriver):
    before_submit = None
    after_download = None
    on_thread_url = None
    on_warning = None

    def __init__(self):
        self.sel = json.loads(Path(__file__).with_name('selectors.json').read_text())

    @contextmanager
    def browser(self, account, target_url=None):
        profile = PROFILES / str(account)
        config = profile / 'studio-url.txt'
        url = target_url if target_url and muse_url(target_url) else (config.read_text() if config.exists() else self.sel['url'])
        if not muse_url(url):
            raise Pause('URL phải thuộc muse.ai')
        with sync_playwright() as pw:
            ctx = pw.chromium.launch_persistent_context(str(profile),channel=os.getenv('MUSE_CHANNEL','chrome'),
                                                        headless=False,accept_downloads=True,slow_mo=120)
            try:
                page = ctx.pages[0] if ctx.pages else ctx.new_page()
                page.set_default_timeout(12000)
                page.goto(url,wait_until='domcontentloaded',timeout=60000)
                yield ctx,page,config
            finally:
                ctx.close()

    def check_session(self, page):
        if not muse_url(page.url):
            raise Pause('Cần đăng nhập lại Muse','need_login')
        for key,msg,status in [
            ('captcha_marker','Cần xác minh','paused_action'),
            ('quota_marker','Hết hạn mức','paused_action'),
            ('rate_marker','Giới hạn tần suất','cooldown'),
            ('login_marker','Cần đăng nhập','need_login')]:
            try:
                found = page.locator(self.sel[key]).count()
            except Error as exc:
                if page.is_closed():
                    raise Pause('Cửa sổ đã đóng', 'need_login') from exc
                raise Pause(f'Không kiểm tra được {key} trên trang Muse. Kiểm tra selectors.json') from exc
            if found:
                raise Pause(msg,status)

    def chat_visible(self, page):
        return (page.locator(self.sel['chat_marker']).count() > 0
                and page.locator(self.sel['chat_input']).count() == 1)

    def probe_selectors(self, account):
        with self.browser(account) as (_, page, config):
            url = page.url
            mode_file = config.with_name('studio-mode.txt')
            mode = mode_file.read_text().strip() if mode_file.exists() else ''
            warnings = []
            matched = {}
            missing = []
            optional_missing = []
            if not muse_url(url):
                warnings.append('Trang hiện tại không phải muse.ai (có thể đã chuyển hướng đăng nhập).')
                return dict(ok=False, url=url, mode=mode or 'unknown', matched=matched, missing=missing,
                            optional_missing=optional_missing, warnings=warnings)
            try:
                page.wait_for_timeout(800)
            except Error:
                pass
            counts = {}
            def count(key):
                if key in counts:
                    return counts[key]
                try:
                    found = page.locator(self.sel[key]).count()
                except Error as exc:
                    warnings.append(f'Selector {key} lỗi ({type(exc).__name__}).')
                    found = None
                counts[key] = found
                return found
            if not mode:
                if (count('chat_marker') or 0) > 0:
                    mode = 'chat'
                elif (count('prompt_input') or 0) > 0:
                    mode = 'video'
                else:
                    mode = 'unknown'
            for key, label in [
                ('captcha_marker', 'Phát hiện xác minh CAPTCHA'),
                ('quota_marker', 'Phát hiện cảnh báo hết hạn mức'),
                ('rate_marker', 'Phát hiện giới hạn tần suất'),
                ('login_marker', 'Chưa đăng nhập Muse'),
            ]:
                if count(key):
                    warnings.append(label)
            if mode == 'chat':
                required = ('chat_marker', 'chat_input', 'upload_ref_btn')
                optional = ('chat_send', 'chat_preview', 'more_btn', 'download_item', 'video_element', 'download_btn')
            elif mode == 'video':
                required = ('prompt_input', 'submit_btn', 'upload_ref_btn')
                optional = ('start_frame', 'extend_btn', 'progress_indicator', 'video_element', 'download_btn')
            else:
                required = ('chat_marker', 'chat_input', 'prompt_input', 'submit_btn')
                optional = ('upload_ref_btn', 'chat_send', 'video_element', 'download_btn')
            for key in required:
                found = count(key)
                if found and found > 0:
                    matched[key] = found
                else:
                    missing.append(key)
            for key in optional:
                found = count(key)
                if found and found > 0:
                    matched[key] = found
                else:
                    optional_missing.append(key)
            return dict(ok=not missing and not warnings, url=url, mode=mode, matched=matched,
                        missing=missing, optional_missing=optional_missing, warnings=warnings)

    def open_for_manual_login(self, account, resume):
        with self.browser(account) as (ctx,page,config):
            while not resume.wait(.4):
                if not ctx.pages:
                    raise Pause('Cửa sổ đã đóng','need_login')
                ctx.pages[-1].wait_for_timeout(100)
            for _ in range(12):
                for tab in reversed(ctx.pages):
                    if not muse_url(tab.url):
                        continue
                    self.check_session(tab)
                    video = (tab.locator(self.sel['prompt_input']).count()==1
                             and tab.locator(self.sel['submit_btn']).count()==1)
                    if video or self.chat_visible(tab):
                        config.write_text(tab.url)
                        config.with_name('studio-mode.txt').write_text('video' if video else 'chat')
                        return 'ready' if video else 'chat_connected'
                if not ctx.pages:
                    raise Pause('Cửa sổ đã đóng','need_login')
                ctx.pages[-1].wait_for_timeout(400)
            raise Pause('Chưa thấy khung chat Muse hoặc trang tạo video. Mở tab Muse có ô Message và thử lại.')

    def send_chat(self,page,editor):
        send = page.locator(self.sel['chat_send'])
        count = send.count()
        if count>1:
            raise Pause('Có nhiều nút gửi trong Muse Chat')
        if self.before_submit:
            self.before_submit()
        if count==1:
            send.click()
        else:
            editor.press('Enter')

    def ask_story(self,page,messages):
        token = uuid4().hex[:12]
        for _ in range(30):
            self.check_session(page)
            if self.chat_visible(page):
                break
            page.wait_for_timeout(500)
        else:
            raise Pause('Chưa thấy ô Message trong Muse Chat')
        editor = page.locator(self.sel['chat_input'])
        if editor.evaluate("el => (el.value || el.innerText || '').trim().length"):
            raise Pause('Ô Message đang có bản nháp. Hãy lưu bản nháp trước khi viết kịch bản.')
        brief = '\n'.join(m['content'] for m in messages)
        editor.fill(f"TEXT ONLY. Do not generate media or use other tools. {brief}\n"
                    f"Return one JSON code block with an extra top-level field request_id equal to {token}.")
        self.check_session(page)
        self.send_chat(page,editor)
        reply = page.locator(self.sel['story_reply']).filter(has_text=token)
        for _ in range(120):
            page.wait_for_timeout(1500)
            self.check_session(page)
            if reply.count()!=1:
                continue
            try:
                data = json.loads(reply.inner_text().strip())
            except json.JSONDecodeError:
                continue
            if isinstance(data,dict) and data.get('request_id')==token and 'scenes' in data:
                return data
        raise Pause('Chưa nhận được JSON kịch bản sau 3 phút. Kiểm tra phản hồi trong Muse Chat.')

    def downloaded(self,name):
        with (RAW/name).open('rb') as file:
            if file.read(8)[4:]!=b'ftyp':
                raise Pause('Tệp nhận được không phải MP4. Chọn lại đúng video trong lịch sử Muse.')
        if self.after_download:
            self.after_download(name)
        return name

    def receive_download(self, account, thread_url=None):
        """Receive a user-selected clip without submitting another prompt."""
        with self.browser(account, target_url=thread_url) as (ctx, page, config):
            download = page.wait_for_event('download', timeout=300000)
            if not muse_url(download.page.url) or not download.suggested_filename.lower().endswith('.mp4'):
                raise Pause('Hãy chọn đúng tệp MP4 trên Muse.')
            name = uuid4().hex+'.mp4'
            download.save_as(RAW/name)
            return self.downloaded(name)

    def generate_scene(self, account, prompt, refs, start, extend):
        with self.browser(account) as (_,page,config):
            try:
                mode = config.with_name('studio-mode.txt')
                chat = mode.exists() and mode.read_text() == 'chat'
                name=self.generate(page,prompt,refs,start,extend,chat=chat)
                return self.downloaded(name)
            except Pause as exc:
                if not getattr(exc, 'screenshot', None) and not page.is_closed() and muse_url(page.url):
                    name = uuid4().hex+'.png'
                    try:
                        page.screenshot(path=FRAMES/name,timeout=3000)
                        exc.screenshot = name
                    except Error:
                        pass
                raise
            except Error as exc:
                if page.is_closed() or 'Target closed' in str(exc) or 'has been closed' in str(exc):
                    raise Pause('Tab hoặc cửa sổ Muse đã bị đóng trong lúc xử lý. Kiểm tra lịch sử Muse trước khi chạy lại.', 'paused_action') from exc
                raise

    def previews(self, page):
        return page.locator(self.sel['chat_preview']).evaluate_all("""items => items.map(el => {
            const {width, height} = el.getBoundingClientRect()
            if (width < 120 || height < 100) return null
            return el.poster || el.currentSrc || el.src || getComputedStyle(el).backgroundImage
        })""")

    def open_preview(self, page, previous):
        candidates = [(i,src) for i,src in enumerate(self.previews(page))
                      if src and src != 'none' and src not in previous]
        if len(candidates) != 1:
            return False
        index,src = candidates[0]
        item = page.locator(self.sel['chat_preview']).nth(index)
        if not item.evaluate("""(el,src) => (el.poster || el.currentSrc || el.src ||
            getComputedStyle(el).backgroundImage) === src""",src):
            return False
        if self.menu_download(page,item):
            return 'download'
        if item.evaluate("""(el,selector) => getComputedStyle(el).cursor === 'pointer'
                && !el.closest(selector)""",self.sel['other_controls']):
            item.click(timeout=3000)
            return True
        return False

    def menu_download(self,page,item):
        try:
            item.hover(timeout=3000)
            media = item.element_handle()
        except Error:
            return False
        container = item
        for _ in range(5):
            container = container.locator(self.sel['media_parent'])
            if container.locator(self.sel['video_element']).count() > 1:
                break
            buttons = container.locator(self.sel['more_btn'])
            if buttons.count() != 1:
                continue
            if not buttons.evaluate("""(button,media) => {
                const a=button.getBoundingClientRect(), b=media.getBoundingClientRect()
                return a.left >= b.left-20 && a.right <= b.right+180 &&
                       a.top >= b.top-20 && a.bottom <= b.bottom+60
            }""",media):
                continue
            entry = page.locator(self.sel['download_item'])
            if entry.count():
                return False
            buttons.click(timeout=3000)
            try:
                entry.wait_for(state='visible',timeout=2000)
            except Error:
                page.keyboard.press('Escape')
                return False
            return True
        return False

    def save_blob(self, page, src, name):
        if not src.startswith('blob:' + urlsplit(page.url).scheme + '://' + urlsplit(page.url).netloc + '/'):
            raise Pause('Nguồn video khác trang Muse. Mở trình phát để tải clip.')
        with page.expect_download(timeout=30000) as event:
            page.evaluate("""src => {
                const link = document.createElement('a')
                link.href = src
                link.download = 'clip.mp4'
                link.click()
            }""",src)
        event.value.save_as(RAW/name)

    def fill_editor(self, page, editor, text):
        try:
            editable = editor.evaluate(
                "el => Boolean(el && el.isContentEditable && el.tagName !== 'TEXTAREA' && el.tagName !== 'INPUT')"
            )
        except Error:
            editable = False
        if editable is True:
            editor.click()
            page.keyboard.press('Control+a')
            page.keyboard.press('Backspace')
            page.keyboard.insert_text(text)
            try:
                filled = editor.evaluate("el => (el.innerText || el.textContent || '').trim().length")
            except Error:
                filled = 1
            if not filled:
                editor.fill(text)
            return
        editor.fill(text)

    def resolve_upload(self, page, upload):
        if upload.count() == 1:
            return upload
        image_only = page.locator('input[type=file][accept*=image]')
        if image_only.count() == 1:
            return image_only
        raise Pause('Kiểm tra selector upload_ref_btn')

    def capture_thread_url(self, page, start_url, saved_url):
        url = page.url
        if (self.on_thread_url and muse_url(url) and url != start_url and url != saved_url
                and not url.rstrip('/').endswith('/thread/new')):
            self.on_thread_url(url)
            return url
        return saved_url

    def generate(self,page,prompt,refs,start,extend,chat=False):
        def loc(key):
            return page.locator(self.sel[key])
        def sources():
            return loc('video_element').evaluate_all('vs=>vs.map(v=>v.currentSrc||v.src).filter(Boolean)')
        for _ in range(30):
            self.check_session(page)
            if (self.chat_visible(page) if chat else loc('prompt_input').count()==1):
                break
            page.wait_for_timeout(500)
        else:
            raise Pause('Không thấy ô prompt duy nhất')
        images = [ASSETS/r for r in refs]
        if start:
            first = loc('start_frame')
            if first.count()==1:
                first.set_input_files(FRAMES/start)
            else:
                images.insert(0,FRAMES/start)
        if images:
            upload = self.resolve_upload(page, loc('upload_ref_btn'))
            if upload.get_attribute('multiple') is not None:
                upload.set_input_files(images)
            else:
                upload.set_input_files(images[0])
                if len(images) > 1 and self.on_warning:
                    self.on_warning(f'Ô upload không hỗ trợ nhiều ảnh; đã gửi {images[0].name} và bỏ qua {len(images)-1} ảnh còn lại.')
        if chat:
            prompt = 'Generate one video clip following this brief. Return the finished MP4 as a downloadable video attachment.\n' + prompt
        editor = loc('chat_input' if chat else 'prompt_input')
        self.fill_editor(page, editor, prompt)
        page.wait_for_timeout(1500 if images else 800)
        if images:
            for _ in range(5):
                try:
                    busy = loc('progress_indicator').count()
                except Error:
                    break
                if not isinstance(busy, int) or busy == 0:
                    break
                page.wait_for_timeout(1000)
        self.check_session(page)
        start_url = page.url
        saved_url = None
        before = set(sources())
        previews = set(self.previews(page)) if chat else set()
        opened = False
        last_preview_try = 0.0
        dom_errors = 0
        download = loc('download_btn')
        existing = download.count()
        key = 'extend_btn' if extend and start and loc('extend_btn').count()==1 else 'submit_btn'
        if chat:
            self.send_chat(page,editor)
        else:
            if loc(key).count()!=1:
                raise Pause('Không xác định được nút tạo video')
            if self.before_submit:
                self.before_submit()
            loc(key).click()
        submitted = time.monotonic()
        deadline = submitted+900
        while time.monotonic()<deadline:
            try:
                page.wait_for_timeout(2000)
                self.check_session(page)
                if chat:
                    saved_url = self.capture_thread_url(page, start_url, saved_url)
                fresh = set(sources())-before
                if not fresh and not chat and loc('progress_indicator').count():
                    dom_errors = 0
                    continue
                name = uuid4().hex+'.mp4'
                dl_count = download.count()
                if (dl_count > existing) or (dl_count == 1 and not chat and len(fresh) == 1):
                    target = download.nth(dl_count - 1) if dl_count > 1 else download
                    with page.expect_download(timeout=30000) as event:
                        target.click()
                    event.value.save_as(RAW/name)
                    return name
                if len(fresh)==1:
                    src = fresh.pop()
                    if src.startswith('blob:'):
                        self.save_blob(page,src,name)
                        return name
                    if src.startswith('https://'):
                        response = page.request.get(src,timeout=120000)
                        content_type = response.headers.get('content-type','').split(';',1)[0].strip().lower()
                        if response.ok and content_type in ('video/mp4','application/octet-stream'):
                            (RAW/name).write_bytes(response.body())
                            return name
                        raise Pause('Link video không trả về MP4')
                elif chat and not fresh and not opened and time.monotonic()-submitted >= 5 and time.monotonic()-last_preview_try >= 10:
                    last_preview_try = time.monotonic()
                    opened = self.open_preview(page,previews)
                    if opened == 'download':
                        with page.expect_download(timeout=30000) as event:
                            loc('download_item').click()
                        event.value.save_as(RAW/name)
                        return name
                dom_errors = 0
            except Error as exc:
                if page.is_closed() or 'Target closed' in str(exc) or 'has been closed' in str(exc):
                    raise
                dom_errors += 1
                if dom_errors >= 5:
                    raise Pause('Trang Muse lỗi DOM liên tiếp. Kiểm tra selector và lịch sử Muse.', 'paused_action') from exc
                continue
        raise Pause('Hết thời gian chờ, kiểm tra kết quả trên Muse')
