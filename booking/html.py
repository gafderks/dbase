"""
Sanitizing of the HTML that users enter for material descriptions.
"""

import re

import nh3

ALLOWED_TAGS = {
    *("a", "abbr", "b", "blockquote", "br", "caption", "code", "col", "colgroup"),
    *("dd", "del", "div", "dl", "dt", "em", "figcaption", "figure"),
    *("h1", "h2", "h3", "h4", "h5", "h6", "hr", "i", "iframe", "img", "li", "ol"),
    *("p", "pre", "s", "small", "span", "strike", "strong", "sub", "sup"),
    *("table", "tbody", "td", "tfoot", "th", "thead", "tr", "u", "ul"),
}
ALLOWED_ATTRIBUTES = {
    "*": {"style", "title"},
    "a": {"href", "target"},
    "col": {"span"},
    "iframe": {"allow", "allowfullscreen", "frameborder", "height", "src", "width"},
    "img": {"align", "alt", "border", "height", "hspace", "src", "vspace", "width"},
    "ol": {"start", "type"},
    "table": {"align", "border", "cellpadding", "cellspacing", "width"},
    "td": {"align", "colspan", "rowspan", "valign", "width"},
    "th": {"align", "colspan", "rowspan", "scope", "valign", "width"},
}
# Deliberately without e.g. position and z-index, which allow covering the page.
ALLOWED_STYLES = {
    *("background-color", "border", "border-style", "border-width", "color"),
    *("float", "font-style", "font-weight", "height", "list-style-type"),
    *("margin", "margin-bottom", "margin-left", "margin-right", "margin-top"),
    *("max-width", "padding", "text-align", "text-decoration", "vertical-align"),
    "width",
}
URL_SCHEMES = {"http", "https", "mailto", "tel", "data"}

YOUTUBE_EMBED = re.compile(r"(https?:)?//(www\.)?youtube(-nocookie)?\.com/embed/", re.I)
EMBEDDED_IMAGE = re.compile(r"data:image/(gif|jpe?g|png|webp);base64,", re.I)


def _filter_attribute(tag, attribute, value):
    if tag == "iframe" and attribute == "src":
        return value if YOUTUBE_EMBED.match(value) else None
    if attribute in ("href", "src"):
        # Browsers ignore whitespace and control characters in the URL scheme
        url = re.sub(r"[\x00-\x20]", "", value)
        if url.lower().startswith("data:"):
            is_image = tag == "img" and EMBEDDED_IMAGE.match(url)
            return value if is_image else None
    return value


def sanitize_html(html):
    """
    Removes everything from the HTML that could be harmful, such as scripts. Keeps the
    formatting, images and YouTube videos.
    :param str html: HTML from a user
    :return str: HTML that is safe to include in a page
    """
    return nh3.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        attribute_filter=_filter_attribute,
        filter_style_properties=ALLOWED_STYLES,
        url_schemes=URL_SCHEMES,
        # YouTube refuses to play videos on pages that hide the referrer
        set_tag_attribute_values={
            "iframe": {"referrerpolicy": "strict-origin-when-cross-origin"}
        },
    )
