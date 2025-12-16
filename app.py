import streamlit as st
import cv2
import mediapipe as mp
from pose_engine import PoseEngine
from rule_engine import bicep_rules, squat_rules, pushup_rules
from feedback import summarize

mp_pose = mp.solutions.pose.PoseLandmark
mp_draw = mp.solutions.drawing_utils


# ---------------- UI ----------------
st.set_page_config(page_title="Exercise Form Checker", layout="wide")
st.title("Exercise pose feedback")

mode = st.radio("Select Mode", ["Upload Video", "Live Camera"])
exercise = st.selectbox("Select Exercise", ["Bicep Curl", "Squat", "Push-Up"])
stop_session = st.button("🛑 Stop Session")

engine = PoseEngine()
frame_window = st.image([])
feedback_box = st.empty()


# ---------------- SESSION STATE ----------------
if "rep_state" not in st.session_state:
    st.session_state.rep_state = "UP"

if "rep_min_angle" not in st.session_state:
    st.session_state.rep_min_angle = 180

if "rep_max_angle" not in st.session_state:
    st.session_state.rep_max_angle = 0

if "rep_summary" not in st.session_state:
    st.session_state.rep_summary = {
        "total_reps": 0,
        "correct_reps": 0,
        "incorrect_reps": 0
    }

if "session_ended" not in st.session_state:
    st.session_state.session_ended = False



cap = None
if mode == "Upload Video":
    file = st.file_uploader("Upload exercise video", type=["mp4"])
    if file:
        with open("temp.mp4", "wb") as f:
            f.write(file.read())
        cap = cv2.VideoCapture("temp.mp4")
else:
    cap = cv2.VideoCapture(0)



if cap:
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret or stop_session:
            st.session_state.session_ended = True
            break

        results = engine.process(frame)
        status, details = "No person detected", []

        if results.pose_landmarks:
            lm = results.pose_landmarks.landmark

            
            if exercise == "Bicep Curl":
                elbow_angle, issues = bicep_rules(lm, mp_pose)

                
                st.session_state.rep_min_angle = min(
                    st.session_state.rep_min_angle, elbow_angle
                )
                st.session_state.rep_max_angle = max(
                    st.session_state.rep_max_angle, elbow_angle
                )

                
                if elbow_angle < 60 and st.session_state.rep_state == "UP":
                    st.session_state.rep_state = "DOWN"
                    st.session_state.rep_min_angle = 180
                    st.session_state.rep_max_angle = 0

                # End curl → rep completed
                elif elbow_angle > 150 and st.session_state.rep_state == "DOWN":
                    st.session_state.rep_state = "UP"
                    st.session_state.rep_summary["total_reps"] += 1

                    # ✅ YOUR RULE
                    if (
                        st.session_state.rep_min_angle < 60 and
                        st.session_state.rep_max_angle > 150
                    ):
                        st.session_state.rep_summary["correct_reps"] += 1
                    else:
                        st.session_state.rep_summary["incorrect_reps"] += 1

                    st.session_state.rep_min_angle = 180
                    st.session_state.rep_max_angle = 0

            
            elif exercise == "Squat":
                knee_angle, issues = squat_rules(lm, mp_pose)

                st.session_state.rep_min_angle = min(
                    st.session_state.rep_min_angle, knee_angle
                )

                if knee_angle < 100 and st.session_state.rep_state == "UP":
                    st.session_state.rep_state = "DOWN"
                    st.session_state.rep_min_angle = 180

                elif knee_angle > 160 and st.session_state.rep_state == "DOWN":
                    st.session_state.rep_state = "UP"
                    st.session_state.rep_summary["total_reps"] += 1

                    if st.session_state.rep_min_angle < 100:
                        st.session_state.rep_summary["correct_reps"] += 1
                    else:
                        st.session_state.rep_summary["incorrect_reps"] += 1

            
            else:  # PUSH-UP
                elbow_angle, issues = pushup_rules(lm, mp_pose)

                shoulder = lm[mp_pose.RIGHT_SHOULDER]
                hip = lm[mp_pose.RIGHT_HIP]
                ankle = lm[mp_pose.RIGHT_ANKLE]

                # Body alignment error (should be close to straight line)
                body_bend = abs(
                    (shoulder.y - hip.y) - (hip.y - ankle.y)
                )

                # Track worst values during the rep
                st.session_state.rep_min_angle = min(
                    st.session_state.rep_min_angle, elbow_angle
                )

                if "rep_max_body_bend" not in st.session_state:
                    st.session_state.rep_max_body_bend = 0

                st.session_state.rep_max_body_bend = max(
                    st.session_state.rep_max_body_bend, body_bend
                )

                # Going down
                if elbow_angle < 100 and st.session_state.rep_state == "UP":
                    st.session_state.rep_state = "DOWN"
                    st.session_state.rep_min_angle = 180
                    st.session_state.rep_max_body_bend = 0

                # Coming up → rep completed
                elif elbow_angle > 160 and st.session_state.rep_state == "DOWN":
                    st.session_state.rep_state = "UP"
                    st.session_state.rep_summary["total_reps"] += 1

                    # ✅ Correct push-up conditions (REALISTIC)
                    if (
                        st.session_state.rep_min_angle < 100 and
                        st.session_state.rep_max_body_bend < 0.25
                    ):
                        st.session_state.rep_summary["correct_reps"] += 1
                    else:
                        st.session_state.rep_summary["incorrect_reps"] += 1

                    st.session_state.rep_min_angle = 180
                    st.session_state.rep_max_body_bend = 0



            status, details = summarize(issues)

            mp_draw.draw_landmarks(
                frame,
                results.pose_landmarks,
                mp.solutions.pose.POSE_CONNECTIONS
            )

        frame_window.image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        feedback_box.markdown(
            f"### {status}\n" + "\n".join(f"- {i}" for i in details)
        )

    cap.release()


# ---------------- SUMMARY TABLE ----------------
if st.session_state.session_ended:
    st.subheader("📊 Session Feedback Summary (Rep Level)")

    total = st.session_state.rep_summary["total_reps"]
    correct = st.session_state.rep_summary["correct_reps"]
    incorrect = st.session_state.rep_summary["incorrect_reps"]
    accuracy = (correct / total * 100) if total > 0 else 0

    st.table({
        "Metric": [
            "Total Reps",
            "Correct Reps",
            "Incorrect Reps",
            "Accuracy (%)"
        ],
        "Value": [
            total,
            correct,
            incorrect,
            f"{accuracy:.1f}"
        ]
    })
