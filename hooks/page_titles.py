from __future__ import annotations

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.plugins import event_priority
from mkdocs.structure.files import Files
from mkdocs.structure.pages import Page


@event_priority(50)
def on_page_markdown(markdown: str, *, page: Page, config: MkDocsConfig, files: Files) -> str:
    """
    Automatically injects pagination trigger, H1 title heading, and subtitle
    from frontmatter unless explicitly suppressed with `hide_title: true`.
    """
    # Do not process raw snippet components
    if page.file.src_path.startswith("snippets/"):
        return markdown

    header_parts: list[str] = []

    # 1. Automatic pagination injection from frontmatter
    if page.meta.get("pagination") is True and 'data-pagination="true"' not in markdown:
        header_parts.append('<div data-pagination="true" style="display:none"></div>\n')

    # 2. Inject title heading and subtitle unless explicitly suppressed
    if not page.meta.get("hide_title") and page.meta.get("title"):
        title = str(page.meta["title"])
        slug = page.meta.get("slug")
        slug_attr = f" {{: #{slug} }}" if slug else ""
        header_parts.append(f"# {title}{slug_attr}\n")

        desc = page.meta.get("description")
        if desc:
            header_parts.append(f'<div class="subtitle">{desc}</div>\n')

    if header_parts:
        return "\n".join(header_parts) + "\n" + markdown

    return markdown
