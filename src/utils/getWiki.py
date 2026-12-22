import re
import threading
from typing import Any, Optional, Union
import wikipedia

_WIKI_LOCK = threading.Lock()


def _truncate_sentences(text: str, sentences: int) -> str:
    cleaned = text.strip()
    if not cleaned or sentences <= 0:
        return ''
    parts = re.split(r'(?<=[.!?])\s+', cleaned)
    return ' '.join(parts[:sentences])


def getEmbedImage(images: list[str], term: str, title: str) -> Optional[str]:
    link: Optional[str] = None
    words = term.split(' ')
    words2 = title.split(' ')
    for url in images:
        if ("cover" in url):
            link = url
            break
        if ("poster" in url):
            link = url
            break
        for word in words:
            if (len(word) >= 4):
                if (word in url):
                    link = url
                    break
        for word in words2:
            if (len(word) >= 4):
                if (word in url):
                    link = url
                    break
    return link


def getWiki(
    term: str,
    sentences: int,
    language: str = 'en',
) -> tuple[Union[str, int], Union[str, int, None], Any]:
    with _WIKI_LOCK:
        wikipedia.set_lang(language)
        try:
            page = wikipedia.page(term)
        except Exception:
            page = None

        if page is None:
            wikipedia.set_lang('pt')
            try:
                page = wikipedia.page(term)
            except Exception:
                return (-1, -1, -1)

        content = _truncate_sentences(page.summary, sentences)
        images = page.images

    link = getEmbedImage(images, term, page.title)
    return (content, link, page)


def getWikiSimple(
    term: str,
    sentences: int,
) -> tuple[Union[str, int], Union[str, int, None], Any]:
    with _WIKI_LOCK:
        wikipedia.set_lang('simple')
        try:
            page = wikipedia.page(term)
        except Exception:
            return (-1, -1, -1)

        content = _truncate_sentences(page.summary, sentences)
        images = page.images

    link = getEmbedImage(images, term, page.title)
    return (content, link, page)
