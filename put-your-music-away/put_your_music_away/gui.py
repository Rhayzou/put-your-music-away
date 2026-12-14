"""The main window."""
import sys
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QThread, Signal
from PySide6.QtGui import QActionGroup, QColor, QIcon
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QLineEdit, QMenu, QMessageBox, QProgressBar, QPushButton,
    QStackedWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from . import operations, planner
from .dialogs import DuplicatesDialog
from .i18n import LANGUAGES, Translator
from .metadata import AUDIO_SUFFIXES
from .theme import ACCENTS, CATEGORY_COLORS, DANGER, THEMES, style_sheet

ICON = Path(__file__).resolve().parent.parent / "assets" / "icon.svg"


def settings():
    return QSettings("put-your-music-away", "put-your-music-away")


def apply_theme():
    saved = settings()
    theme = saved.value("theme", "dark")
    accent = saved.value("accent", "violet")
    QApplication.instance().setStyleSheet(style_sheet(
        theme if theme in THEMES else "dark",
        accent if accent in ACCENTS else "violet"))


class Worker(QThread):
    """Run a slow function without freezing the window.

    The function receives `progress(done, total)` and `log(key, **details)`.
    """
    progress = Signal(int, int)
    message = Signal(str, object)
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, job):
        super().__init__()
        self.job = job

    def run(self):
        try:
            self.succeeded.emit(self.job(
                self.progress.emit,
                lambda key, **details: self.message.emit(key, details)))
        except Exception as error:
            self.failed.emit(str(error))


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.tr_ = tr = Translator(settings().value("language"))
        self.setWindowTitle(tr("app_title"))
        self.resize(900, 700)
        self.plan, self.worker, self.warnings = [], None, []
        self.root = None

        form = QGridLayout()
        self.source = self.folder_row(form, 0, "source")
        self.destination = self.folder_row(form, 1, "destination")

        self.search = QLineEdit(placeholderText=tr("search"))
        self.search.textChanged.connect(self.filter_tree)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setAlternatingRowColors(True)
        welcome = QLabel(tr("welcome"))
        welcome.setObjectName("welcome")
        welcome.setAlignment(Qt.AlignCenter)
        self.view = QStackedWidget()
        self.view.addWidget(welcome)
        self.view.addWidget(self.tree)

        self.status = QLabel(tr("ready"))
        self.status.setWordWrap(True)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.hide()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)
        layout.addLayout(self.header())
        layout.addLayout(form)
        layout.addLayout(self.counter_cards())
        layout.addWidget(self.search)
        layout.addWidget(self.view, 1)
        layout.addWidget(self.status)
        layout.addWidget(self.bar)
        layout.addLayout(self.action_bar())

    # ----- building the window -------------------------------------------

    def header(self):
        title = QLabel(self.tr_("app_title"))
        title.setObjectName("title")
        subtitle = QLabel(self.tr_("subtitle"))
        subtitle.setObjectName("muted")
        texts = QVBoxLayout()
        texts.addWidget(title)
        texts.addWidget(subtitle)
        row = QHBoxLayout()
        row.addLayout(texts)
        row.addStretch()
        self.appearance_button = self.appearance_menu()
        row.addWidget(self.appearance_button, alignment=Qt.AlignTop)
        return row

    def appearance_menu(self):
        tr = self.tr_
        menu = QMenu(self)
        choices = (("theme", "theme", "dark", {k: tr(k) for k in THEMES}),
                   ("color", "accent", "violet", {k: tr(k) for k in ACCENTS}),
                   ("language", "language", tr.language, LANGUAGES))
        for title, key, default, values in choices:
            submenu = menu.addMenu(tr(title))
            group = QActionGroup(submenu)
            for value, text in values.items():
                action = submenu.addAction(text)
                action.setCheckable(True)
                action.setChecked(settings().value(key, default) == value)
                group.addAction(action)
                action.triggered.connect(
                    lambda _, k=key, v=value: self.change_setting(k, v))
        button = QPushButton(tr("appearance"))
        button.setMenu(menu)
        return button

    def folder_row(self, form, row, key):
        field = QLineEdit()
        button = QPushButton(self.tr_("browse"))

        def choose():
            folder = QFileDialog.getExistingDirectory(self, self.tr_(key), field.text())
            if folder:
                field.setText(folder)

        button.clicked.connect(choose)
        # The last folders used are remembered
        field.setText(settings().value(key, ""))
        field.textChanged.connect(lambda text: settings().setValue(key, text))
        field.textChanged.connect(self.forget_preview)
        form.addWidget(QLabel(self.tr_(key)), row, 0)
        form.addWidget(field, row, 1)
        form.addWidget(button, row, 2)
        return field

    def counter_cards(self):
        row = QHBoxLayout()
        row.setSpacing(12)
        self.counters = {}
        for key, name in (("artists", self.tr_("artists")), ("Albums", "Albums"),
                          ("EPs", "EPs"), ("Singles", "Singles"),
                          ("to_check", self.tr_("to_check"))):
            card = QFrame()
            card.setObjectName("card")
            content = QVBoxLayout(card)
            figure = QLabel("–")
            figure.setObjectName("figure")
            caption = QLabel(name)
            caption.setObjectName("muted")
            content.addWidget(figure, alignment=Qt.AlignCenter)
            content.addWidget(caption, alignment=Qt.AlignCenter)
            row.addWidget(card)
            self.counters[key] = figure
        return row

    def action_bar(self):
        tr = self.tr_
        tools = QMenu(self)
        tools.setToolTipsVisible(True)

        def tool(key, help_key, function):
            action = tools.addAction(tr(key))
            action.setToolTip(tr(help_key))
            action.triggered.connect(function)
            return action

        self.duplicates_action = tool("find_duplicates", "duplicates_help",
                                      self.find_duplicates)
        self.merge_action = tool("merge", "merge_help", self.merge_featurings)
        tools.addSeparator()
        self.undo_action = tool("undo", "undo_help", self.undo)
        self.undo_action.setEnabled(bool(operations.journals()))
        tools_button = QPushButton(tr("tools"))
        tools_button.setMenu(tools)

        self.analyse_button = QPushButton(tr("analyse"))
        self.analyse_button.setObjectName("primary")
        self.analyse_button.clicked.connect(self.analyse)
        self.move_box = QCheckBox(tr("move_option"))
        self.apply_button = QPushButton(tr("copy_button"))
        self.apply_button.setObjectName("primary")
        self.apply_button.setMinimumWidth(190)
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self.apply)
        self.move_box.toggled.connect(lambda on: self.apply_button.setText(
            tr("move_button" if on else "copy_button")))

        row = QHBoxLayout()
        row.addWidget(self.analyse_button)
        row.addWidget(tools_button)
        row.addStretch()
        row.addWidget(self.move_box)
        row.addWidget(self.apply_button)
        return row

    # ----- helpers ---------------------------------------------------------

    def change_setting(self, key, value):
        settings().setValue(key, value)
        if key != "language":
            apply_theme()
            return
        # Every text changes: open a new window and close this one
        app = QApplication.instance()
        app.window = Window()
        app.window.setGeometry(self.geometry())
        app.window.show()
        self.close()

    def set_busy(self, busy):
        self.bar.setVisible(busy)
        for widget in (self.source, self.destination, self.analyse_button,
                       self.appearance_button, self.duplicates_action,
                       self.merge_action, self.move_box):
            widget.setEnabled(not busy)
        self.apply_button.setEnabled(not busy and bool(self.plan))
        self.undo_action.setEnabled(not busy and bool(operations.journals()))

    def show_progress(self, done, total):
        self.bar.setMaximum(total)
        self.bar.setValue(done)

    def start(self, status_key, job, on_success):
        self.set_busy(True)
        self.bar.setMaximum(0)  # animated until the first progress report
        self.status.setText(self.tr_(status_key))
        self.warnings = []
        self.worker = Worker(job)
        self.worker.progress.connect(self.show_progress)
        self.worker.message.connect(self.add_warning)
        self.worker.succeeded.connect(on_success)
        self.worker.failed.connect(self.show_error)
        self.worker.start()

    def add_warning(self, key, details):
        self.warnings.append(self.tr_(key, **details))

    def show_error(self, text):
        self.set_busy(False)
        self.status.setText(self.tr_("error", error=text))

    def confirm(self, text):
        return QMessageBox.question(self, self.tr_("confirm"), text) == QMessageBox.Yes

    def choose_library(self, title_key):
        start = self.destination.text().strip() or self.source.text().strip()
        folder = QFileDialog.getExistingDirectory(self, self.tr_(title_key), start)
        return Path(folder).resolve() if folder else None

    def finished(self, errors):
        self.set_busy(False)
        self.status.setText(self.tr_("done", errors=len(errors)))
        if errors:
            QMessageBox.warning(self, self.tr_("errors"), "\n".join(errors[:15]))

    # ----- analyse and preview ---------------------------------------------

    def forget_preview(self):
        """The preview is stale as soon as a folder changes."""
        if not hasattr(self, "apply_button"):
            return
        self.plan = []
        self.tree.clear()
        self.view.setCurrentIndex(0)
        for figure in self.counters.values():
            figure.setText("–")
        self.apply_button.setEnabled(False)

    def analyse(self):
        texts = self.source.text().strip(), self.destination.text().strip()
        if not all(texts):
            self.status.setText(self.tr_("missing_folder"))
            return
        source, destination = (Path(t).expanduser().resolve() for t in texts)
        if not source.is_dir():
            self.status.setText(self.tr_("no_source"))
            return
        if source == destination:
            self.status.setText(self.tr_("same_folder"))
            return
        self.forget_preview()
        self.root = destination
        language = self.tr_.language
        self.start("analysing",
                   lambda progress, log: planner.make_plan(
                       source, destination, language, progress, log),
                   self.show_preview)

    def show_preview(self, result):
        self.plan, review = result
        nodes = {}
        for origin, target in sorted(self.plan, key=lambda p: str(p[1]).casefold()):
            parent, key = self.tree.invisibleRootItem(), ()
            for part in target.relative_to(self.root).parts:
                key += (part,)
                if key not in nodes:
                    nodes[key] = QTreeWidgetItem(parent, [part])
                parent = nodes[key]
            parent.setToolTip(0, self.tr_("source_file", path=origin))
        self.decorate(nodes)
        self.view.setCurrentWidget(self.tree)
        self.tree.expandToDepth(0)
        self.set_busy(False)
        text = self.tr_("analysis_done", count=len(self.plan), review=review)
        if self.warnings:
            text += "\n" + self.tr_("warnings", count=len(self.warnings),
                                    last=self.warnings[-1])
        self.status.setText(text)
        self.filter_tree(self.search.text())

    def decorate(self, nodes):
        """Colour the preview and fill in the counters."""
        artists = set()
        totals = {"Albums": 0, "EPs": 0, "Singles": 0, "to_check": 0}
        review_folders = set(planner.REVIEW_FOLDERS.values())
        for key, node in nodes.items():
            name = key[-1]
            if key[0] in review_folders:
                if len(key) == 1:
                    node.setText(0, self.tr_("to_check"))
                    node.setForeground(0, QColor(DANGER))
                else:
                    totals["to_check"] += 1
                continue
            compilation = key[0] == planner.COMPILATIONS
            if len(key) == 1:
                if not compilation:
                    artists.add(name)
                font = node.font(0)
                font.setBold(True)
                node.setFont(0, font)
            elif len(key) == 2 and not compilation:
                if name in CATEGORY_COLORS:
                    node.setForeground(0, QColor(CATEGORY_COLORS[name]))
                node.setText(0, f"{name}  ({node.childCount()})")
            elif node.childCount():
                if len(key) == 3 and not compilation and key[1] in totals:
                    totals[key[1]] += 1
            elif Path(name).suffix.lower() in AUDIO_SUFFIXES:
                node.setText(0, "♪  " + Path(name).stem)
        self.counters["artists"].setText(str(len(artists)))
        for key, value in totals.items():
            self.counters[key].setText(str(value))

    def filter_tree(self, text):
        text = text.casefold()

        def visit(node, parent_matches):
            matches = parent_matches or text in node.text(0).casefold()
            children = [visit(node.child(i), matches) for i in range(node.childCount())]
            visible = matches or any(children)
            node.setHidden(not visible)
            if text and any(children):
                node.setExpanded(True)
            return visible

        for index in range(self.tree.topLevelItemCount()):
            visit(self.tree.topLevelItem(index), False)

    # ----- actions on files ------------------------------------------------

    def apply(self):
        move = self.move_box.isChecked()
        if not self.confirm(self.tr_("confirm_move" if move else "confirm_copy",
                                     count=len(self.plan))):
            return
        plan, self.plan = self.plan, []  # never apply the same plan twice
        self.start("moving" if move else "copying",
                   lambda progress, log: operations.apply_plan(plan, move, progress),
                   self.finished)

    def undo(self):
        found = operations.journals()
        if not found or not self.confirm(self.tr_("confirm_undo")):
            return
        self.forget_preview()
        self.start("undoing",
                   lambda progress, log: operations.undo_move(found[-1], progress),
                   self.finished)

    def find_duplicates(self):
        folder = self.choose_library("duplicates_folder")
        if not folder:
            return

        def show(result):
            certain, possible = result
            self.set_busy(False)
            self.status.setText(self.tr_(
                "duplicates_found", certain=sum(len(g) - 1 for g in certain),
                possible=len(possible)))
            if certain or possible:
                if DuplicatesDialog(self, self.tr_, folder, certain, possible).exec():
                    self.forget_preview()

        self.start("searching_duplicates",
                   lambda progress, log: operations.find_duplicates(folder, progress),
                   show)

    def merge_featurings(self):
        folder = self.choose_library("library_folder")
        if not folder:
            return
        try:
            splits = operations.find_split_albums(folder)
        except OSError as error:
            self.show_error(str(error))
            return
        if not splits:
            self.status.setText(self.tr_("nothing_to_merge"))
            return
        question = QMessageBox(QMessageBox.Question, self.tr_("confirm"),
                               self.tr_("confirm_merge", count=len(splits)),
                               QMessageBox.Yes | QMessageBox.No, self)
        question.setDetailedText("\n".join(
            f"{duet.relative_to(folder)}  →  {main.relative_to(folder)}"
            for duet, main, _ in splits))
        if question.exec() != QMessageBox.Yes:
            return
        self.forget_preview()
        try:
            errors = operations.merge_split_albums(folder, splits)
        except OSError as error:
            errors = [str(error)]
        self.finished(errors)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.status.setText(self.tr_("wait"))
            event.ignore()


def main():
    app = QApplication(sys.argv)
    # Links the window to the launcher: right icon in the dock, can be pinned
    app.setDesktopFileName("put-your-music-away")
    app.setWindowIcon(QIcon(str(ICON)))
    app.setStyle("Fusion")
    apply_theme()
    app.window = Window()
    app.window.show()
    sys.exit(app.exec())
