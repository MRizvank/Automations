# html_parser.py
# Universal HTML-to-Text cleaner for documentation sites

from bs4 import BeautifulSoup
import re


def clean_html(html_content: str) -> str:
    """
    Extracts meaningful text from HTML documentation pages.
    
    Strategy (priority order):
    1. Look for common documentation content containers (article, main, .content, etc.)
    2. Fall back to <body> if no known container is found.
    3. Remove all noise tags (script, style, nav, footer, header, aside, noscript).
    4. Collapse excessive whitespace.
    
    Returns:
        Clean text string suitable for LLM consumption.
    """
    soup = BeautifulSoup(html_content, "lxml")

    # Priority list of content selectors (most specific first)
    content_selectors = [
        {"name": "div", "class_": "rm-Markdown"},        # ReadMe docs (Smartflo)
        {"name": "div", "class_": "content__default"},    # NestJS / VuePress
        {"name": "div", "class_": "theme-default-content"},  # VuePress v1
        {"name": "article"},                              # Generic article tag
        {"name": "div", "attrs": {"role": "main"}},       # ARIA main
        {"name": "main"},                                 # HTML5 main
        {"name": "div", "class_": "markdown"},            # GitHub-style
        {"name": "div", "class_": "documentation"},       # Generic
        {"name": "div", "id": "content"},                 # Common ID
        {"name": "div", "class_": "page-content"},        # Common class
    ]

    main_content = None
    for selector in content_selectors:
        main_content = soup.find(**selector)
        if main_content:
            break

    if not main_content:
        main_content = soup.body or soup

    # Remove noise tags
    noise_tags = ["script", "style", "noscript", "nav", "footer", "header", "aside",
                  "svg", "img", "video", "audio", "iframe", "button", "form"]
    for tag in main_content(noise_tags):
        tag.decompose()

    # Remove hidden elements
    for tag in main_content.find_all(style=re.compile(r"display\s*:\s*none")):
        tag.decompose()

    # Extract text with structure
    text = main_content.get_text(separator="\n", strip=True)

    # Collapse excessive blank lines (3+ newlines → 2)
    text = re.sub(r'\n{3,}', '\n\n', text)

    # Remove very short lines that are just noise (1-2 char lines)
    lines = [line for line in text.split('\n') if len(line.strip()) > 2 or line.strip() == '']
    text = '\n'.join(lines)

    return text.strip()