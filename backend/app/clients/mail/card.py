from dataclasses import dataclass
from html import escape

LOGO_CID = "logo@melos"

FONT = "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
WRAP = "overflow-wrap:anywhere;word-break:break-word"
TABLE = 'role="presentation" cellpadding="0" cellspacing="0" border="0"'
PAGE = "#f0f0f2"
CARD = "#ffffff"
LINE = "#dcdce0"
TEXT = "#111112"
MUTED = "#3a3d3e"
SUBTLE = "#555959"
BLUE = "#1069cf"
LINK = "#0d56a8"


@dataclass(frozen=True)
class Card:
    heading: str
    lead: str
    button: str
    url: str
    footer: str
    person: str = ""
    about: str = ""


def as_text(card: Card) -> str:
    lead = f"{card.person} {card.lead}".strip()
    parts = [card.heading, lead, f"{card.button}:\n{card.url}", card.about, card.footer]
    return "\n\n".join(part for part in parts if part) + "\n"


def as_html(card: Card) -> str:
    url = escape(card.url)
    lead = escape(card.lead)
    if card.person:
        lead = f'<strong style="font-weight:600;color:{TEXT}">{escape(card.person)}</strong> {lead}'
    fallback = (
        "Button not working? Open this link:<br>"
        f'<a href="{url}" style="color:{LINK};word-break:break-all">{url}</a>'
    )
    rows = [
        _row(_brand(), "28px 32px 0"),
        _row(_heading(card.heading), "24px 32px 0"),
        _row(_paragraph(lead, 15, MUTED), "8px 32px 0"),
        _row(_button(card.button, url), "24px 32px 0"),
        _row(_paragraph(escape(card.about), 14, SUBTLE), "24px 32px 0") if card.about else "",
        _row(_paragraph(fallback, 13, SUBTLE), "24px 32px 28px"),
    ]
    box = (
        f'<table {TABLE} width="100%" style="border-collapse:separate;background:{CARD};'
        f'border:1px solid {LINE};border-radius:12px">{"".join(rows)}</table>'
    )
    footer = _row(_paragraph(escape(card.footer), 13, SUBTLE), "18px 32px 0")
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width">'
        f"<title>{escape(card.heading)}</title></head>"
        f'<body style="margin:0;background:{PAGE}">'
        f'<table {TABLE} width="100%" style="background:{PAGE}">'
        '<tr><td align="center" style="padding:36px 16px">'
        f'<table {TABLE} width="520" style="width:100%;max-width:520px">'
        f"<tr><td>{box}</td></tr>{footer}</table>"
        "</td></tr></table></body></html>"
    )


def _row(content: str, padding: str) -> str:
    return f'<tr><td align="left" style="padding:{padding};{FONT}">{content}</td></tr>'


def _paragraph(content: str, size: int, color: str) -> str:
    style = f"margin:0;font-size:{size}px;line-height:1.6;color:{color};{WRAP}"
    return f'<p style="{style}">{content}</p>'


def _heading(text: str) -> str:
    style = (
        "margin:0;font-size:23px;line-height:1.25;font-weight:700;letter-spacing:-0.02em;"
        f"color:{TEXT};{WRAP}"
    )
    return f'<h1 style="{style}">{escape(text)}</h1>'


def _brand() -> str:
    logo = (
        f'<img src="cid:{LOGO_CID}" width="26" height="26" alt="" style="display:block;border:0">'
    )
    name = f"padding-left:9px;{FONT};font-size:15px;font-weight:600;color:{TEXT}"
    return f'<table {TABLE}><tr><td>{logo}</td><td style="{name}">Melos</td></tr></table>'


def _button(label: str, url: str) -> str:
    style = (
        f"display:block;padding:13px 26px;{FONT};font-size:15px;line-height:20px;"
        "font-weight:600;color:#ffffff;text-decoration:none"
    )
    return (
        f'<table {TABLE}><tr><td align="center" bgcolor="{BLUE}" style="border-radius:8px">'
        f'<a href="{url}" style="{style}">{escape(label)}</a></td></tr></table>'
    )
