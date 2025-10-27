def render_post_template(*, title: str, body: str, link: str | None = None) -> str:
    parts = []
    if title:
        parts.append(f"<b>{title}</b>")
    if body:
        parts.append(body.strip())
    if link:
        parts.append(f'\n<a href="{link}">Перейти по ссылке</a>')
    return "\n\n".join(parts).strip()
