from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_accessibility_landmarks_and_live_regions():
    html = (ROOT / "app/templates/index.html").read_text()
    assert 'class="skip-link"' in html
    assert 'aria-label="Primary navigation"' in html
    assert 'aria-live="polite"' in html
    assert '<dialog' in html


def test_reduced_motion_and_focus_styles():
    css = (ROOT / "app/static/styles.css").read_text()
    assert "prefers-reduced-motion" in css
    assert ":focus-visible" in css


def test_frontend_avoids_inline_script():
    html = (ROOT / "app/templates/index.html").read_text()
    assert "<script>" not in html
    assert 'src="/static/app.js"' in html
