import sys

if not __package__:  # started by path, as the Windows start-up entry does
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

if "--wait" in sys.argv:  # the watcher stays small: no window, no model
    from cs2trans.autostart import watch
    watch()
elif "--quit" in sys.argv:  # used by the installer
    from cs2trans.autostart import stop_all
    sys.exit(0 if stop_all() else 1)
elif "--replace" in sys.argv:  # an update of the portable version
    from cs2trans.update import replace
    replace(sys.argv[sys.argv.index("--replace") + 1])
elif "--stop-autostart" in sys.argv:  # used by the uninstaller
    from cs2trans.autostart import enabled, set_enabled
    if enabled():
        set_enabled(False)
else:
    from cs2trans.app import main
    main()
