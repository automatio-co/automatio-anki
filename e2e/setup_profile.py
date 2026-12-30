"""Makes the profile "test" ahead of time, so Anki asks no first-run questions."""

import sys

from aqt.profiles import ProfileManager

manager = ProfileManager(ProfileManager.get_created_base_folder(sys.argv[1]))
manager.setupMeta()
manager.meta["defaultLang"] = "en_US"
manager.meta["firstRun"] = False
manager.create("test")
manager.load("test")
manager.save()
