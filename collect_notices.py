"""Copy installed package licensing files and record dependency versions."""
from importlib.metadata import distributions
from pathlib import Path
import shutil
import sys

destination = Path(sys.argv[1])
destination.mkdir(parents=True, exist_ok=True)
versions = []
for dist in distributions():
    name = dist.metadata["Name"]
    versions.append(f"{name}=={dist.version}")
    for file in dist.files or []:
        if not any(word in file.name.lower() for word in ("license", "licence", "copying", "notice")):
            continue
        if not any(part.endswith(".dist-info") or part.lower() == "licenses" for part in file.parts):
            continue
        source = dist.locate_file(file)
        if source.is_file():
            target = destination / name / Path(*file.parts[-3:])
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
(destination / "versions.txt").write_text("\n".join(sorted(versions)) + "\n", encoding="utf-8")
