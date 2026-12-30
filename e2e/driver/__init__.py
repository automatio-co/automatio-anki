"""Runs inside real Anki in CI: fills two notes through the Browser menu and writes down what happened."""

import json
import os
import traceback

from aqt import dialogs, gui_hooks, mw
from aqt.qt import QTimer

OUT = os.environ["E2E_OUT"]


def finish(result):
    with open(os.path.join(OUT, "result.json"), "w") as out:
        json.dump(result, out)
    mw.close()


def guard(step):
    def run():
        try:
            step()
        except Exception:
            finish({"error": traceback.format_exc()})

    return run


def start():
    addon = __import__("automatio")
    addon_client = __import__("automatio.client", fromlist=["client"])
    addon_client.BASE_URL = "http://127.0.0.1:8765/api/v1"
    deck = mw.col.decks.id("Default")
    ids = []
    for word in ("chien", "chat"):
        note = mw.col.new_note(mw.col.models.by_name("Basic"))
        note["Front"] = word
        mw.col.add_note(note, deck)
        ids.append(note.id)
    mw.addonManager.writeConfig(
        "automatio", {"api_key": "not-a-key", "mode": "task", "request": "Use {Front} in a sentence", "target": "Back"}
    )
    browser = dialogs.open("Browser", mw)

    def use():
        browser.table.select_all()
        actions = [a for a in browser.form.menu_Notes.actions() if a.text().startswith("Fill a field with Automatio")]
        assert len(actions) == 1, "the menu item is missing"

        def press_ok():
            dialog = mw.app.activeModalWidget()
            dialog.grab().save(os.path.join(OUT, "dialog.png"))
            dialog.accept()

        QTimer.singleShot(1000, guard(press_ok))
        actions[0].trigger()

        def check():
            browser.grab().save(os.path.join(OUT, "browser.png"))
            backs = [mw.col.get_note(i)["Back"] for i in ids]
            finish({"backs": backs, "version": addon.__name__})

        QTimer.singleShot(6000, guard(check))

    QTimer.singleShot(2000, guard(use))


gui_hooks.main_window_did_init.append(guard(start))
