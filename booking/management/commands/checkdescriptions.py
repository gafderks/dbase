from collections import Counter
from html.parser import HTMLParser

from django.core.management.base import BaseCommand

from booking.html import sanitize_html
from booking.models import Material


class _Inventory(HTMLParser):
    """Counts the tags, attributes and style properties in a piece of HTML."""

    def __init__(self, html):
        super().__init__()
        self.found = Counter()
        self.images = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.found[f"<{tag}>"] += 1
        for name, value in attrs:
            self.found[f"<{tag} {name}>"] += 1
            if name == "style":
                for declaration in (value or "").split(";"):
                    if ":" in declaration:
                        style = declaration.split(":")[0].strip().lower()
                        self.found[f"<{tag} style='{style}'>"] += 1
            if tag == "img" and name == "src":
                self.images.append(value or "")


class Command(BaseCommand):
    help = (
        "Reports which HTML in the material descriptions is not displayed, because it "
        "is removed by the sanitizer. Does not change any data."
    )

    def handle(self, *args, **options):
        removed_total = Counter()
        affected = 0
        images = []
        materials = Material.objects.exclude(description="")
        for material in materials:
            before = _Inventory(material.description)
            removed = (
                before.found - _Inventory(sanitize_html(material.description)).found
            )
            images += before.images
            if removed:
                affected += 1
                removed_total += removed
                self.stdout.write(
                    f"{material.pk} {material.name}: {', '.join(sorted(removed))}"
                )
        embedded = sum(src.strip().lower().startswith("data:") for src in images)
        self.stdout.write(
            f"\n{materials.count()} descriptions checked, {affected} contain HTML that "
            f"is not displayed.\n{len(images)} images, of which {embedded} are stored "
            f"inside the description itself."
        )
        for item, count in removed_total.most_common():
            self.stdout.write(f"  {count:5} x {item}")
