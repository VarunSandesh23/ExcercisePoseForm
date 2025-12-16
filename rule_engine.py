from utils import angle, vertical_diff

def bicep_rules(lm, P):
    s, e, w = lm[P.RIGHT_SHOULDER], lm[P.RIGHT_ELBOW], lm[P.RIGHT_WRIST]
    elbow_angle = angle([s.x,s.y],[e.x,e.y],[w.x,w.y])
    issues = []
    if elbow_angle < 55:
        issues.append("Good contraction")
    elif elbow_angle > 150:
        issues.append("Arm fully extended")
    else:
        issues.append("Incomplete curl")
    return elbow_angle, issues

def squat_rules(lm, P):
    h, k, a = lm[P.RIGHT_HIP], lm[P.RIGHT_KNEE], lm[P.RIGHT_ANKLE]
    knee_angle = angle([h.x,h.y],[k.x,k.y],[a.x,a.y])
    issues = []
    if knee_angle < 100:
        issues.append("Good squat depth")
    else:
        issues.append("Squat deeper")
    if h.y < k.y:
        issues.append("Hip not low enough")
    return knee_angle, issues



def pushup_rules(lm, P):
    shoulder = lm[P.RIGHT_SHOULDER]
    elbow = lm[P.RIGHT_ELBOW]
    wrist = lm[P.RIGHT_WRIST]
    hip = lm[P.RIGHT_HIP]
    ankle = lm[P.RIGHT_ANKLE]

    # ✅ Correct elbow angle
    elbow_angle = angle(
        [shoulder.x, shoulder.y],
        [elbow.x, elbow.y],
        [wrist.x, wrist.y]
    )

    issues = []

    # Depth feedback (frame-level only)
    if elbow_angle < 100:
        issues.append("Good depth")
    else:
        issues.append("Go lower")

    # Body alignment check (shoulder–hip–ankle)
    body_bend = abs(
        (shoulder.y - hip.y) - (hip.y - ankle.y)
    )

    if body_bend > 0.25:
        issues.append("Body not straight")

    return elbow_angle, issues

