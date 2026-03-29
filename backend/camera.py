import cv2
import face_recognition
import numpy as np
import os
import threading
import platform
from database import SessionLocal
import crud, models
import time

class VideoCamera:
    def __init__(self):
        source = os.getenv("CAMERA_SOURCE", "0")
        backend = os.getenv("CAMERA_BACKEND", "").strip().lower()
        self.video = self._open_capture(source, backend)
        self.known_face_encodings = []
        self.known_face_names = []
        self.last_seen = {}
        self.current_state = {}
        self.absent_threshold_sec = int(os.getenv("ABSENT_THRESHOLD_SEC", "30"))
        self.load_known_faces()
        self._watcher_thread = threading.Thread(target=self._watcher_loop, daemon=True)
        self._watcher_thread.start()

    def __del__(self):
        self.video.release()

    def _open_capture(self, source: str, backend: str):
        cap = None
        src = source.strip()
        if backend == "avfoundation" or (backend == "" and platform.system() == "Darwin"):
            api = cv2.CAP_AVFOUNDATION
        elif backend == "default" or backend == "":
            api = cv2.CAP_ANY
        else:
            api = cv2.CAP_ANY

        if src.isdigit():
            cap = cv2.VideoCapture(int(src), api)
        else:
            cap = cv2.VideoCapture(src)

        if cap is not None and cap.isOpened():
            return cap

        if src.isdigit():
            for i in [0, 1, 2]:
                cap2 = cv2.VideoCapture(i, api)
                if cap2 is not None and cap2.isOpened():
                    return cap2

        return cap if cap is not None else cv2.VideoCapture(0, api)

    def load_known_faces(self):
        db = SessionLocal()
        employees = crud.get_employees(db)
        db.close()
        
        self.known_face_encodings = []
        self.known_face_names = []
        
        for employee in employees:
            if employee.image_path and os.path.exists(employee.image_path):
                image = face_recognition.load_image_file(employee.image_path)
                encodings = face_recognition.face_encodings(image)
                if encodings:
                    self.known_face_encodings.append(encodings[0])
                    self.known_face_names.append(employee.name)

    def get_frame(self):
        success, frame = self.video.read()
        if not success:
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(frame, "Kamera Tidak Terdeteksi", (100, 240), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            ret, jpeg = cv2.imencode('.jpg', frame)
            return jpeg.tobytes()

        # Resize frame for faster processing
        small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
        rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

        # Find all the faces and face encodings in the current frame of video
        face_locations = face_recognition.face_locations(rgb_small_frame)
        face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

        face_names = []
        now = time.time()
        for face_encoding in face_encodings:
            name = "Unknown"

            if self.known_face_encodings:
                matches = face_recognition.compare_faces(self.known_face_encodings, face_encoding)
                face_distances = face_recognition.face_distance(self.known_face_encodings, face_encoding)
                if len(face_distances) > 0:
                    best_match_index = np.argmin(face_distances)
                    if matches[best_match_index]:
                        name = self.known_face_names[best_match_index]

            face_names.append(name)
            
            if name != "Unknown":
                self.last_seen[name] = now
                self._set_state(name, "in_room")

        # Display the results
        for (top, right, bottom, left), name in zip(face_locations, face_names):
            # Scale back up face locations since the frame we detected in was scaled to 1/4 size
            top *= 4
            right *= 4
            bottom *= 4
            left *= 4

            # Draw a box around the face
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)

            # Draw a label with a name below the face
            cv2.rectangle(frame, (left, bottom - 35), (right, bottom), (0, 0, 255), cv2.FILLED)
            font = cv2.FONT_HERSHEY_DUPLEX
            cv2.putText(frame, name, (left + 6, bottom - 6), font, 1.0, (255, 255, 255), 1)

        ret, jpeg = cv2.imencode('.jpg', frame)
        return jpeg.tobytes()

    def _watcher_loop(self):
        while True:
            try:
                self._mark_absent()
            finally:
                time.sleep(2)

    def _mark_absent(self):
        now = time.time()
        for name, state in list(self.current_state.items()):
            if state != "in_room":
                continue
            last = self.last_seen.get(name)
            if last is None:
                continue
            if now - last > self.absent_threshold_sec:
                self._set_state(name, "out_room")

    def _set_state(self, name: str, state: str):
        prev = self.current_state.get(name)
        if prev == state:
            return
        self.current_state[name] = state
        self._log_presence(name, state)

    def _log_presence(self, name: str, status: str):
        db = SessionLocal()
        employee = crud.get_employee_by_name(db, name)
        if employee:
            import schemas
            log_data = schemas.PresenceLogCreate(employee_id=employee.id, status=status)
            crud.create_presence_log(db, log_data)
        db.close()

    def get_status_snapshot(self):
        db = SessionLocal()
        employees = crud.get_employees(db)
        db.close()
        out = []
        for emp in employees:
            name = emp.name
            out.append(
                {
                    "employee_id": emp.id,
                    "name": name,
                    "status": self.current_state.get(name, "out_room"),
                    "last_seen_ts": self.last_seen.get(name),
                }
            )
        return out

camera = None

def get_camera():
    global camera
    if camera is None:
        camera = VideoCamera()
    return camera
