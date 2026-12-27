"""One-step local viewer: choosing a file starts full-clip analysis."""

import hashlib
import json
from pathlib import Path

import streamlit as st
from pydantic import ValidationError

from scoreux.automatic import analyze_entire_clip
from scoreux.errors import AnalysisError
from scoreux.feedback import build_feedback
from scoreux.model import ROOT
from scoreux.pipeline import load_result
from scoreux.review import build_review, review_text
from scoreux.video import frames
from PIL import Image

st.set_page_config(page_title="SCORE-UX · Your stroke", layout="centered")
st.markdown(
    """<style>
.block-container {max-width:1040px;padding-top:2rem;}
h1 {letter-spacing:-.035em;} h2 {letter-spacing:-.02em;}
button {min-height:44px;}
[data-testid="stMetric"] {background:#fff;border:1px solid #DBEAFE;border-radius:12px;padding:16px;}
[data-testid="stFileUploader"] {margin-bottom:16px;}
@media print { [data-testid="stFileUploader"], button, video {display:none;} }
</style>""",
    unsafe_allow_html=True,
)
st.caption("SCORE-UX / MOVEMENT REVIEW")
st.title("Your stroke, explained.")
st.write("Choose a clip. Get a whole-body replay, clear observations and a practical next step.")
DATA = ROOT / "data"
RESULTS = ROOT / "results"
DATA.mkdir(exist_ok=True)
RESULTS.mkdir(exist_ok=True)


@st.cache_data(show_spinner=False, max_entries=8)
def highlight_image(path, modified, frame_index):
    for frame in frames(Path(path)):
        if frame.index == frame_index:
            return frame.rgb
    return None


def show_result(folder):
    result = load_result(folder)
    feedback = result.feedback or build_feedback(result)
    review = build_review(result, feedback)
    inventory = DATA / "prepared/development_clips.json"
    if inventory.exists():
        catalog = json.loads(inventory.read_text())
        known = next(
            (entry for entry in catalog if entry.get("clip_sha256") == result.input_sha256), None
        )
        if known and known.get("playback") == "slow_motion_as_downloaded":
            st.caption(
                "SLOW-MOTION SOURCE · Times refer to playback, not real-world movement duration."
            )
    if result.config.clip_role == "synthetic_test":
        st.warning("Synthetic test input — not a real tennis review.")
    st.success("Review ready · Entire clip analyzed · Saved on this computer")
    st.header(review["headline"])
    st.write(review["summary"])
    c1, c2, c3 = st.columns(3)
    c1.metric("Clip reviewed", f"{result.video.duration_s:.1f} s")
    c2.metric("Movement measurements available", f"{review['visible_measurements']} / 7")
    c3.metric("Processing time", f"{result.processing_seconds:.0f} s")
    st.subheader("Watch your movement")
    st.video(str(folder / result.artifacts["annotated"]))
    st.caption(
        "Stabilized body tracking · Green: tracked · Amber: uncertain · Displayed times follow the uploaded video"
    )
    event = review["selected_sequence"]
    if event:
        st.subheader("Your movement stages · estimated")
        st.caption(
            "Automatically estimated from body pose. These are not verified contact or stroke labels."
        )
        path = folder / result.artifacts["annotated"]
        for row in (event["stages"][:2], event["stages"][2:]):
            columns = st.columns(2)
            for col, stage in zip(columns, row):
                with col:
                    st.markdown("**" + stage["label"] + "**")
                    st.caption(f"Estimated {stage['start_s']:.2f}–{stage['end_s']:.2f}s")
                    key = stage["key_frame"]
                    index = next(
                        i
                        for i, o in enumerate(result.observations)
                        if o.frame_index == key["frame_index"]
                    )
                    picture = highlight_image(str(path), path.stat().st_mtime_ns, index)
                    if picture is not None:
                        st.image(
                            Image.fromarray(picture),
                            caption=f"{key['timestamp_s']:.2f}s · frame {key['frame_index']}",
                        )
        st.caption("Contact: unconfirmed — ball and racket contact are not tracked.")
    st.subheader("What the video shows")
    for n, item in enumerate(review["observations"], 1):
        with st.container(border=True):
            st.markdown(f"**{n:02d} · {item['title']}**")
            st.write(item["text"])
            st.caption(f"Evidence: {item['timestamp_s']:.2f}s · frame {item['frame_index']}")
    if not review["observations"]:
        st.info(review["summary"])
    st.caption(
        "Findings refer to the selected estimated loading and upward-action stages. Recovery extrema are excluded; angles are observations, not technique targets."
    )
    practice = review["practice"]
    with st.container(border=True):
        st.subheader(practice["title"])
        st.write(practice["why"])
        st.markdown("**Movement cue**")
        st.write(practice["cue"])
        for n, step in enumerate(practice["steps"], 1):
            st.write(f"{n}. {step}")
        st.caption(practice["context"])
    st.caption(review["tracking_note"])
    st.caption(review["boundary"])
    if feedback["resources"]:
        with st.expander("Supporting lessons"):
            for resource in feedback["resources"]:
                st.markdown(f"[{resource['title']}]({resource['url']})")
            st.caption("Optional external resources require internet. Your video stays local.")
    st.download_button(
        "Save this review", review_text(review), file_name="scoreux-review.txt", mime="text/plain"
    )
    with st.expander("Original video & measurement details"):
        st.download_button(
            "Save stage report JSON",
            json.dumps(review, indent=2),
            file_name="scoreux-stage-review.json",
            mime="application/json",
        )
        st.video(str(folder / result.artifacts["original"]))
        st.dataframe(
            [
                {
                    "Measurement": m["label"],
                    "Tracking coverage": f"{m['coverage']:.0%}",
                    "Observed 2D range": f"{m['min_deg']:.0f}–{m['max_deg']:.0f}°"
                    if "min_deg" in m
                    else "Withheld",
                }
                for m in feedback["measurements"]
            ],
            hide_index=True,
        )
        st.caption(
            "Shoulder/hip line angles can wrap at ±90° and change with the camera view. They do not measure true body rotation."
        )
        st.write(feedback["stroke"]["method"])
        st.json(
            {
                "stroke_evidence": feedback["stroke"]["evidence"],
                "input_sha256": result.input_sha256,
                "model_sha256": result.model["sha256"],
                "app_version": result.app_version,
                "review_version": review["review_version"],
            }
        )
        st.download_button(
            "Save analysis JSON",
            (folder / "result.json").read_bytes(),
            file_name=folder.name + ".json",
            mime="application/json",
        )
        st.download_button(
            "Save measurements CSV",
            (folder / result.artifacts.get("whole_body", "measurements.csv")).read_bytes(),
            file_name=folder.name + ".csv",
            mime="text/csv",
        )


uploaded = st.file_uploader("Choose your tennis video", type=["mp4", "mov", "mkv", "avi", "webm"])
try:
    if uploaded is not None:
        buffer = uploaded.getbuffer()
        digest = hashlib.sha256(buffer).hexdigest()
        path = DATA / (digest + Path(uploaded.name).suffix.lower())
        if not path.exists():
            temporary = path.with_suffix(".partial")
            temporary.write_bytes(buffer)
            temporary.replace(path)
        with st.spinner("Analyzing the entire video and preparing your feedback…"):
            progress = st.progress(0.0)
            folder = analyze_entire_clip(path, RESULTS, progress=progress.progress)
            progress.empty()
        show_result(folder)
    elif st.query_params.get("demo") == "flat-side":
        sample = DATA / "prepared/dev_flat_side_slow/clip.mp4"
        if not sample.exists():
            st.info("The local demo clip is unavailable. Choose a video above.")
        else:
            st.caption(
                "DEMO · Pre-recorded development footage · Flat serve source label · Not a live camera session"
            )
            with st.spinner("Opening the saved demonstration…"):
                folder = analyze_entire_clip(sample, RESULTS)
            show_result(folder)
    else:
        st.info(
            "Choose one complete stroke with the full body and racket visible. Analysis starts automatically."
        )
        st.caption("One player · Fixed camera · Up to 2 minutes / 500 MB · Local processing")
except (AnalysisError, ValidationError, OSError) as exc:
    st.error(str(exc))
    if isinstance(exc, AnalysisError):
        st.caption("Diagnostic: " + exc.code)
