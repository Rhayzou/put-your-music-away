"""The duplicates window."""
from PySide6.QtCore import QFile, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QMessageBox,
                               QPushButton, QTreeWidget, QTreeWidgetItem,
                               QVBoxLayout)

from .theme import DANGER, SAFE


class DuplicatesDialog(QDialog):
    def __init__(self, parent, tr, folder, certain, possible):
        super().__init__(parent)
        self.tr_ = tr
        self.setWindowTitle(tr("duplicates"))
        self.resize(850, 550)
        intro = QLabel(tr("duplicates_intro",
                          certain=sum(len(g) - 1 for g in certain),
                          possible=len(possible)))
        intro.setWordWrap(True)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.groups = []  # [[(row, path), ...], ...]
        for title, groups, tick in ((tr("certain_section"), certain, True),
                                    (tr("possible_section"), possible, False)):
            section = QTreeWidgetItem(self.tree, [f"{title} ({len(groups)})"])
            for group in groups:
                node = QTreeWidgetItem(section, [group[0].stem])
                rows = []
                for index, path in enumerate(group):
                    size = tr("size", size=path.stat().st_size / 1e6)
                    row = QTreeWidgetItem(node)
                    row.setData(0, Qt.UserRole, f"{path.relative_to(folder)}   ({size})")
                    row.setCheckState(0, Qt.Checked if tick and index else Qt.Unchecked)
                    self.label(row)
                    rows.append((row, path))
                self.groups.append(rows)
            section.setExpanded(True)
            for index in range(section.childCount()):
                section.child(index).setExpanded(True)
        self.tree.itemChanged.connect(lambda row, _: self.label(row))

        close = QPushButton(tr("close"))
        close.clicked.connect(self.reject)
        trash = QPushButton(tr("to_trash"))
        trash.setObjectName("primary")
        trash.clicked.connect(self.trash)
        buttons = QHBoxLayout()
        buttons.addWidget(close)
        buttons.addStretch()
        buttons.addWidget(trash)
        layout = QVBoxLayout(self)
        layout.addWidget(intro)
        layout.addWidget(self.tree, 1)
        layout.addLayout(buttons)

    def label(self, row):
        """Say in plain words what will happen to the file."""
        description = row.data(0, Qt.UserRole)
        if description is None:
            return
        ticked = row.checkState(0) == Qt.Checked
        text = f"{self.tr_('trash' if ticked else 'kept')} · {description}"
        if text != row.text(0):
            row.setText(0, text)
            row.setForeground(0, QColor(DANGER if ticked else SAFE))

    def trash(self):
        tr = self.tr_
        # A file may be listed twice: look at every tick before checking groups
        ticked = {path for rows in self.groups for row, path in rows
                  if row.checkState(0) == Qt.Checked}
        chosen = []
        for rows in self.groups:
            going = [path for _, path in rows if path in ticked]
            staying = [p for _, p in rows if p not in ticked and p.exists()]
            if going and not staying:
                QMessageBox.warning(self, tr("warning"),
                                    tr("keep_one", name=going[0].stem))
                return
            chosen += [path for path in going if path not in chosen]
        if not chosen:
            return
        if QMessageBox.question(self, tr("confirm"),
                                tr("confirm_trash", count=len(chosen))) != QMessageBox.Yes:
            return
        # Never delete for good: if the trash fails, the file stays
        failed = [p for p in chosen if not QFile(str(p)).moveToTrash()]
        message = tr("trashed", count=len(chosen) - len(failed))
        if failed:
            message += "\n" + tr("trash_failed", count=len(failed))
        QMessageBox.information(self, tr("duplicates"), message)
        self.accept()
