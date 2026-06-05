import cv2
import numpy as np
import os
import insightface
from insightface.app import FaceAnalysis

# ----------- NEW MEDIAPIPE API -------------
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
# ------------------------------------------

# =========================
# 1) INIT INSIGHTFACE
# =========================
app = FaceAnalysis(name="buffalo_l")   # High accuracy model
app.prepare(ctx_id=0, det_size=(640, 640))

# =========================
# 2) INIT MEDIAPIPE FACE LANDMARKER (0.10.31)
# =========================
base_options = python.BaseOptions(model_asset_path="face_landmarker.task")
options = vision.FaceLandmarkerOptions(
    base_options=base_options,
    output_face_blendshapes=False,
    output_facial_transformation_matrixes=False,
    num_faces=1
)
landmarker = vision.FaceLandmarker.create_from_options(options)

# =========================
# 3) LOAD MULTIPLE KNOWN FACES FROM FOLDER
# =========================
KNOWN_FACES_DIR = "Static/Face"

known_embeddings = []
known_names = []

# ----- NEW: Better name formatting -----
def format_name(name):
    name = name.replace("_", " ")
    return name.title()
# ---------------------------------------

print("🔄 Loading known faces...")

for filename in os.listdir(KNOWN_FACES_DIR):
    if filename.lower().endswith((".jpg", ".png", ".jpeg")):
        path = os.path.join(KNOWN_FACES_DIR, filename)
        img = cv2.imread(path)

        faces = app.get(img)

        if len(faces) == 0:
            print(f"⚠️ No face detected in {filename} — skipped")
            continue

        embedding = faces[0].embedding
        embedding = embedding / np.linalg.norm(embedding)

        raw_name = os.path.splitext(filename)[0]
        name = format_name(raw_name)   # ✅ Improved name

        known_embeddings.append(embedding)
        known_names.append(name)

        print(f"✅ Loaded: {name}")

if len(known_embeddings) == 0:
    print("❌ No valid faces found in known_faces folder!")
    exit()

known_embeddings = np.array(known_embeddings)

# =========================
# 4) EYE BLINK (EAR) FUNCTION
# =========================
def calculate_ear(eye_points):
    v1 = np.linalg.norm(eye_points[1] - eye_points[5])
    v2 = np.linalg.norm(eye_points[2] - eye_points[4])
    h = np.linalg.norm(eye_points[0] - eye_points[3])
    ear = (v1 + v2) / (2.0 * h)
    return ear

# MediaPipe landmark indices for eyes
LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]

EAR_THRESHOLD = 0.22
BLINK_COUNT_REQUIRED = 2   # Strict 2 blinks

blink_count = 0
liveness_verified = False
eye_closed = False   # Track eye state

# =========================
# 5) START WEBCAM
# =========================
cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    h, w, _ = frame.shape

    # ---------- MEDIA PIPE: LANDMARK DETECTION ----------
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

    results = landmarker.detect(mp_image)

    if results.face_landmarks:
        landmarks = results.face_landmarks[0]

        left_eye = np.array(
            [(landmarks[i].x * w, landmarks[i].y * h) for i in LEFT_EYE]
        )
        right_eye = np.array(
            [(landmarks[i].x * w, landmarks[i].y * h) for i in RIGHT_EYE]
        )

        left_ear = calculate_ear(left_eye)
        right_ear = calculate_ear(right_eye)
        ear = (left_ear + right_ear) / 2.0

        # -------- STRICT 2-BLINK LOGIC --------
        if ear < EAR_THRESHOLD and not eye_closed:
            eye_closed = True   # Eye just closed

        elif ear >= EAR_THRESHOLD and eye_closed:
            blink_count += 1    # Eye opened again → VALID BLINK
            eye_closed = False
            cv2.putText(frame, f"Valid Blink {blink_count}/2",
                        (30, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2)

        if blink_count >= BLINK_COUNT_REQUIRED:
            liveness_verified = True

    # ---------- INSIGHTFACE: FACE RECOGNITION ----------
    faces = app.get(frame)

    for face in faces:
        x1, y1, x2, y2 = face.bbox.astype(int)

        current_embedding = face.embedding
        current_embedding = current_embedding / np.linalg.norm(current_embedding)

        # Compute similarity with all known faces
        similarities = np.dot(known_embeddings, current_embedding)

        best_match_index = np.argmax(similarities)
        best_similarity = similarities[best_match_index]
        best_name = known_names[best_match_index]

        threshold = 0.45

        # ----- IMPROVED OUTPUT LABELS -----
        if best_similarity > threshold and liveness_verified:
            label = f"✓ {best_name} — Live Verified"
            color = (0, 255, 0)

        elif best_similarity > threshold and not liveness_verified:
            label = f"⌛ {best_name} — Blink 2 times"
            color = (0, 165, 255)

        else:
            label = "⚠ Unknown Person"
            color = (0, 0, 255)
        # ----------------------------------

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        # ----- Better text display -----
        cv2.putText(frame,
                    f"{label} | Score: {best_similarity:.2f}",
                    (x1, y1 - 12),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, color, 2)
        # ------------------------------

    # Show liveness status
    status = "Liveness: VERIFIED" if liveness_verified else f"Liveness: {blink_count}/2"
    cv2.putText(frame, status, (30, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                (0, 255, 0) if liveness_verified else (0, 0, 255), 2)

    cv2.imshow("Face Recognition + 2-Blink Liveness (Multi-User)", frame)

    # Press 'r' to reset liveness
    if cv2.waitKey(1) & 0xFF == ord("r"):
        blink_count = 0
        liveness_verified = False
        eye_closed = False

    # Press 'q' to quit
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
