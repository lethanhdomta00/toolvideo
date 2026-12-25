from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator
from .config import ASSETS


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, str_max_length=12000, allow_inf_nan=False)


class Voice(Input):
    mode: Literal['original','muse','local','file']='original'
    language: Literal['vi','vi-vn-x-south','vi-vn-x-central','en-us']='vi'
    gender: Literal['female','male']='female'
    speed: int=Field(165,ge=100,le=250)
    tone: str=Field('ấm áp',max_length=100)
    bed: int=Field(20,ge=0,le=100)
    file: str=''


class Preview(Input):
    text: str=Field(min_length=1,max_length=600)
    voice: Voice


class Style(Input):
    preset: str=''
    visual: str = 'Cinematic film, 35mm'
    palette: str = ''
    motion: str = ''
    forbidden: str = 'No face drift or wardrobe changes'


class Character(Input):
    name: str = Field(min_length=1,max_length=80)
    visual: str=''
    wardrobe: str=''
    voice: str=''
    refs: list[str] = Field(default_factory=list,max_length=8)


class Scene(Input):
    chapter: int = Field(1,ge=1,le=999)
    title: str=''
    location: str=''
    time: str=''
    characters: list[str]=[]
    emotion_start: str='neutral'
    emotion_end: str='neutral'
    camera: str=''
    action: str=Field(min_length=1)
    dialogue: str=''
    transition: Literal['cut','dissolve','fade']='cut'
    bridge: Literal['none','J','L']='none'
    duration: int=Field(5,ge=1,le=60)
    extend: bool=False


class Timing(Input):
    voice: Voice=Voice()
    target_seconds: int | None=Field(None,ge=15,le=600)
    clip_seconds: int=Field(5,ge=1,le=60)


class Plan(Timing):
    premise: str=Field(min_length=1)
    names: list[str]=[]
    duration: int=Field(5,ge=1,le=60)


class Project(Timing):
    account_id: int | None=Field(None,gt=0)
    account_failover: bool=False
    title: str=Field(min_length=1,max_length=140)
    premise: str=''
    style: Style=Style()
    bgm: str=''
    aspect: Literal['16:9','9:16','1:1']='16:9'
    characters: list[Character]=Field(default_factory=list,max_length=20)
    scenes: list[Scene]=Field(min_length=1,max_length=600)

    @model_validator(mode='after')
    def validate_project(self):
        import re
        names = {ch.name for ch in self.characters}
        if len(names)!=len(self.characters):
            raise ValueError('Tên nhân vật bị trùng')
        last=0
        for s in self.scenes:
            if s.chapter<last or set(s.characters)-names:
                raise ValueError('Kiểm tra thứ tự chương và tên nhân vật')
            last=s.chapter
        def check(file,extensions):
            if not re.fullmatch(r'[0-9a-f]{32}\.('+extensions+')',file) or not (ASSETS/file).is_file():
                raise ValueError('Tệp tham chiếu không hợp lệ')
        if self.voice.mode=='file':
            check(self.voice.file,'mp3|wav|m4a|aac|ogg')
        if self.voice.mode=='local':
            if not any(s.dialogue for s in self.scenes):
                raise ValueError('Nhập lời đọc cho ít nhất một cảnh trước khi lồng tiếng.')
            if any(len(s.dialogue)>600 for s in self.scenes):
                raise ValueError('Lời đọc mỗi cảnh tối đa 600 ký tự.')
        if self.bgm:
            check(self.bgm,'mp3|wav|m4a|aac|ogg')
        for ch in self.characters:
            for ref in ch.refs:
                check(ref,'png|jpeg|jpg|webp')
        return self
