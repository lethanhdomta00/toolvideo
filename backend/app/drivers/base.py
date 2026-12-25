from abc import ABC, abstractmethod


class Pause(Exception):
    def __init__(self, message, status='paused_action'):
        super().__init__(message)
        self.status = status
        self.screenshot = None


class BaseVideoDriver(ABC):
    @abstractmethod
    def check_session(self, page): ...

    @abstractmethod
    def open_for_manual_login(self, account, resume): ...

    @abstractmethod
    def generate_scene(self, account, prompt, refs, start, extend): ...
