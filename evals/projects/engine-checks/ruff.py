from pathlib import Path

Path("executed.marker").write_text("project code was imported", encoding="utf-8")
print("[]")
