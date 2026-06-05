import cv2
import numpy as np
import insightface
from insightface.app import FaceAnalysis

# -----------------------------
# Initialize InsightFace
# -----------------------------
app = FaceAnalysis(name="buffalo_l")   # High accuracy model
app.prepare(ctx_id=0, det_size=(640, 640))

# -----------------------------
# Load and encode known face
# -----------------------------
known_img = cv2.imread("Static/Face/san.png")
known_faces = app.get(known_img)

if len(known_faces) == 0:
    print("No face detected in authorized image!")
    exit()

known_embedding = known_faces[0].embedding

# Normalize embedding
known_embedding = known_embedding / np.linalg.norm(known_embedding)

# -----------------------------
# Start webcam
# -----------------------------
cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    faces = app.get(frame)

    for face in faces:
        x1, y1, x2, y2 = face.bbox.astype(int)

        # Normalize current face embedding
        current_embedding = face.embedding
        current_embedding = current_embedding / np.linalg.norm(current_embedding)

        # Compute cosine similarity
        similarity = np.dot(known_embedding, current_embedding)

        # Threshold for recognition (tune if needed)
        threshold = 0.45

        if similarity > threshold:
            name = "Authorized Person"
            color = (0, 255, 0)
        else:
            name = "Unknown"
            color = (0, 0, 255)

        # Draw bounding box
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        # Show name & similarity score
        cv2.putText(frame, f"{name} ({similarity:.2f})",
                    (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, color, 2)

    cv2.imshow("ArcFace Recognition", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
