"""Automated Playwright demo video recorder & screenshot capturer for TrialMatch Clinical.

Records a smooth 1920x1080 walkthrough against the live UI (http://127.0.0.1:5173/)
connected to live Dockerized Neo4j + Milvus, captures crisp keyframes for the presentation
decks, and transcodes the recording to H.264 MP4 via ffmpeg.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = ROOT / "docs" / "demo"
SHOTS_DIR = DEMO_DIR / "screenshots"
APP_URL = "http://127.0.0.1:5173/"


def pause(ms: int = 1200) -> None:
    time.sleep(ms / 1000.0)


def shot(page: Page, name: str) -> None:
    path = SHOTS_DIR / f"{name}.png"
    page.screenshot(path=str(path), full_page=False)
    print(f"[SHOT] {path.name}")


def safe_click(locator, timeout: int = 10000) -> bool:
    try:
        locator.first.wait_for(state="visible", timeout=timeout)
        locator.first.click()
        return True
    except Exception as exc:
        print(f"[WARN] safe_click skipped: {exc}")
        return False


def main() -> int:
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    raw_video_dir = DEMO_DIR / "raw_video"
    if raw_video_dir.exists():
        shutil.rmtree(raw_video_dir)
    raw_video_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1600, "height": 900},
            record_video_dir=str(raw_video_dir),
            record_video_size={"width": 1600, "height": 900},
        )
        page = context.new_page()
        page.set_default_timeout(30000)

        print("1. Opening Trials Directory...")
        page.goto(APP_URL, wait_until="networkidle")
        page.wait_for_selector("text=NCT07158489")
        pause(1800)
        shot(page, "01_trials_directory")

        print("2. Clicking Interpret on NCT07158489 (streaming overlay)...")
        nct_card = page.locator("article", has_text="NCT07158489").first
        nct_card.get_by_role("button", name="Interpret").click()
        # Capture mid-stream overlay screenshot
        pause(1100)
        if page.locator("text=Statement Breakdown").count() > 0 or page.locator("text=Extracting").count() > 0 or page.locator("text=Classifying").count() > 0:
            shot(page, "02_streaming_interpret_overlay")
        # Wait for overlay to finish & Trial Interpretation tab to appear
        page.wait_for_selector("text=1. Original Protocol Statements", timeout=90000)
        pause(1600)
        shot(page, "03_doctor_trial_interpretation")

        print("3. Expanding original protocol text & toggling Exclusion...")
        safe_click(page.locator("button", has_text="1. Original Protocol Statements"))
        pause(1000)
        safe_click(page.locator("button", has_text="Exclusion"))
        pause(1200)
        # Click an exclusion criterion row
        safe_click(page.locator("button", has_text="brain").first)
        pause(1200)
        shot(page, "04_doctor_exclusion_editor")

        print("4. Switching back to Trials & clicking Screen Cohort on NCT07158489...")
        safe_click(page.locator("nav button", has_text="Trials"))
        pause(800)
        nct_card = page.locator("article", has_text="NCT07158489").first
        nct_card.get_by_role("button", name="Screen Cohort").click()
        page.wait_for_selector("text=PT-2003", timeout=90000)
        pause(1800)
        shot(page, "05_doctor_nsclc_cohort")

        print("5. Opening PT-2003 Isabella Rossi (Brain Metastases Excluded)...")
        pt_row = page.locator("tr", has_text="PT-2003").first
        safe_click(pt_row.get_by_role("button"))
        pause(1500)
        safe_click(page.locator("button", has_text="Exclusion").first)
        pause(800)
        safe_click(page.locator("button", has_text="brain").first)
        pause(1400)
        shot(page, "06_doctor_patient_criteria_evidence")

        print("6. Opening inline PDF viewer modal...")
        if safe_click(page.get_by_role("button", name="View PDF")):
            pause(2200)
            shot(page, "07_inline_pdf_viewer")
            page.keyboard.press("Escape")
            pause(800)

        print("7. Opening enriched Medical Record Summary (EHR Profile)...")
        safe_click(page.locator("button", has_text="Medical Record Summary"))
        pause(1600)
        shot(page, "08_doctor_enriched_ehr_profile")
        page.evaluate("window.scrollBy(0, 420)")
        pause(1200)
        page.evaluate("window.scrollTo(0, 0)")
        pause(600)

        print("8. Screening NCT05123456 for Cross-Source Conflict showcase (PT-1005)...")
        safe_click(page.locator("nav button", has_text="Trials"))
        pause(800)
        t2dm_card = page.locator("article", has_text="NCT05123456").first
        t2dm_card.get_by_role("button", name="Screen Cohort").click()
        page.wait_for_selector("text=PT-1005", timeout=90000)
        pause(1600)
        shot(page, "09_doctor_t2dm_conflict_cohort")

        pt_conflict = page.locator("tr", has_text="PT-1005").first
        safe_click(pt_conflict.get_by_role("button"))
        pause(1400)
        safe_click(page.locator("button", has_text="HbA1c").first)
        pause(1500)
        shot(page, "10_doctor_conflict_callout")

        print("9. Switching role to Admin / Developer View...")
        safe_click(page.locator("header button", has_text="Dr. E. Vance"))
        pause(700)
        safe_click(page.locator("button", has_text="Admin / Developer View"))
        pause(1400)

        print("10. Admin — Patients & Pipeline...")
        safe_click(page.locator("nav button", has_text="Patients & Pipeline"))
        pause(1500)
        shot(page, "11_admin_pipeline_overview")

        print("11. Admin — Criteria & Routing...")
        safe_click(page.locator("nav button", has_text="Criteria & Routing"))
        pause(1400)
        safe_click(page.locator("tr", has_text="HbA1c").first)
        pause(1400)
        shot(page, "12_admin_criteria_routing")

        print("12. Admin — Patient Details (Reconciliation)...")
        safe_click(page.locator("nav button", has_text="Patient Details"))
        pause(1400)
        safe_click(page.locator("button", has_text="HbA1c").first)
        pause(1500)
        shot(page, "13_admin_patient_reconciliation")

        print("13. Admin — Deployment & Stack...")
        safe_click(page.locator("nav button", has_text="Deployment & Stack"))
        pause(1600)
        shot(page, "14_admin_deployment_stack")

        print("14. Admin — Evals & Logs...")
        safe_click(page.locator("nav button", has_text="Evals & Logs"))
        pause(1600)
        shot(page, "15_admin_evals_logs")

        context.close()
        browser.close()

    # Locate recorded .webm and transcode to crisp H.264 MP4
    webm_files = list(raw_video_dir.glob("*.webm"))
    if not webm_files:
        print("ERROR: No recorded .webm video found!")
        return 1
    src_webm = webm_files[0]
    out_webm = DEMO_DIR / "TrialMatch_Clinical_Demo.webm"
    out_mp4 = DEMO_DIR / "TrialMatch_Clinical_Demo.mp4"
    shutil.copy2(src_webm, out_webm)

    cmd = [
        "ffmpeg", "-y", "-i", str(out_webm),
        "-c:v", "libx264", "-preset", "medium", "-crf", "22",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(out_mp4),
    ]
    print("Transcoding to MP4 via ffmpeg...")
    subprocess.run(cmd, check=True)
    shutil.rmtree(raw_video_dir, ignore_errors=True)
    print(f"DONE! Video saved to:\n  {out_mp4}\n  ({out_mp4.stat().st_size / (1024 * 1024):.2f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
