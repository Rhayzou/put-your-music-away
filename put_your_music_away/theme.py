"""Colours and Qt style sheet."""
import tempfile
from pathlib import Path

THEMES = {
    "dark": dict(background="#121218", card="#1c1c26", row="#20202c",
                 border="#3a3a4d", button="#2a2a38", hover="#36364a",
                 text="#e8e8ef", muted="#9a9aae", disabled="#5c5c6e"),
    "light": dict(background="#f4f4f7", card="#ffffff", row="#f7f7fa",
                  border="#c9c9d6", button="#e6e6ee", hover="#dadae6",
                  text="#1d1d27", muted="#62627a", disabled="#a3a3b3"),
}
ACCENTS = {"violet": "#7c3aed", "blue": "#2563eb", "green": "#059669",
           "pink": "#db2777", "orange": "#ea580c"}
# Readable on both light and dark backgrounds
CATEGORY_COLORS = {"Albums": "#8b5cf6", "EPs": "#0ea5e9", "Singles": "#10b981",
                   "Compilations": "#d97706"}
DANGER, SAFE = "#ef4444", "#10b981"

STYLE = """
QWidget {{ background: {background}; color: {text}; font-size: 14px; }}
QLabel, QCheckBox {{ background: transparent; }}
QLabel#title {{ font-size: 26px; font-weight: bold; }}
QLabel#muted, QLabel#welcome {{ color: {muted}; }}
QLabel#welcome {{ background: {card}; border-radius: 12px; font-size: 16px; }}
QFrame#card {{ background: {card}; border-radius: 12px; }}
QLabel#figure {{ font-size: 24px; font-weight: bold; color: {accent}; }}
QLineEdit {{ background: {card}; border: 1px solid {border}; border-radius: 8px;
             padding: 8px 12px; selection-background-color: {accent}; }}
QLineEdit:focus {{ border-color: {accent}; }}
QPushButton {{ background: {button}; border: none; border-radius: 8px; padding: 9px 20px; }}
QPushButton:hover {{ background: {hover}; }}
QPushButton#primary {{ background: {accent}; color: white; font-weight: bold; }}
QPushButton:disabled, QPushButton#primary:disabled {{ background: {button}; color: {disabled}; }}
QMenu {{ background: {card}; border: 1px solid {border}; padding: 6px; }}
QMenu::item {{ padding: 7px 28px; border-radius: 6px; }}
QMenu::item:selected {{ background: {accent}; color: white; }}
QMenu::item:disabled {{ color: {disabled}; }}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator, QTreeView::indicator {{ width: 16px; height: 16px;
    border: 2px solid {muted}; border-radius: 4px; }}
QCheckBox::indicator:checked, QTreeView::indicator:checked {{ background: {accent};
    border-color: {accent}; image: url({check}); }}
QTreeWidget {{ background: {card}; alternate-background-color: {row};
               border: none; border-radius: 12px; padding: 6px; }}
QTreeWidget::item {{ padding: 5px 2px; }}
QTreeWidget::item:selected {{ background: {hover}; }}
QProgressBar {{ background: {card}; border: none; border-radius: 4px;
                min-height: 8px; max-height: 8px; }}
QProgressBar::chunk {{ background: {accent}; border-radius: 4px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: {border}; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""


def style_sheet(theme, accent):
    check = Path(tempfile.gettempdir()) / "put-your-music-away-check.svg"
    check.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12">'
        '<path d="M2 6l3 3 5-6" fill="none" stroke="white" stroke-width="2"/></svg>')
    return STYLE.format(accent=ACCENTS[accent], check=check.as_posix(),
                        **THEMES[theme])
