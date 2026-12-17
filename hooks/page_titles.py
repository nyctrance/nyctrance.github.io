from __future__ import annotations

import html as html_lib

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.plugins import event_priority
from mkdocs.structure.files import Files
from mkdocs.structure.nav import Navigation
from mkdocs.structure.pages import Page
from mkdocs.utils.templates import TemplateContext


@event_priority(-60)
def on_page_markdown(markdown: str, *, page: Page, config: MkDocsConfig, files: Files) -> str:
    """
    Validates optional `cards` frontmatter, disables card wrapping inside
    Material blog feed excerpts (where `<article class="md-post--excerpt">` is
    already the card), and injects H1/subtitle for non-post pages.
    """
    cards_opt = page.meta.get("cards")
    if cards_opt is not None and not isinstance(cards_opt, bool):
        raise TypeError(
            f"Frontmatter 'cards' in {page.file.src_path} must be a bool, "
            f"got {type(cards_opt).__name__}: {cards_opt!r}"
        )

    excerpt = getattr(page, "excerpt", None)
    if excerpt is not None and "heading_cards" in excerpt.md.treeprocessors:
        excerpt.md.treeprocessors.deregister("heading_cards")

    is_blog_post = page.__class__.__name__ == "Post"
    if is_blog_post:
        if cards_opt is not None and "<h1" not in markdown:
            card_cls = "cards" if cards_opt else "no-cards"
            fallback_title = str(page.meta.get("title", "Post"))
            return f'<h1 class="visually-hidden {card_cls}">{fallback_title}</h1>\n\n' + markdown
        return markdown

    header_parts: list[str] = []

    if page.meta.get("pagination") is True and 'data-pagination="true"' not in markdown:
        header_parts.append('<div data-pagination="true" style="display:none"></div>\n')

    if not page.meta.get("hide_title") and page.meta.get("title"):
        title = str(page.meta["title"])
        attr_tokens: list[str] = []
        slug = page.meta.get("slug")
        if slug:
            attr_tokens.append(f"#{slug}")
        if cards_opt is True:
            attr_tokens.append(".cards")
        elif cards_opt is False:
            attr_tokens.append(".no-cards")
        attr_suffix = f" {{: {' '.join(attr_tokens)} }}" if attr_tokens else ""
        header_parts.append(f"# {title}{attr_suffix}\n")

        desc = page.meta.get("description")
        if desc:
            header_parts.append(f'<div class="subtitle">{desc}</div>\n')
    elif cards_opt is not None and "<h1" not in markdown:
        card_cls = "cards" if cards_opt else "no-cards"
        fallback_title = str(page.meta.get("title", "Page"))
        header_parts.append(f'<h1 class="visually-hidden {card_cls}">{fallback_title}</h1>\n')

    if header_parts:
        return "\n".join(header_parts) + "\n" + markdown

    return markdown


def on_page_content(html: str, *, page: Page, config: MkDocsConfig, files: Files) -> str:
    """
    Prepends H1/subtitle/pagination metadata for blog posts (keeping `post.markdown`
    clean for Material's excerpt slicer) and injects the collapsible inline TOC
    for tablet/mobile viewports (< 960px).
    """
    is_blog_post = page.__class__.__name__ == "Post"
    if is_blog_post:
        post_header: list[str] = []
        if page.meta.get("pagination") is True and 'data-pagination="true"' not in html:
            post_header.append('<div data-pagination="true" style="display:none"></div>')
        if not page.meta.get("hide_title"):
            raw_title = str(page.meta.get("title") or page.title or "")
            if raw_title:
                slug = page.meta.get("slug")
                id_attr = f' id="{html_lib.escape(str(slug), quote=True)}"' if slug else ""
                # Remove visually-hidden card-toggle h1 if one was injected
                html = html.replace(f'<h1 class="visually-hidden">{html_lib.escape(raw_title)}</h1>', "", 1)
                post_header.append(f"<h1{id_attr}>{html_lib.escape(raw_title)}</h1>")
            desc = page.meta.get("description")
            if desc:
                post_header.append(f'<div class="subtitle">{html_lib.escape(str(desc))}</div>')
        if post_header:
            html = "\n".join(post_header) + "\n" + html

    if page.meta.get("hide_toc"):
        return html

    toc_items = list(page.toc)
    if len(toc_items) == 1 and toc_items[0].level == 1:
        toc_items = list(toc_items[0].children)

    if len(toc_items) < 2:
        return html

    items_html = []
    for item in toc_items:
        safe_title = html_lib.escape(html_lib.unescape(str(item.title)))
        safe_url = html_lib.escape(str(item.url), quote=True)
        items_html.append(f'<li><a href="{safe_url}">{safe_title}</a></li>')

    count = len(toc_items)
    inline_toc = (
        '<details class="obsidian-inline-toc">'
        f'<summary>On this page ({count} sections)</summary>'
        f'<ol class="obsidian-inline-toc__list">{"".join(items_html)}</ol>'
        '</details>'
    )

    subtitle_marker = '<div class="subtitle">'
    if subtitle_marker in html:
        idx = html.find("</div>", html.find(subtitle_marker))
        if idx != -1:
            insert_pos = idx + len("</div>")
            return html[:insert_pos] + "\n" + inline_toc + html[insert_pos:]

    if "</h1>" in html and 'class="visually-hidden' not in html.split("</h1>", 1)[0]:
        head, tail = html.split("</h1>", 1)
        return f"{head}</h1>\n{inline_toc}{tail}"

    return inline_toc + "\n" + html


@event_priority(-150)
def on_page_context(
    context: TemplateContext, *, page: Page, config: MkDocsConfig, nav: Navigation
) -> TemplateContext:
    """
    Always prepends each post's frontmatter `description` right under its `<h2>`
    title inside Material blog excerpt cards (`/notes/`), mirroring the subtitle
    prepended on full post pages.
    """
    posts = context.get("posts")
    if not posts:
        return context

    for excerpt in posts:
        meta = getattr(excerpt, "meta", None) or {}
        desc = meta.get("description")
        content = getattr(excerpt, "content", None)
        if not desc or not content:
            continue

        desc_html = f"<p>{html_lib.escape(str(desc).strip())}</p>"
        if desc_html in content:
            continue

        if "</h2>" in content:
            head, tail = content.split("</h2>", 1)
            excerpt.content = f"{head}</h2>\n{desc_html}{tail}"
        else:
            excerpt.content = f"{desc_html}\n{content}"

    return context
