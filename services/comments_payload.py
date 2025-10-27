# services/comments_payload.py
import json

def extract_comment_payload(m) -> tuple[str, str|None, str|None, str|None]:
    """
    Возвращает: (content_type, text, file_id, extra_json)
    """
    text = (getattr(m, "text", None) or getattr(m, "caption", None) or None)
    extra = {}

    if getattr(m, "photo", None):
        # берем самую большую
        ph = m.photo[-1]
        return "photo", text, ph.file_id, json.dumps({
            "sizes": [{"w": s.width, "h": s.height, "id": s.file_id} for s in m.photo]
        }, ensure_ascii=False)

    if getattr(m, "voice", None):
        v = m.voice
        return "voice", text, v.file_id, json.dumps({"duration": v.duration, "mime": v.mime_type}, ensure_ascii=False)

    if getattr(m, "audio", None):
        a = m.audio
        return "audio", text, a.file_id, json.dumps({"duration": a.duration, "mime": a.mime_type, "title": a.title, "performer": a.performer}, ensure_ascii=False)

    if getattr(m, "video", None):
        v = m.video
        return "video", text, v.file_id, json.dumps({"duration": v.duration, "w": v.width, "h": v.height, "mime": v.mime_type}, ensure_ascii=False)

    if getattr(m, "video_note", None):
        v = m.video_note
        return "video_note", text, v.file_id, json.dumps({"duration": v.duration, "length": v.length}, ensure_ascii=False)

    if getattr(m, "document", None):
        d = m.document
        return "document", text, d.file_id, json.dumps({"mime": d.mime_type, "name": d.file_name}, ensure_ascii=False)

    if getattr(m, "sticker", None):
        s = m.sticker
        return "sticker", text, s.file_id, json.dumps({"emoji": s.emoji, "set_name": s.set_name, "is_animated": s.is_animated}, ensure_ascii=False)

    # по умолчанию — текст
    return "text", text, None, None
