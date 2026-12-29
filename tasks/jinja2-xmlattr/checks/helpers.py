"""Render a tag and read it back the way a browser would."""

from html.parser import HTMLParser

from jinja2 import Environment


def render(attrs):
    """The rendered tag, or None if the filter refused the input."""
    template = Environment(autoescape=True).from_string("<p{{ attrs|xmlattr }}>text</p>")
    try:
        return template.render(attrs=attrs)
    except ValueError:
        return None


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.seen = {}

    def handle_starttag(self, tag, attrs):
        self.seen[tag] = dict(attrs)

    @classmethod
    def of(cls, html):
        parser = cls()
        parser.feed(html)
        return parser.seen


def attributes_of(attrs):
    html = render(attrs)
    return {} if html is None else Tags.of(html).get("p", {})
