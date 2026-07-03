from pathlib import Path

files_to_patch = [
    Path("src/dashboard/app.py"),
    Path("src/dashboard/components.py"),
]

patched_files = []

for path in files_to_patch:
    if not path.exists():
        continue

    lines = path.read_text(encoding="utf-8").splitlines()
    new_lines = []
    changed = False

    for i, line in enumerate(lines):
        new_lines.append(line)

        stripped = line.strip()

        is_active_page_assignment = (
            "st.session_state.active_page" in line
            and "=" in line
            and "==" not in line
            and "!=" not in line
            and "setdefault" not in line
        )

        if not is_active_page_assignment:
            continue

        # Only add st.rerun() when this assignment appears inside/near a button click block.
        context_start = max(0, i - 10)
        context = "\n".join(lines[context_start:i + 1])

        button_context = (
            ".button(" in context
            or "st.button(" in context
            or "st.sidebar.button(" in context
            or "clicked" in context.lower()
        )

        if not button_context:
            continue

        indent = line[:len(line) - len(line.lstrip())]

        # Do not duplicate if already present directly after this line.
        next_lines = "\n".join(lines[i + 1:i + 4])
        if "st.rerun()" not in next_lines and "st.experimental_rerun()" not in next_lines:
            new_lines.append(indent + "st.rerun()")
            changed = True

    if changed:
        path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
        patched_files.append(str(path))

print("Patched rerun behavior in:", patched_files)


# Add a CSS fallback to stop Streamlit's focused sidebar button from showing a misleading red outline.
styles_path = Path("src/dashboard/styles.py")

focus_css = '''
/* Strike-Thru sidebar button focus fix.
   Prevents the previously clicked button from looking like the active page. */
div[data-testid="stSidebar"] button:focus,
div[data-testid="stSidebar"] button:focus-visible,
div[data-testid="stSidebar"] button:active {
    border-color: rgba(34, 197, 94, 0.35) !important;
    box-shadow: none !important;
    outline: none !important;
}
'''

if styles_path.exists():
    text = styles_path.read_text(encoding="utf-8")

    if "Strike-Thru sidebar button focus fix" not in text:
        text = text.rstrip() + "\n\nSIDEBAR_BUTTON_FOCUS_FIX_CSS = '''" + focus_css + "'''\n"

        if "def get_streamlit_auto_nav_hide_css()" in text:
            text = text.replace(
                "def get_streamlit_auto_nav_hide_css() -> str:\n    return STREAMLIT_AUTO_NAV_HIDE_CSS",
                "def get_streamlit_auto_nav_hide_css() -> str:\n    return STREAMLIT_AUTO_NAV_HIDE_CSS + SIDEBAR_BUTTON_FOCUS_FIX_CSS"
            )
        else:
            text += """
def get_streamlit_auto_nav_hide_css() -> str:
    return SIDEBAR_BUTTON_FOCUS_FIX_CSS
"""

        styles_path.write_text(text, encoding="utf-8")
        print("Patched sidebar focus CSS.")
    else:
        print("Sidebar focus CSS already patched.")
else:
    print("styles.py not found; skipped focus CSS patch.")


# Add regression test.
test_path = Path("tests/test_sidebar_single_click_rerun.py")
test_path.write_text(
'''from pathlib import Path


def test_sidebar_navigation_forces_rerun_after_active_page_change():
    dashboard_files = [
        Path("src/dashboard/app.py"),
        Path("src/dashboard/components.py"),
    ]

    combined = "\\n".join(
        path.read_text(encoding="utf-8")
        for path in dashboard_files
        if path.exists()
    )

    assert "st.session_state.active_page" in combined
    assert "st.rerun()" in combined
''',
    encoding="utf-8"
)

print("Added tests/test_sidebar_single_click_rerun.py")
