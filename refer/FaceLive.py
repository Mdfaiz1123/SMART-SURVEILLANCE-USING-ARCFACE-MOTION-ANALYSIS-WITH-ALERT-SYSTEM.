import cv2
import numpy as np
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
# 3) LOAD KNOWN FACE
# =========================
known_img = cv2.imread("Static/Face/san.png")
known_faces = app.get(known_img)

if len(known_faces) == 0:
    print("❌ No face detected in authorized.jpg")
    exit()

known_embedding = known_faces[0].embedding
known_embedding = known_embedding / np.linalg.norm(known_embedding)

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
BLINK_COUNT_REQUIRED = 1

blink_count = 0
liveness_verified = False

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

        if ear < EAR_THRESHOLD:
            blink_count += 1
            cv2.putText(frame, "Blink Detected", (30, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2)

        if blink_count >= BLINK_COUNT_REQUIRED:
            liveness_verified = True

    # ---------- INSIGHTFACE: FACE RECOGNITION ----------
    faces = app.get(frame)

    for face in faces:
        x1, y1, x2, y2 = face.bbox.astype(int)

        current_embedding = face.embedding
        current_embedding = current_embedding / np.linalg.norm(current_embedding)

        similarity = np.dot(known_embedding, current_embedding)
        threshold = 0.45

        if similarity > threshold and liveness_verified:
            name = "Authorized (LIVE)"
            color = (0, 255, 0)
        elif similarity > threshold and not liveness_verified:
            name = "Blink to Verify"
            color = (0, 165, 255)
        else:
            name = "Unknown"
            color = (0, 0, 255)

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, f"{name} ({similarity:.2f})",
                    (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, color, 2)

    # Show liveness status
    status = "Liveness: VERIFIED" if liveness_verified else "Liveness: NOT VERIFIED"
    cv2.putText(frame, status, (30, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                (0, 255, 0) if liveness_verified else (0, 0, 255), 2)

    cv2.imshow("Face Recognition + Blink Liveness", frame)

    # Press 'r' to reset liveness
    if cv2.waitKey(1) & 0xFF == ord("r"):
        blink_count = 0
        liveness_verified = False

    # Press 'q' to quit
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
