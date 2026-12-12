"""Contract & hygiene tests for the Brutalist WebGL Forensics Web UI assets."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "src" / "app" / "static"

REQUIRED_STATIC_FILES = (
    "index.html",
    "404.html",
    "favicon.ico",
    "css/app.css",
    "js/webgl-orb.js",
    "js/audio-recorder.js",
    "js/charts.js",
    "js/app.js",
    "assets/logo.svg",
    "assets/favicon-32x32.png",
    "assets/apple-touch-icon.png",
    "assets/card_01_zalo_opus.png",
    "assets/card_02_amrnb_cutoff.png",
)

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def test_required_web_ui_assets_exist_and_pngs_valid():
    """All static HTML/CSS/JS modules and the 3 forensic PNG cards exist on disk."""
    for rel_path in REQUIRED_STATIC_FILES:
        full_path = STATIC_DIR / rel_path
        assert full_path.is_file(), f"Missing required static Web UI asset: {rel_path}"
        assert full_path.stat().st_size > 0, f"Empty static Web UI asset: {rel_path}"

    for png_name in (
        "assets/favicon-32x32.png",
        "assets/apple-touch-icon.png",
        "assets/card_01_zalo_opus.png",
        "assets/card_02_amrnb_cutoff.png",
    ):
        header = (STATIC_DIR / png_name).read_bytes()[:8]
        assert header == PNG_SIGNATURE, f"Invalid PNG header in {png_name}"


def test_gradio_and_legacy_playground_completely_removed():
    """Legacy Gradio UI, playground.html, and gradio dependency must be absent."""
    assert not (ROOT / "src" / "app" / "ui.py").exists()
    assert not (STATIC_DIR / "playground.html").exists()

    req_lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    active_reqs = [
        line.strip().lower()
        for line in req_lines
        if line.strip() and not line.strip().startswith("#")
    ]
    assert not any("gradio" in line for line in active_reqs), (
        "gradio dependency must be removed from requirements.txt"
    )
    assert any("pydub" in line for line in active_reqs), (
        "pydub must be in requirements.txt so OmniVoice CFM loads inside Docker"
    )
    assert (ROOT / "run.bat").is_file(), "run.bat launcher for local CUDA execution must exist"


def test_web_ui_wires_predict_hides_live_clone_and_case3():
    """Web UI wires /api/v1/predict, hides Live Cloning & CASE 03 on the main WebGL UI, and has zero mocks."""
    index_html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    app_js = (STATIC_DIR / "js" / "app.js").read_text(encoding="utf-8")
    combined_ui = f"{index_html}\n{app_js}"

    assert "<!DOCTYPE html>" in index_html
    assert "XÁC THỰC GIỌNG NÓI" in index_html
    for script_name in ("webgl-orb.js", "audio-recorder.js", "charts.js", "app.js"):
        assert script_name in index_html, f"index.html must load {script_name}"

    assert "/api/v1/predict" in combined_ui

    # Live cloning and CASE 03 must be hidden from WebGL main UI & overlay
    import re
    assert re.search(r'id="btn-hero-clone"[^>]*\bhidden\b', index_html), "Hero live clone CTA must be hidden"
    assert re.search(r'id="case-03-card"[^>]*\bhidden\b', index_html), "CASE 03 card must be hidden on main page"
    assert re.search(r'id="tab-btn-clone"[^>]*\bhidden\b', index_html), "Tab 02 live clone button must be hidden"
    assert re.search(r'id="tab-panel-clone"[^>]*\bhidden\b', index_html), "Tab 02 live clone panel must be hidden"
    assert re.search(r'id="btn-footer-clone"[^>]*\bhidden\b', index_html), "Footer live clone CTA must be hidden"

    # Zero mock functions or leftover Google placeholder image URLs across frontend sources
    frontend_files = [
        STATIC_DIR / "index.html",
        STATIC_DIR / "404.html",
        STATIC_DIR / "css" / "app.css",
        STATIC_DIR / "js" / "webgl-orb.js",
        STATIC_DIR / "js" / "audio-recorder.js",
        STATIC_DIR / "js" / "charts.js",
        STATIC_DIR / "js" / "app.js",
    ]
    for path in frontend_files:
        text = path.read_text(encoding="utf-8")
        assert "mockAnalyzeAudio" not in text, f"Found mockAnalyzeAudio in {path.name}"
        assert "lh3.googleusercontent.com" not in text, (
            f"Found external placeholder image URL in {path.name}"
        )


def test_webgl_404_error_page_matches_brutalist_design():
    """Custom 404/403 error page shares the Brutalist WebGL Obsidian Orb aesthetic and links home."""
    err_html = (STATIC_DIR / "404.html").read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in err_html
    assert "vtv-webgl-canvas" in err_html
    assert "/static/js/webgl-orb.js" in err_html
    assert "/static/css/app.css" in err_html
    assert "#df0042" in err_html
    assert 'href="/"' in err_html
    assert "{{STATUS_CODE}}" in err_html


def test_forensic_overlay_scroll_alignment():
    """Overlay prevents Lenis wheel hijacking, drops clone download button, and uses custom branding."""
    index_html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    assert "data-lenis-prevent" in index_html
    assert "btn-download-clone" not in index_html
    assert 'rel="icon" type="image/svg+xml" href="/static/assets/logo.svg"' in index_html
    assert 'href="/favicon.ico"' in index_html


def test_public_vercel_deploy_artifacts_and_lockdown():
    """Vercel static config, runtime API_BASE resolution, GSAP hidden-card filter, and clone-label removal work together."""
    import json

    config_js = STATIC_DIR / "js" / "config.js"
    assert config_js.is_file()
    assert "VTV_API_BASE" in config_js.read_text(encoding="utf-8")

    vercel_json_path = ROOT / "vercel.json"
    assert vercel_json_path.is_file()
    vercel_cfg = json.loads(vercel_json_path.read_text(encoding="utf-8"))
    assert vercel_cfg["outputDirectory"] == "src/app/static"
    assert any(
        r.get("source") == "/static/:path*" and r.get("destination") == "/:path*"
        for r in vercel_cfg.get("rewrites", [])
    )
    assert "config.js" in vercel_cfg.get("buildCommand", "")

    index_html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    idx_cfg = index_html.find("/static/js/config.js")
    idx_app = index_html.find("/static/js/app.js")
    assert idx_cfg != -1 and idx_app != -1 and idx_cfg < idx_app, "config.js must load before app.js"
    assert 'aria-label="Phòng Lab Thẩm Định Giọng Nói VieTrueVoice"' in index_html

    app_js = (STATIC_DIR / "js" / "app.js").read_text(encoding="utf-8")
    assert ".vtv-stack-card:not([hidden])" in app_js
    assert "window.VTV_API_BASE" in app_js
    assert "resolveSampleUrl" in app_js
    assert "sample_bonafide_vivos.wav" in index_html
    assert "sample_bonafide_vivos.wav" in app_js
    assert "spk0004" not in index_html.lower() and "spk_0004" not in index_html.lower()
    assert "spk0004" not in app_js.lower() and "spk_0004" not in app_js.lower()

    err_html = (STATIC_DIR / "404.html").read_text(encoding="utf-8")
    assert "/static/js/config.js" in err_html
    assert "{{STATUS_CODE}}" in err_html

