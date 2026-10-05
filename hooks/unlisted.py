from __future__ import annotations

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.plugins import event_priority
from mkdocs.structure.files import Files, InclusionLevel
from mkdocs.structure.nav import Navigation


@event_priority(-60)
def on_nav(nav: Navigation, *, config: MkDocsConfig, files: Files) -> None:
    """
    Runs after Material's blog plugin attaches posts to navigation.
    Finds posts with `unlisted: true` in their frontmatter, guarantees
    they are built to disk at their canonical URLs, but removes them
    from blog feed listings, category/archive views, and site search.
    """
    for plugin_name, plugin in config.plugins.items():
        if not plugin_name.startswith("material/blog"):
            continue
        if not hasattr(plugin, "blog"):
            continue

        unlisted_posts = [p for p in plugin.blog.posts if p.meta.get("unlisted")]
        if not unlisted_posts:
            continue

        for post in unlisted_posts:
            # Guarantee post is compiled to disk at its slug URL
            post.file.inclusion = InclusionLevel.NOT_IN_NAV

            # Exclude from search index unless author explicitly configured search
            if "search" not in post.meta:
                post.meta["search"] = {"exclude": True}

        # Filter unlisted posts out of the public blog index feed
        plugin.blog.posts = [p for p in plugin.blog.posts if p not in unlisted_posts]

        # Filter unlisted posts out of category and archive views, and exclude empty views
        for view in plugin.blog.views:
            view.posts = [p for p in view.posts if p not in unlisted_posts]
            if not view.posts:
                view.file.inclusion = InclusionLevel.EXCLUDED
        plugin.blog.views = [v for v in plugin.blog.views if v.posts]
