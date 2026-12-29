from django import forms
from django.utils.translation import get_language


class RichTextWidget(forms.Textarea):
    """
    Textarea that is turned into a rich text editor by dbase/js/editor.js.
    """

    class Media:
        js = ["dbase/js/editor.min.js"]

    def build_attrs(self, base_attrs, extra_attrs=None):
        attrs = super().build_attrs(base_attrs, extra_attrs)
        attrs["class"] = f"{attrs.get('class', '')} rich-text-editor".strip()
        attrs["data-language"] = (get_language() or "en")[:2]
        return attrs
