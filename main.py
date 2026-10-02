"""
MkDocs Macros Plugin definitions for nyctrance.github.io.
Provides programmatic snippet inclusion, card binding, and heading generation.
"""

from pathlib import Path
import yaml


def define_env(env):
    """
    Hook called by mkdocs-macros-plugin at startup.
    Defines macros for embedding snippets as cards, headings, or raw bodies.
    """

    def resolve_path(snippet_path: str) -> Path:
        """Resolves a snippet path against docs/ or docs/snippets/. Fails fast if not found."""
        clean_str = snippet_path.strip("\"'")
        raw_path = Path(clean_str)
        docs_dir = Path(env.project_dir) / "docs"

        candidates = [
            docs_dir / raw_path,
            docs_dir / "snippets" / raw_path,
            Path(env.project_dir) / raw_path,
        ]
        if raw_path.suffix != ".md":
            candidates.extend([
                docs_dir / f"{raw_path}.md",
                docs_dir / "snippets" / f"{raw_path}.md",
            ])

        for candidate in candidates:
            if candidate.is_file():
                return candidate

        raise FileNotFoundError(f"Snippet not found: '{snippet_path}' (searched docs/ and docs/snippets/)")

    def load_snippet(snippet_path: str):
        """Loads a snippet, extracting frontmatter (if present) and body."""
        target = resolve_path(snippet_path)
        content = target.read_text(encoding="utf-8")
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                meta = yaml.safe_load(parts[1]) or {}
                body = parts[2].lstrip("\n")
                return meta, body
        return {}, content

    @env.macro
    def snippet_meta(path: str) -> dict:
        """Returns the parsed frontmatter dictionary of a snippet."""
        meta, _ = load_snippet(path)
        return meta

    @env.macro
    def snippet(path: str, indent: int = 0) -> str:
        """
        Embeds only the body of a snippet, stripping frontmatter.
        Optional `indent` pads every non-empty line by N spaces.
        """
        _, body = load_snippet(path)
        clean_body = body.lstrip("\n").rstrip()
        if indent > 0:
            pad = " " * indent
            return "\n".join(pad + line if line.strip() else "" for line in clean_body.splitlines())
        return clean_body

    @env.macro
    def card(
        path: str,
        level: str = "h2",
        title: str = None,
        slug: str = None,
        description: str = None,
        show_description: bool = True,
        card_class: str = "ccard",
        fold: str = None,
        readmore_label: str = "Read more ▾",
    ) -> str:
        """
        Renders a snippet as an admonition card using markdown-admonition-headings syntax.
        Frontmatter title, slug, and description are used by default unless overridden.

        Fold options:
        - None: full open card (default)
        - "title": fold under title (only title visible; click to expand description + body)
        - "description": fold under description (title + description visible; click to expand body)
        - "readmore": fold under description with an explicit readmore toggle
        """
        meta, body = load_snippet(path)
        card_title = title if title is not None else meta.get("title", "")
        card_slug = slug if slug is not None else meta.get("slug", "")
        desc = description if description is not None else meta.get("description", "")

        level_num = int(level[1:]) if (level.startswith("h") and level[1:].isdigit()) else 2
        hashes = "#" * level_num
        clean_body = body.lstrip("\n").rstrip()

        if fold == "title":
            slug_part = f" {{: #{card_slug} }}" if card_slug else ""
            desc_part = f"    *{desc}*\n\n" if (desc and show_description) else ""
            indented_body = "\n".join("    " + line if line.strip() else "" for line in clean_body.splitlines())
            return f'??? {card_class} {level} "{hashes} {card_title}{slug_part}"\n{desc_part}{indented_body}\n'

        elif fold == "description":
            if desc and show_description:
                desc_span = f" <span class='ccard-desc-line'>— {desc}</span>"
                toc_attr = f" data-toc-label='{card_title}'"
                slug_attr = f" {{: #{card_slug}{toc_attr} }}" if card_slug else f" {{:{toc_attr} }}"
                indented_body = "\n".join("    " + line if line.strip() else "" for line in clean_body.splitlines())
                return f'??? {card_class} {level} "{hashes} {card_title}{desc_span}{slug_attr}"\n{indented_body}\n'
            else:
                slug_part = f" {{: #{card_slug} }}" if card_slug else ""
                indented_body = "\n".join("    " + line if line.strip() else "" for line in clean_body.splitlines())
                return f'??? {card_class} {level} "{hashes} {card_title}{slug_part}"\n{indented_body}\n'

        elif fold == "readmore":
            slug_part = f" {{: #{card_slug} }}" if card_slug else ""
            header = f'!!! {card_class} {level} "{card_title}"{slug_part}'
            desc_part = f"    *{desc}*\n\n" if (desc and show_description) else ""
            indented_body = "\n".join("        " + line if line.strip() else "" for line in clean_body.splitlines())
            return f'{header}\n{desc_part}    ??? readmore "{readmore_label}"\n{indented_body}\n'

        else:
            slug_part = f" {{: #{card_slug} }}" if card_slug else ""
            header = f'!!! {card_class} {level} "{card_title}"{slug_part}'
            desc_part = f"    *{desc}*\n\n" if (desc and show_description) else ""
            indented_body = "\n".join("    " + line if line.strip() else "" for line in clean_body.splitlines())
            return f"{header}\n{desc_part}{indented_body}\n"

    @env.macro
    def heading(
        path: str,
        level: str = "h3",
        title: str = None,
        slug: str = None,
        description: str = None,
        show_description: bool = True,
        indent: int = 0,
        fold: str = None,
        readmore_label: str = "Read more ▾",
    ) -> str:
        """
        Renders a snippet with a Markdown heading and optional description.
        Frontmatter title, slug, and description are used by default unless overridden.
        """
        meta, body = load_snippet(path)
        h_title = title if title is not None else meta.get("title", "")
        h_slug = slug if slug is not None else meta.get("slug", "")
        desc = description if description is not None else meta.get("description", "")

        pad = " " * indent
        hashes = "#" * int(level[1]) if (level.startswith("h") and level[1:].isdigit()) else level
        slug_part = f" {{: #{h_slug} }}" if h_slug else ""
        header_line = f"{pad}{hashes} {h_title}{slug_part}\n"
        desc_part = f"{pad}*{desc}*\n\n" if (desc and show_description) else ""
        clean_body = body.lstrip("\n").rstrip()

        if fold == "readmore":
            indented_body = "\n".join(pad + "    " + line if line.strip() else "" for line in clean_body.splitlines())
            return f"{header_line}{desc_part}{pad}??? readmore \"{readmore_label}\"\n{indented_body}\n"

        indented_body = "\n".join(pad + line if line.strip() else "" for line in clean_body.splitlines())
        return f"{header_line}{desc_part}{indented_body}\n"
