from pathlib import Path

path = Path("src/dashboard/app.py")
text = path.read_text(encoding="utf-8")
lines = text.splitlines()

remove_exact = {
    "from __future__ import annotations",
    "from pathlib import Path",
    "import sys",
    "PROJECT_ROOT = Path(__file__).resolve().parents[2]",
    "if str(PROJECT_ROOT) not in sys.path:",
    "    sys.path.insert(0, str(PROJECT_ROOT))",
}

clean = [line for line in lines if line not in remove_exact]

while clean and clean[0].strip() == "":
    clean.pop(0)

header = [
    "from __future__ import annotations",
    "",
    "from pathlib import Path",
    "import sys",
    "",
    "PROJECT_ROOT = Path(__file__).resolve().parents[2]",
    "",
    "if str(PROJECT_ROOT) not in sys.path:",
    "    sys.path.insert(0, str(PROJECT_ROOT))",
    "",
]

path.write_text("\n".join(header + clean) + "\n", encoding="utf-8")
print("Fixed src/dashboard/app.py import order.")
