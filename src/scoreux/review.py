"""Stage-aware observations with provisional, evidence-linked practice guidance."""

from .phases import estimate_sequences

REVIEW_VERSION = "2.0"


def build_review(result, feedback):
    synthetic = result.config.clip_role == "synthetic_test"
    stages = estimate_sequences(result)
    # Choose the longest complete pose sequence, not the most extreme joint angle.
    chosen = (
        max(stages, key=lambda e: e["stages"][-1]["end_s"] - e["stages"][0]["start_s"])
        if stages
        else None
    )
    findings = []
    if chosen:
        reach = chosen["reach"]
        leg = chosen["leg"]
        if leg:
            side = leg["metric"].split("_")[0]
            load = leg["loading"]
            findings.append(
                {
                    "title": "Leg bend during estimated loading",
                    "text": f"Your visible {side} knee was bent about {load['value_deg']:.0f}° at {load['timestamp_s']:.2f}s, before the estimated upward swing.",
                    **load,
                    "metric": leg["metric"],
                    "stage": "Loading",
                }
            )
            if leg["reach"]:
                at = leg["reach"]
                change = load["value_deg"] - at["value_deg"]
                description = (
                    "stayed similar"
                    if abs(change) < 5
                    else "became straighter"
                    if change > 0
                    else "became more bent"
                )
                findings.append(
                    {
                        "title": "Leg position through the upward action",
                        "text": f"The same knee {description}: {load['value_deg']:.0f}° during estimated loading → {at['value_deg']:.0f}° at the overhead-reach marker ({at['timestamp_s']:.2f}s).",
                        **at,
                        "metric": leg["metric"],
                        "stage": "Upward swing",
                    }
                )
        findings.append(
            {
                "title": "Arm position at overhead reach",
                "text": f"The estimated {chosen['arm_side_estimate']} swing-arm elbow showed about {chosen['elbow_at_reach']:.0f}° of bend at {reach['timestamp_s']:.2f}s. This marks body movement, not confirmed racket–ball contact.",
                **reach,
                "metric": chosen["arm_side_estimate"] + "_elbow",
                "value_deg": chosen["elbow_at_reach"],
                "stage": "Upward swing",
            }
        )
    elif feedback["stroke"]["evidence"] and not synthetic:
        e = feedback["stroke"]["evidence"][0]
        findings.append(
            {
                "title": "Overhead movement visible; stages unresolved",
                "text": f"An arm rose above shoulder level around {e['timestamp_s']:.2f}s, but a complete ordered sequence could not be established reliably. Stage-specific angle findings are withheld.",
                **e,
                "metric": None,
            }
        )
    good = sum(m["coverage"] >= 0.7 for m in feedback["measurements"])
    weak = [m["label"] for m in feedback["measurements"] if m["coverage"] < 0.7]
    if chosen:
        headline = "Your serve-like movement, step by step"
        summary = f"{len(stages)} complete pose sequence(s) estimated. The review below follows one automatically selected sequence. Repeated footage may include replays of the same stroke."
        if chosen["leg"] and chosen["leg"]["reach"]:
            leg = chosen["leg"]
            load = leg["loading"]
            reach = leg["reach"]
            reason = f"In this sequence, the observed knee bend changed from {load['value_deg']:.0f}° at {load['timestamp_s']:.2f}s to {reach['value_deg']:.0f}° at {reach['timestamp_s']:.2f}s. Use those two moments to review the transition, rather than copying a target angle."
        else:
            reason = "The arm sequence was visible, but loading-stage leg measurements were unreliable. Focus this review on the overall movement sequence."
        practice = {
            "title": "Practice focus: connect loading to the upward swing",
            "why": reason,
            "context": "Provisional practice cue based on estimated movement stages; this is not a diagnosed technical fault. No ideal knee or elbow angle is prescribed.",
            "cue": "Rehearse one comfortable, continuous throwing-style service action. Let preparation flow into the upward swing without forcing extra knee bend.",
            "steps": [
                "Make three slow, comfortable shadow serves, moving continuously from preparation through the upward action.",
                "Add the toss and hit five serves at an easy pace, keeping the same simple movement cue.",
                "Record from the same tripod position. Compare the loading and upward-action frames across repetitions; ask a coach to review timing if the transition feels awkward.",
            ],
            "source": "https://www.usta.com/en/home/improve/tips-and-instruction/national/learning-the-basics--serve.html",
        }
    else:
        headline = (
            "We need a clearer complete sequence" if not synthetic else "Synthetic test complete"
        )
        summary = "The clip was processed. Preparation, loading, upward swing and recovery could not all be estimated reliably, so phase-specific coaching is withheld."
        practice = {
            "title": "Next recording: capture the complete action",
            "why": "A complete ordered movement sequence is required before comparing loading with the upward swing.",
            "context": "Recording guidance; no technique correction is supported by this clip.",
            "cue": "Keep the full body and racket visible before, during and after one complete stroke.",
            "steps": [
                "Use a fixed tripod and good lighting.",
                "Begin recording before preparation and continue through recovery.",
                "Record at normal speed without edits or camera changes.",
            ],
            "source": None,
        }
    if not chosen and not synthetic and good >= 4:
        headline = "Body tracked; movement stages unresolved"
        summary = "Several body measurements were captured, but this movement did not match the current stage estimator reliably. This is an analysis limitation, not a judgment that the stroke is incorrect."
        practice = {
            "title": "Next step: review the sequence with a coach",
            "why": "The available body tracking does not establish a complete phase sequence or a specific technical fault.",
            "context": "Manual review is needed before giving a personalized correction. More visible landmarks do not prove better technique.",
            "cue": "Use the replay to review the movement; do not change technique just to match this estimator.",
            "steps": [
                "Review the complete action from preparation through recovery.",
                "Ask a coach to mark the movement stages and identify a specific issue, if one is present.",
                "Keep any before/after comparison separate from tracking coverage; coverage measures visibility, not playing quality.",
            ],
            "source": None,
        }
    return {
        "review_version": REVIEW_VERSION,
        "input_sha256": result.input_sha256,
        "source_app_version": result.app_version,
        "headline": headline,
        "summary": summary,
        "observations": findings,
        "visible_measurements": good,
        "measurement_count": 7,
        "sequences": stages,
        "selected_sequence": chosen,
        "tracking_note": (
            "Some movements were hidden or uncertain: "
            + ", ".join(weak)
            + ". Unreliable values are withheld."
            if weak
            else "All seven measurements have sufficient overall tracking coverage; individual stage observations still use per-frame validity checks."
        ),
        "highlight": next(
            (f for f in findings if f.get("stage") == "Loading"), findings[0] if findings else None
        ),
        "practice": practice,
        "boundary": "Pose-based stage estimates, not validated stroke classification. Contact is unconfirmed. Angles are 2D projections; personalized fault diagnosis still requires validation.",
    }


def review_text(review):
    lines = ["SCORE-UX — YOUR MOVEMENT REVIEW", review["headline"], review["summary"], ""]
    event = review["selected_sequence"]
    if event:
        for stage in event["stages"]:
            lines.append(
                f"Estimated {stage['label']}: {stage['start_s']:.2f}–{stage['end_s']:.2f}s; evidence frame {stage['key_frame']['frame_index']}"
            )
        lines.extend(["Contact: unconfirmed.", ""])
    for item in review["observations"]:
        lines.extend([item["title"], item["text"], f"Source frame: {item['frame_index']}", ""])
    p = review["practice"]
    lines.extend([p["title"], p["why"], p["context"], p["cue"]])
    lines.extend(f"{i}. {step}" for i, step in enumerate(p["steps"], 1))
    lines.extend(
        [
            "",
            review["tracking_note"],
            review["boundary"],
            f"Input SHA-256: {review['input_sha256']}",
            f"Review version: {review['review_version']}",
        ]
    )
    return "\n".join(lines)
