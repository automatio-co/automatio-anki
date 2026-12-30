"""Automatio for Anki: fill a field of the selected notes with an AI agent, a web search or a page's text."""

from aqt import gui_hooks, mw
from aqt.operations import CollectionOp
from aqt.qt import QAction, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, qconnect
from aqt.utils import showInfo, showWarning, tooltip

from .client import KEYS_URL, AutomatioError, Client
from .fill import MODES, fill

LABELS = {
    "task": "Ask the agent",
    "search": "Search the web (top 3 links)",
    "read": "Read a web page (the request is an address)",
}


class FillDialog(QDialog):
    def __init__(self, parent, field_names, config):
        super().__init__(parent)
        self.setWindowTitle("Fill a field with Automatio")
        form = QFormLayout(self)
        self.key = QLineEdit(config.get("api_key", ""))
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("API key", self.key)
        hint = QLabel(f'<a href="{KEYS_URL}">Make a key</a>. Each note costs credits.')
        hint.setOpenExternalLinks(True)
        form.addRow("", hint)
        self.mode = QComboBox()
        for mode in MODES:
            self.mode.addItem(LABELS[mode], mode)
        self.mode.setCurrentIndex(MODES.index(config.get("mode", "task")))
        form.addRow("What to do", self.mode)
        self.template = QLineEdit(config.get("request", ""))
        self.template.setPlaceholderText("Write one short example sentence with {Front}")
        form.addRow("Request", self.template)
        form.addRow("", QLabel("{Field name} is replaced by that field of each note."))
        self.target = QComboBox()
        self.target.addItems(field_names)
        if config.get("target") in field_names:
            self.target.setCurrentText(config["target"])
        form.addRow("Write into", self.target)
        self.only_empty = QComboBox()
        self.only_empty.addItems(["Only where the field is empty", "Replace what is there"])
        form.addRow("", self.only_empty)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        qconnect(buttons.accepted, self.accept)
        qconnect(buttons.rejected, self.reject)
        form.addRow(buttons)


def run(browser):
    note_ids = browser.selected_notes()
    if not note_ids:
        showInfo("Select one or more notes first.", parent=browser)
        return
    field_names = list(mw.col.get_note(note_ids[0]).keys())
    config = mw.addonManager.getConfig(__name__) or {}
    dialog = FillDialog(browser, field_names, config)
    if not dialog.exec():
        return
    mode = dialog.mode.currentData()
    template = dialog.template.text()
    target = dialog.target.currentText()
    only_empty = dialog.only_empty.currentIndex() == 0
    config.update(api_key=dialog.key.text().strip(), mode=mode, request=template, target=target)
    mw.addonManager.writeConfig(__name__, config)
    errors = []

    def op(col):
        client = Client(config["api_key"])
        undo = col.add_custom_undo_entry("Fill with Automatio")
        for done, note_id in enumerate(note_ids):
            if mw.progress.want_cancel():
                break
            mw.taskman.run_on_main(
                lambda done=done: mw.progress.update(label=f"Automatio: note {done + 1} of {len(note_ids)}")
            )
            note = col.get_note(note_id)
            if target not in note or (only_empty and note[target].strip()):
                continue
            try:
                note[target] = fill(client, mode, template, dict(note.items()), cancelled=mw.progress.want_cancel)
            except (AutomatioError, KeyError, ValueError) as error:
                errors.append(str(error).strip("'\""))
                # A refused call would be refused for every note: stop at the first one.
                if isinstance(error, AutomatioError):
                    break
                continue
            col.update_note(note)
            col.merge_undo_entries(undo)
        return col.merge_undo_entries(undo)

    def done(_):
        if errors:
            showWarning("\n".join(sorted(set(errors))), parent=browser)
        else:
            tooltip("Done. Check what was written: an AI can be wrong.", parent=browser)

    CollectionOp(parent=browser, op=op).success(done).with_progress("Automatio is working...").run_in_background()


def add_menu(browser):
    action = QAction("Fill a field with Automatio...", browser)
    qconnect(action.triggered, lambda: run(browser))
    browser.form.menu_Notes.addSeparator()
    browser.form.menu_Notes.addAction(action)


gui_hooks.browser_menus_did_init.append(add_menu)
