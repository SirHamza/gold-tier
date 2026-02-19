"""filesystem_watcher.py — Watches a drop folder for new files"""
import os
import shutil
from pathlib import Path
from datetime import datetime

DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"


class DropFolderHandler:
    """Watchdog event handler for file drop folder."""

    def __init__(self, vault_path: str):
        self.needs_action = Path(vault_path) / "Needs_Action"
        self.needs_action.mkdir(parents=True, exist_ok=True)

    def on_created(self, event):
        if event.is_directory:
            return
        source = Path(event.src_path)
        dest = self.needs_action / f"FILE_{source.name}"
        if not DRY_RUN:
            shutil.copy2(source, dest)
            self._create_metadata(source, dest)
        else:
            print(f"[DRY RUN] Would copy {source.name} -> Needs_Action")

    def _create_metadata(self, source: Path, dest: Path):
        meta_path = dest.with_suffix(".md")
        meta_path.write_text(
            f"""---
type: file_drop
original_name: {source.name}
size: {source.stat().st_size}
received: {datetime.now().isoformat()}
status: pending
---

New file dropped for processing.

## Suggested Actions
- [ ] Review file contents
- [ ] Take appropriate action
- [ ] Move to /Done when complete
""",
            encoding="utf-8",
        )


def start_watcher(watch_dir: str, vault_path: str):
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler

    class Handler(FileSystemEventHandler):
        def __init__(self):
            self.handler = DropFolderHandler(vault_path)

        def on_created(self, event):
            self.handler.on_created(event)

    observer = Observer()
    observer.schedule(Handler(), watch_dir, recursive=False)
    observer.start()
    print(f"Watching: {watch_dir}")
    try:
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


if __name__ == "__main__":
    import sys
    watch = sys.argv[1] if len(sys.argv) > 1 else "../AI_Employee_Vault/Inbox"
    vault = sys.argv[2] if len(sys.argv) > 2 else "../AI_Employee_Vault"
    start_watcher(watch, vault)
