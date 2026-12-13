"""Extract static article links while preserving their first-occurrence order."""
from html import unescape

import mwparserfromhell as mw
from mwparserfromhell.nodes import Heading, Tag, Wikilink

from .crawl import title_key

SKIP_TAGS = {"ref","references","gallery","nowiki","code","pre","math","syntaxhighlight","source",
             "templatedata","timeline","score","graph","mapframe","maplink"}


def ordered_links(source):
    """Visit retained wikilinks in document order, including formatted text and heading titles."""
    pending = [iter(mw.parse(source).nodes)]
    while pending:
        node = next(pending[-1], None)
        if node is None:
            pending.pop()
        elif isinstance(node, Wikilink):
            name = title_key(unescape(str(node.title)).split("#",1)[0].strip().lstrip(":"))
            if name and not any(c in name for c in "{}[]<>|"):
                yield name[0].upper() + name[1:]
        elif isinstance(node, Heading):
            pending.append(iter(node.title.nodes))
        elif isinstance(node, Tag) and node.contents and str(node.tag).strip().lower() not in SKIP_TAGS:
            pending.append(iter(node.contents.nodes))
