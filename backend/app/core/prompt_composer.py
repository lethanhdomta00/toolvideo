from itertools import zip_longest

def compose(project, scene, previous):
    style = project['style']
    wanted = {n.strip().casefold() for n in scene['characters'] if isinstance(n, str)}
    cast = [c for c in project['characters'] if c['name'].strip().casefold() in wanted]
    refs = [path for group in zip_longest(*(c["refs"] for c in cast)) for path in group if path]
    lines = [f"{project['aspect']} • {scene['duration']}s", style['visual'], style['palette'], style['motion']]
    for c in cast:
        lines.append(f"Lock {c['name']}: {c['visual']} / {c['wardrobe']} / {c['voice']}")
    if previous:
        lines.append(f"Continue from attached last frame. Match lighting, pose and motion. "
                     f"Previous: {previous['location']} {previous['time']}, {previous['action']} "
                     f"({previous['emotion_end']}).")
    lines.extend([scene['location'], scene['time'], scene['camera'],
                  f"{scene['emotion_start']} → {scene['emotion_end']}", scene['action']])
    voice=project.get('voice',{})
    mode=voice.get('mode','original')
    if mode in ('local','file'):
        lines.append('Ambient sound only. No speech, narration, singing, subtitles or background music.')
    if mode=='muse':
        languages={'vi':'Vietnamese','vi-vn-x-south':'Southern Vietnamese',
                   'vi-vn-x-central':'Central Vietnamese','en-us':'American English'}
        language=languages.get(voice.get('language'), 'Vietnamese')
        lines.append(f"Spoken audio in {language}, consistent {voice['gender']} voice, tone {voice['tone']}. "
                     "Speak only the provided dialogue. No subtitles. If absent, use ambience only.")
    if scene['dialogue'] and mode in ('original','muse'):
        lines.append('Dialogue: ' + scene['dialogue'])
    lines.append(style['forbidden'])
    return '\n'.join(filter(None, lines)), refs


