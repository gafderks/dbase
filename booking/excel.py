"""
Adds text boxes and a logo in the page header to Excel files, as openpyxl does not support
writing these.
"""

from dataclasses import dataclass
from io import BytesIO
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

EMU_PER_POINT = 12700
EMU_PER_PIXEL = 9525

SHEET = "xl/worksheets/sheet1.xml"
SHEET_RELATIONS = "xl/worksheets/_rels/sheet1.xml.rels"
DRAWING = "xl/drawings/drawing1.xml"
LOGO = "xl/media/logo.png"
# Excel only supports images in a page header by means of the older format VML
LOGO_DRAWING = "xl/drawings/vmlDrawing1.vml"
LOGO_RELATIONS = "xl/drawings/_rels/vmlDrawing1.vml.rels"

OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
RELATIONS = "http://schemas.openxmlformats.org/package/2006/relationships"

DRAWING_TEMPLATE = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/'
    'spreadsheetDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/'
    'main">{}</xdr:wsDr>'
)
TEXT_BOX_TEMPLATE = (
    "<xdr:twoCellAnchor>"
    "<xdr:from><xdr:col>0</xdr:col><xdr:colOff>{pixel}</xdr:colOff>"
    "<xdr:row>{row}</xdr:row><xdr:rowOff>{pixel}</xdr:rowOff></xdr:from>"
    "<xdr:to><xdr:col>{last_column}</xdr:col><xdr:colOff>{right}</xdr:colOff>"
    "<xdr:row>{row}</xdr:row><xdr:rowOff>{bottom}</xdr:rowOff></xdr:to>"
    '<xdr:sp macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="{id}" '
    'name="TextBox {number}"/><xdr:cNvSpPr txBox="1"/></xdr:nvSpPr>'
    '<xdr:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></a:xfrm>'
    '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
    '<a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:ln><a:noFill/></a:ln>'
    '</xdr:spPr><xdr:txBody><a:bodyPr vertOverflow="clip" horzOverflow="clip" '
    'wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr"/><a:lstStyle/>'
    '<a:p><a:pPr algn="ctr"/><a:r><a:rPr lang="nl-NL" sz="{size}" b="1">'
    '<a:solidFill><a:srgbClr val="000000"/></a:solidFill></a:rPr>'
    "<a:t>{text}</a:t></a:r></a:p></xdr:txBody></xdr:sp><xdr:clientData/>"
    "</xdr:twoCellAnchor>"
)
LOGO_TEMPLATE = (
    '<xml xmlns:v="urn:schemas-microsoft-com:vml" '
    'xmlns:o="urn:schemas-microsoft-com:office:office" '
    'xmlns:x="urn:schemas-microsoft-com:office:excel">'
    '<o:shapelayout v:ext="edit"><o:idmap v:ext="edit" data="1"/></o:shapelayout>'
    '<v:shapetype id="_x0000_t75" coordsize="21600,21600" o:spt="75" '
    'o:preferrelative="t" path="m@4@5l@4@11@9@11@9@5xe" filled="f" stroked="f">'
    '<v:stroke joinstyle="miter"/><v:formulas>'
    '<v:f eqn="if lineDrawn pixelLineWidth 0"/><v:f eqn="sum @0 1 0"/>'
    '<v:f eqn="sum 0 0 @1"/><v:f eqn="prod @2 1 2"/>'
    '<v:f eqn="prod @3 21600 pixelWidth"/><v:f eqn="prod @3 21600 pixelHeight"/>'
    '<v:f eqn="sum @0 0 1"/><v:f eqn="prod @6 1 2"/>'
    '<v:f eqn="prod @7 21600 pixelWidth"/><v:f eqn="sum @8 21600 0"/>'
    '<v:f eqn="prod @7 21600 pixelHeight"/><v:f eqn="sum @10 21600 0"/></v:formulas>'
    '<v:path o:extrusionok="f" gradientshapeok="t" o:connecttype="rect"/>'
    '<o:lock v:ext="edit" aspectratio="t"/></v:shapetype>'
    # The id stands for the left part of the header
    '<v:shape id="LH" o:spid="_x0000_s1025" type="#_x0000_t75" '
    'style="position:absolute;margin-left:0;margin-top:0;width:{width}pt;'
    'height:{height}pt;z-index:1"><v:imagedata o:relid="rId1" o:title="logo"/>'
    '<o:lock v:ext="edit" rotation="t"/></v:shape></xml>'
)


@dataclass
class Logo:
    """A PNG image for the left part of the page header, which has to contain &G."""

    content: bytes
    width: float  # in points
    height: float


@dataclass
class TextBox:
    """A text box at the top of a row, as wide as the table."""

    row: int  # starts at 1
    text: str


def get_text_boxes_xml(text_boxes, last_column, last_width, height):
    """
    Returns the drawing with the text boxes.
    :param list[TextBox] text_boxes: text boxes
    :param int last_column: number of the last column of the table, starts at 1
    :param float last_width: width of the last column
    :param float height: height of the text boxes in points
    :return str: xml
    """
    return DRAWING_TEMPLATE.format(
        "".join(
            TEXT_BOX_TEMPLATE.format(
                id=number + 1,
                number=number,
                row=text_box.row - 1,
                last_column=last_column - 1,
                pixel=EMU_PER_PIXEL,
                # Just within the last column, otherwise Excel prints an extra page. A
                #  width of 1 is 7 pixels.
                right=(int(last_width * 7) - 3) * EMU_PER_PIXEL,
                bottom=int(height * EMU_PER_POINT),
                size=1200,
                text=escape(text_box.text),
            )
            for number, text_box in enumerate(text_boxes, 1)
        )
    )


def save_with_drawings(workbook, file, logo, text_boxes, **table):
    """
    Saves a workbook with one worksheet that contains a table and no drawings.
    :param Workbook workbook: workbook
    :param file: file to write to
    :param Logo logo: logo for the page header
    :param list[TextBox] text_boxes: text boxes to add
    :param table: dimensions of the table, see get_text_boxes_xml
    """

    def relation(relation_id, kind, target):
        return (
            f'<Relationship xmlns="{RELATIONS}" Id="{relation_id}" '
            f'Type="{OFFICE}/{kind}" Target="/{target}"/>'
        )

    new_files = {
        LOGO: logo.content,
        LOGO_DRAWING: LOGO_TEMPLATE.format(width=logo.width, height=logo.height),
        LOGO_RELATIONS: f'<Relationships xmlns="{RELATIONS}">'
        + relation("rId1", "image", LOGO)
        + "</Relationships>",
    }
    elements = f'<legacyDrawingHF xmlns:r="{OFFICE}" r:id="rIdLogo"/>'
    relations = relation("rIdLogo", "vmlDrawing", LOGO_DRAWING)
    content_types = (
        '<Default Extension="png" ContentType="image/png"/>'
        '<Default Extension="vml" ContentType="application/'
        'vnd.openxmlformats-officedocument.vmlDrawing"/>'
    )
    # Excel does not accept an empty drawing
    if text_boxes:
        new_files[DRAWING] = get_text_boxes_xml(text_boxes, **table)
        elements = f'<drawing xmlns:r="{OFFICE}" r:id="rIdTextBoxes"/>' + elements
        relations += relation("rIdTextBoxes", "drawing", DRAWING)
        content_types += (
            f'<Override PartName="/{DRAWING}" ContentType="application/'
            'vnd.openxmlformats-officedocument.drawing+xml"/>'
        )

    # File: (existing text, addition before that text)
    additions = {
        # The order of the elements in a worksheet is fixed
        SHEET: ("<tableParts", elements),
        SHEET_RELATIONS: ("</Relationships>", relations),
        "[Content_Types].xml": ("</Types>", content_types),
    }

    original = BytesIO()
    workbook.save(original)
    with ZipFile(original) as source, ZipFile(file, "w", ZIP_DEFLATED) as target:
        for name in source.namelist():
            content = source.read(name)
            if name in additions:
                before, addition = additions[name]
                xml = content.decode()
                if xml.count(before) != 1:
                    raise ValueError(f"Cannot add drawings to {name}")
                xml = xml.replace(before, addition + before)
                if name == SHEET:
                    # Write line breaks in the page header in the same way as Excel
                    start, tag, rest = xml.partition("<oddHeader>")
                    header, end_tag, end = rest.partition("</oddHeader>")
                    header = header.replace("_x000a_", "\n")
                    xml = start + tag + header + end_tag + end
                content = xml.encode()
            target.writestr(name, content)
        for name, content in new_files.items():
            target.writestr(name, content)
