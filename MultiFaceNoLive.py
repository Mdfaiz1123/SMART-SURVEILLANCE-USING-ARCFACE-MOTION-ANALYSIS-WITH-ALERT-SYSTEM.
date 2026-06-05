import cv2
import numpy as np
import os
import insightface
from insightface.app import FaceAnalysis
import mysql.connector
import datetime
import time
import random
# =========================
# 1) INIT INSIGHTFACE
# =========================
app = FaceAnalysis(name="buffalo_l")   # High accuracy model
app.prepare(ctx_id=0, det_size=(640, 640))

# =========================
# 2) LOAD MULTIPLE KNOWN FACES FROM FOLDER
# =========================
KNOWN_FACES_DIR = "Static/Face"

known_embeddings = []
known_names = []

# ----- Better name formatting -----
def format_name(name):
    name = name.replace("_", " ")
    return name.title()
# ----------------------------------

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

def sendmsg(targetno,message):
    import requests
    requests.post(
        "http://sms.creativepoint.in/api/push.json?apikey=6555c521622c1&route=transsms&sender=FSSMSS&mobileno=" + targetno + "&text=Dear customer your msg is " + message + "  Sent By FSMSG FSSMSS")



# =========================
# 3) START WEBCAM
# =========================
cap = cv2.VideoCapture(0)
flage = 0
while True:
    flage = flage + 1
    print(flage)
    ret, frame = cap.read()
    if not ret:
        break

    # ---------- FACE RECOGNITION ----------
    faces = app.get(frame)

    for face in faces:
        x1, y1, x2, y2 = face.bbox.astype(int)

        current_embedding = face.embedding
        current_embedding = current_embedding / np.linalg.norm(current_embedding)

        # Compare with all known faces
        similarities = np.dot(known_embeddings, current_embedding)

        best_match_index = np.argmax(similarities)
        best_similarity = similarities[best_match_index]
        best_name = known_names[best_match_index]

        threshold = 0.45

        # ----- IMPROVED OUTPUT LABELS -----
        if best_similarity > threshold:
            label = f"✓ {best_name}"
            color = (0, 255, 0)

            if flage > 2000:
                ts = time.time()
                date = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d')
                timeStamp = datetime.datetime.fromtimestamp(ts).strftime('%H:%M:%S')
                conn = mysql.connector.connect(user='root', password='', host='localhost', database='1smartcrimenalpy')
                cursor = conn.cursor()
                cursor.execute("select * from regtb where userName='" + str(best_name) + "'  ")
                data = cursor.fetchone()
                if data:
                    print("Criminal Face Found")

                    import winsound

                    filename = 'alert.wav'
                    # winsound.PlaySound(filename, winsound.SND_FILENAME)
                    fnew = random.randint(111, 999)

                    outFileName = 'static/upload/' + str(fnew) + best_name + '.jpg'

                    # outFileName = 'static/out.jpg'

                    cv2.imwrite(outFileName, frame)

                    import smtplib
                    from email.mime.multipart import MIMEMultipart
                    from email.mime.text import MIMEText
                    from email.mime.base import MIMEBase
                    from email import encoders

                    fromaddr = "projectmailm@gmail.com"
                    toaddr = "sangeeth5535@gmail.com"

                    # instance of MIMEMultipart
                    msg = MIMEMultipart()

                    # storing the senders email address
                    msg['From'] = fromaddr

                    # storing the receivers email address
                    msg['To'] = toaddr

                    # storing the subject
                    msg['Subject'] = "Alert"

                    # string to store the body of the mail
                    body = "Criminal Face Found Name : " + best_name + " Date : " + str(date) + "Time:" + str(timeStamp)

                    # attach the body with the msg instance
                    msg.attach(MIMEText(body, 'plain'))

                    # open the file to be sent
                    # filename = "out.png"
                    attachment = open(outFileName, "rb")

                    # instance of MIMEBase and named as p
                    p = MIMEBase('application', 'octet-stream')

                    # To change the payload into encoded form
                    p.set_payload((attachment).read())

                    # encode into base64
                    encoders.encode_base64(p)

                    p.add_header('Content-Disposition', "attachment; filename= %s" % outFileName)

                    # attach the instance 'p' to instance 'msg'
                    msg.attach(p)

                    # creates SMTP session
                    s = smtplib.SMTP('smtp.gmail.com', 587)

                    # start TLS for security
                    s.starttls()

                    # Authentication

                    s.login(fromaddr, "qmgn xecl bkqv musr")

                    # Converts the Multipart msg into a string
                    text = msg.as_string()

                    # sending the mail
                    s.sendmail(fromaddr, toaddr, text)

                    # terminating the session
                    s.quit()

                    conn = mysql.connector.connect(user='root', password='', host='localhost',
                                                   database='1smartcrimenalpy')
                    cursor = conn.cursor()
                    cursor.execute(
                        "insert into entrytb values('','" + str(best_name) + "','" + str(date) + "','" + str(
                            timeStamp) + "','Entry')")
                    conn.commit()
                    conn.close()

                    cap.release()
                    cv2.destroyAllWindows()


        else:
            label = "Unknown Person"
            color = (0, 0, 255)

            if flage > 2000:
                sendmsg("9486365535", "Face Decect!")

                import winsound

                filename11 = 'alert.wav'
                winsound.PlaySound(filename11, winsound.SND_FILENAME)

                outFileName = 'static/out.jpg'
                cv2.imwrite(outFileName, frame)

                import smtplib
                from email.mime.multipart import MIMEMultipart
                from email.mime.text import MIMEText
                from email.mime.base import MIMEBase
                from email import encoders

                fromaddr = "projectmailm@gmail.com"
                toaddr = "sangeeth5535@gmail.com"

                # instance of MIMEMultipart
                msg = MIMEMultipart()

                # storing the senders email address
                msg['From'] = fromaddr

                # storing the receivers email address
                msg['To'] = toaddr

                # storing the subject
                msg['Subject'] = "Face Detection"

                # string to store the body of the mail
                body = "Unknown Person"

                # attach the body with the msg instance
                msg.attach(MIMEText(body, 'plain'))

                # open the file to be sent

                attachment = open(outFileName, "rb")

                # instance of MIMEBase and named as p
                p = MIMEBase('application', 'octet-stream')

                # To change the payload into encoded form
                p.set_payload((attachment).read())

                # encode into base64
                encoders.encode_base64(p)

                p.add_header('Content-Disposition', "attachment; filename= %s" % filename)

                # attach the instance 'p' to instance 'msg'
                msg.attach(p)

                # creates SMTP session
                s = smtplib.SMTP('smtp.gmail.com', 587)

                # start TLS for security
                s.starttls()

                # Authentication
                s.login(fromaddr, "kkvz xxke jmeb pcyb")

                # Converts the Multipart msg into a string
                text = msg.as_string()

                # sending the mail
                s.sendmail(fromaddr, toaddr, text)

                # terminating the session
                s.quit()

                cap.release()
                cv2.destroyAllWindows()





        # ----------------------------------

        # Draw box
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        # ----- Better text display -----
        cv2.putText(frame,
                    f"{label} | Score: {best_similarity:.2f}",
                    (x1, y1 - 12),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, color, 2)
        # ------------------------------

    cv2.imshow("Face Recognition (Multi-User)", frame)

    # Press 'q' to quit
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
