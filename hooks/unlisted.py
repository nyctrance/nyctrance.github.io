from __future__ import annotations

import gzip
from pathlib import Path
import xml.etree.ElementTree as etree

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.plugins import event_priority
from mkdocs.structure.files import Files, InclusionLevel
from mkdocs.structure.nav import Navigation
from mkdocs.structure.pages import Page

SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
etree.register_namespace("", SITEMAP_NS)

_UNLISTED_URLS: set[str] = set()


def _record_unlisted_url(url: str, site_url: str) -> None:
    rel = url.lstrip("/")
    _UNLISTED_URLS.add(rel)
    if site_url:
        base = site_url.rstrip("/")
        _UNLISTED_URLS.add(f"{base}/{rel}")


@event_priority(100)
def on_config(config: MkDocsConfig) -> MkDocsConfig:
    _UNLISTED_URLS.clear()
    return config


@event_priority(-60)
def on_nav(nav: Navigation, *, config: MkDocsConfig, files: Files) -> None:
    """
    Runs after Material's blog plugin attaches posts to navigation.
    Finds posts with `unlisted: true` in their frontmatter, guarantees
    they are built to disk at their canonical URLs, and removes them
    from blog feed listings, category/archive views, and site search.
    """
    site_url = str(config.site_url or "")

    for plugin_name, plugin in config.plugins.items():
        if not plugin_name.startswith("material/blog"):
            continue
        if not hasattr(plugin, "blog"):
            continue

        unlisted_posts = [p for p in plugin.blog.posts if p.meta.get("unlisted")]
        if not unlisted_posts:
            continue

        for post in unlisted_posts:
            post.file.inclusion = InclusionLevel.NOT_IN_NAV
            if "search" not in post.meta:
                post.meta["search"] = {"exclude": True}
            _record_unlisted_url(post.url, site_url)

        plugin.blog.posts = [p for p in plugin.blog.posts if p not in unlisted_posts]

        for view in plugin.blog.views:
            view.posts = [p for p in view.posts if p not in unlisted_posts]
            if not view.posts:
                view.file.inclusion = InclusionLevel.EXCLUDED
        plugin.blog.views = [v for v in plugin.blog.views if v.posts]


@event_priority(60)
def on_page_markdown(markdown: str, *, page: Page, config: MkDocsConfig, files: Files) -> str:
    """
    Ensures any standalone page marked `unlisted: true` is also excluded from
    search and tracked for sitemap removal.
    """
    if page.meta.get("unlisted"):
        if "search" not in page.meta:
            page.meta["search"] = {"exclude": True}
        site_url = str(config.site_url or "")
        _record_unlisted_url(page.url, site_url)
    return markdown


def on_post_build(config: MkDocsConfig) -> None:
    """
    Strips any `unlisted: true` URLs from `site/sitemap.xml` and `site/sitemap.xml.gz`
    so unlisted documents remain served-but-not-indexed.
    """
    if not _UNLISTED_URLS:
        return

    sitemap_path = Path(config.site_dir) / "sitemap.xml"
    if not sitemap_path.is_file():
        return

    tree = etree.parse(sitemap_path)
    root = tree.getroot()
    loc_tag = f"{{{SITEMAP_NS}}}loc"

    removed = False
    for url_elem in list(root):
        loc_elem = url_elem.find(loc_tag)
        if loc_elem is not None and loc_elem.text:
            loc_text = loc_elem.text.strip()
            if loc_text in _UNLISTED_URLS:
                root.remove(url_elem)
                removed = True

    if removed:
        xml_bytes = etree.tostring(root, encoding="utf-8", xml_declaration=True)
        sitemap_path.write_bytes(xml_bytes)
        gz_path = Path(config.site_dir) / "sitemap.xml.gz"
        if gz_path.is_file():
            with gzip.open(gz_path, "wb") as gz_file:
                gz_file.write(xml_bytes)
