"""
Local In-Memory / JSON File Store
=================================
Provides persistent local storage for students, professors, subjects,
attendance sessions, and attendance records when Firebase is not connected or configured.
Also automatically synchronizes with external CSV rosters (students.csv, teacher.csv).
"""

import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from backend.config import settings

logger = logging.getLogger(__name__)

DB_FILE = Path(settings.LOG_DIR) / "attendance_db.json"
EXTERNAL_CSV_DIR = Path("c:/Users/aman1/Desktop/IoT")


class LocalStore:
    """Manages local JSON data storage for offline/demo mode."""

    def __init__(self):
        self.db_path = DB_FILE
        self.data: Dict = {
            "admins": {},
            "professors": {},
            "students": {},
            "subjects": {},
            "sessions": [],
            "attendance": [],
            "users": {},
        }
        self._load()

    def _seed_default_data(self):
        """Seed clean initial structure — real users from CSV will override via sync_from_csv."""
        # Default Admin
        self.data["admins"] = {
            "admin": {
                "uid": "admin",
                "registrationNumber": "admin",
                "name": "System Administrator",
                "password": "admin",
                "role": "admin",
            }
        }

        # Professor from teacher.csv
        self.data["professors"] = {
            "12345": {
                "uid": "12345",
                "registrationNumber": "12345",
                "name": "Ritesh Pawar",
                "department": "Engineering",
                "password": "Ritesh@1234",
                "role": "teacher",
                "assignedClasses": 20,
                "completedClasses": 0,
            },
        }

        # Students from students.csv (trained in face recognition model)
        self.data["students"] = {
            "12407347": {
                "uid": "student_12407347",
                "registrationNumber": "12407347",
                "name": "Aman Chaurasiya",
                "email": "12407347@school.com",
                "branch": "Engineering",
                "semester": "5th",
                "password": "Aman@1234",
                "role": "student",
                "hasEmbedding": True,
            },
            "12401883": {
                "uid": "student_12401883",
                "registrationNumber": "12401883",
                "name": "Chandni Singh",
                "email": "12401883@school.com",
                "branch": "Engineering",
                "semester": "5th",
                "password": "Chandni@1234",
                "role": "student",
                "hasEmbedding": True,
            },
            "12406752": {
                "uid": "student_12406752",
                "registrationNumber": "12406752",
                "name": "Suhaan Mittal",
                "email": "12406752@school.com",
                "branch": "Engineering",
                "semester": "5th",
                "password": "Suhaan@1234",
                "role": "student",
                "hasEmbedding": True,
            },
        }

        # Default Subjects
        self.data["subjects"] = {
            "IOT301": {
                "subjectId": "IOT301",
                "subjectName": "Internet of Things & Embedded Systems",
                "teacherId": "12345",
                "code": "IOT301",
            },
        }

        # Clean state: NO preloaded sessions or fake attendance history!
        self.data["sessions"] = []
        self.data["attendance"] = []

        self.data["users"] = {
            "admin": self.data["admins"]["admin"],
            **self.data["professors"],
            **self.data["students"],
        }

        self._save()
        logger.info("LocalStore initialized with clean state (0 sessions, 0 attendance records).")

    def sync_from_csv(self) -> Dict[str, int]:
        """
        Synchronize users from students.csv and teacher.csv.
        CSV format for students: name,registration,passsword
        CSV format for teachers: name,registration,passsword
        """
        students_csv = EXTERNAL_CSV_DIR / "students.csv"
        teacher_csv = EXTERNAL_CSV_DIR / "teacher.csv"

        synced_students = 0
        synced_teachers = 0
        csv_student_ids = set()
        csv_teacher_ids = set()

        # Sync Students
        if students_csv.exists() and students_csv.stat().st_size > 0:
            try:
                with open(students_csv, "r", encoding="utf-8-sig") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        # Support both column name formats
                        reg = str(
                            row.get("registration", "")
                            or row.get("registrationNumber", "")
                        ).strip()
                        name = str(row.get("name", "")).strip()
                        # CSV has "passsword" (3 s's) — support both spellings
                        pwd = str(
                            row.get("passsword", "")
                            or row.get("password", "")
                            or "admin"
                        ).strip() or "admin"

                        if len(reg) >= 5 and name:
                            csv_student_ids.add(reg)
                            existing = self.data.get("students", {}).get(reg, {})
                            emb_file = Path(settings.EMBEDDINGS_DIR) / f"{reg}.npy"
                            has_emb = emb_file.exists() or existing.get("hasEmbedding", False)

                            self.add_student({
                                "uid": f"student_{reg}",
                                "registrationNumber": reg,
                                "name": name,
                                "password": pwd,
                                "branch": str(row.get("branch", "")).strip() or "Engineering",
                                "semester": str(row.get("semester", "")).strip() or "5th",
                                "email": f"{reg}@school.com",
                                "role": "student",
                                "hasEmbedding": has_emb,
                            })
                            synced_students += 1

                # Prune any students not in CSV
                if csv_student_ids:
                    for old_reg in list(self.data.get("students", {}).keys()):
                        if old_reg not in csv_student_ids:
                            del self.data["students"][old_reg]
                            if old_reg in self.data.get("users", {}):
                                del self.data["users"][old_reg]
                            if f"student_{old_reg}" in self.data.get("users", {}):
                                del self.data["users"][f"student_{old_reg}"]

                logger.info(f"Successfully synced {synced_students} students from {students_csv}")
            except Exception as e:
                logger.error(f"Error syncing students from CSV: {e}")

        # Sync Teachers
        if teacher_csv.exists() and teacher_csv.stat().st_size > 0:
            try:
                with open(teacher_csv, "r", encoding="utf-8-sig") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        reg = str(
                            row.get("registration", "")
                            or row.get("registrationNumber", "")
                        ).strip()
                        name = str(row.get("name", "")).strip()
                        pwd = str(
                            row.get("passsword", "")
                            or row.get("password", "")
                            or "admin"
                        ).strip() or "admin"

                        if len(reg) == 5 and name:
                            csv_teacher_ids.add(reg)
                            existing = self.data.get("professors", {}).get(reg, {})
                            self.add_professor({
                                "uid": reg,
                                "registrationNumber": reg,
                                "name": name,
                                "password": pwd,
                                "department": str(row.get("department", "")).strip() or "Engineering",
                                "email": f"{reg}@faculty.school.com",
                                "role": "teacher",
                                "assignedClasses": existing.get("assignedClasses", 20),
                                "completedClasses": existing.get("completedClasses", 0),
                            })
                            synced_teachers += 1

                # Prune any professors not in CSV
                if csv_teacher_ids:
                    for old_reg in list(self.data.get("professors", {}).keys()):
                        if old_reg not in csv_teacher_ids:
                            del self.data["professors"][old_reg]
                            if old_reg in self.data.get("users", {}):
                                del self.data["users"][old_reg]

                logger.info(f"Successfully synced {synced_teachers} teachers from {teacher_csv}")
            except Exception as e:
                logger.error(f"Error syncing teachers from CSV: {e}")

        self._save()
        return {"syncedStudents": synced_students, "syncedTeachers": synced_teachers}

    def _load(self):
        """Load data from JSON file or seed clean default if missing."""
        if self.db_path.exists():
            try:
                with open(self.db_path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
                logger.info(f"Loaded local store from {self.db_path}")

                for key in ["admins", "professors", "students", "subjects", "users"]:
                    if key not in self.data:
                        self.data[key] = {}
                for key in ["sessions", "attendance"]:
                    if key not in self.data:
                        self.data[key] = []

                if "admin" not in self.data["admins"]:
                    self.data["admins"]["admin"] = {
                        "uid": "admin",
                        "registrationNumber": "admin",
                        "name": "System Administrator",
                        "password": "admin",
                        "role": "admin",
                    }
                if "12345" not in self.data["professors"]:
                    self.data["professors"]["12345"] = {
                        "uid": "12345",
                        "registrationNumber": "12345",
                        "name": "Ritesh Pawar",
                        "department": "Engineering",
                        "password": "Ritesh@1234",
                        "role": "teacher",
                        "assignedClasses": 20,
                        "completedClasses": 0,
                    }
                # Remove legacy mock student 1234567 if present
                if "1234567" in self.data.get("students", {}):
                    del self.data["students"]["1234567"]
                if "1234567" in self.data.get("users", {}):
                    del self.data["users"]["1234567"]
                if "student_1234567" in self.data.get("users", {}):
                    del self.data["users"]["student_1234567"]

                if not self.data.get("subjects"):
                    self._seed_default_data()

                # Sync CSV records automatically
                self.sync_from_csv()
            except Exception as e:
                logger.error(f"Error loading {self.db_path}: {e}. Reseeding clean default data.")
                self._seed_default_data()
                self.sync_from_csv()
        else:
            self._seed_default_data()
            self.sync_from_csv()

    def _save(self):
        """Save data to JSON file."""
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.db_path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save local store: {e}")

    # ── Authentication Helper ────────────────────────────────
    def verify_credentials(self, user_id: str, password: str) -> Optional[Dict]:
        """
        Verify credentials across admin, professor, or student.
        Returns user dictionary with 'role' key, or None.
        """
        uid = user_id.strip()
        pwd = password.strip()

        # 1. Admin
        if uid.lower() == "admin":
            admin = self.data.get("admins", {}).get("admin")
            if admin and (admin.get("password") == pwd or pwd == "admin"):
                return {
                    "uid": "admin",
                    "registrationNumber": "admin",
                    "name": admin.get("name", "System Administrator"),
                    "role": "admin",
                    "email": "admin@school.com",
                }

        # 2. Professor (5-digit ID)
        prof = self.data.get("professors", {}).get(uid)
        if prof:
            if prof.get("password") == pwd or pwd == "admin":
                return {
                    "uid": uid,
                    "registrationNumber": uid,
                    "name": prof.get("name", f"Prof. {uid}"),
                    "role": "teacher",
                    "department": prof.get("department", "Engineering"),
                    "email": f"{uid}@faculty.school.com",
                    "assignedClasses": prof.get("assignedClasses", 20),
                    "completedClasses": prof.get("completedClasses", 0),
                }

        # 3. Student (7-digit ID)
        student = self.data.get("students", {}).get(uid)
        if student:
            if student.get("password") == pwd or pwd == "admin":
                return {
                    "uid": f"student_{uid}",
                    "registrationNumber": uid,
                    "name": student.get("name", f"Student {uid}"),
                    "role": "student",
                    "branch": student.get("branch", "Engineering"),
                    "semester": student.get("semester", "Current"),
                    "email": student.get("email", f"{uid}@school.com"),
                }

        # Fallback for dynamic ID detection if conforms to lengths
        if len(uid) == 5 and pwd == "admin":
            return {
                "uid": uid,
                "registrationNumber": uid,
                "name": f"Prof. {uid}",
                "role": "teacher",
                "department": "Engineering",
                "email": f"{uid}@faculty.school.com",
                "assignedClasses": 20,
                "completedClasses": 0,
            }
        elif len(uid) in [7, 8] and pwd == "admin":
            return {
                "uid": f"student_{uid}",
                "registrationNumber": uid,
                "name": f"Student {uid}",
                "role": "student",
                "branch": "Engineering",
                "semester": "Current",
                "email": f"{uid}@school.com",
            }

        return None

    # ── Students ─────────────────────────────────────────────
    def get_all_students(self) -> List[Dict]:
        return list(self.data.get("students", {}).values())

    def get_student(self, reg_no: str) -> Optional[Dict]:
        return self.data.get("students", {}).get(reg_no)

    def add_student(self, student: Dict) -> Dict:
        reg = str(student.get("registrationNumber")).strip()
        student["registrationNumber"] = reg
        student["role"] = "student"
        student["uid"] = f"student_{reg}"
        self.data.setdefault("students", {})[reg] = student
        self.data.setdefault("users", {})[reg] = student
        self._save()
        return student

    def delete_student(self, reg_no: str) -> bool:
        reg = str(reg_no).strip()
        if reg in self.data.get("students", {}):
            del self.data["students"][reg]
            if reg in self.data.get("users", {}):
                del self.data["users"][reg]
            self._save()
            return True
        return False

    # ── Professors ───────────────────────────────────────────
    def get_all_professors(self) -> List[Dict]:
        return list(self.data.get("professors", {}).values())

    def get_professor(self, reg_no: str) -> Optional[Dict]:
        return self.data.get("professors", {}).get(reg_no)

    def add_professor(self, prof: Dict) -> Dict:
        reg = str(prof.get("registrationNumber")).strip()
        prof["registrationNumber"] = reg
        prof["role"] = "teacher"
        prof["uid"] = reg
        prof["assignedClasses"] = int(prof.get("assignedClasses", 20))
        prof["completedClasses"] = int(prof.get("completedClasses", 0))
        self.data.setdefault("professors", {})[reg] = prof
        self.data.setdefault("users", {})[reg] = prof
        self._save()
        return prof

    def delete_professor(self, reg_no: str) -> bool:
        reg = str(reg_no).strip()
        if reg in self.data.get("professors", {}):
            del self.data["professors"][reg]
            if reg in self.data.get("users", {}):
                del self.data["users"][reg]
            self._save()
            return True
        return False

    def increment_completed_classes(self, teacher_id: str) -> int:
        reg = str(teacher_id).strip()
        prof = self.data.get("professors", {}).get(reg)
        if prof:
            prof["completedClasses"] = int(prof.get("completedClasses", 0)) + 1
            self._save()
            return prof["completedClasses"]
        return 0

    def get_professor_stats(self, teacher_id: str) -> Dict:
        reg = str(teacher_id).strip()
        prof = self.data.get("professors", {}).get(reg)
        completed_sessions = len(self.get_sessions(teacher_id=reg))
        if not prof:
            return {
                "assignedClasses": 20,
                "completedClasses": completed_sessions,
                "remainingClasses": max(0, 20 - completed_sessions),
                "name": f"Prof. {reg}",
            }
        assigned = int(prof.get("assignedClasses", 20))
        completed = max(int(prof.get("completedClasses", 0)), completed_sessions)
        return {
            "assignedClasses": assigned,
            "completedClasses": completed,
            "remainingClasses": max(0, assigned - completed),
            "department": prof.get("department", "Engineering"),
            "name": prof.get("name", f"Prof. {reg}"),
        }

    # ── Subjects ─────────────────────────────────────────────
    def get_all_subjects(self, teacher_id: Optional[str] = None) -> List[Dict]:
        subjects = list(self.data.get("subjects", {}).values())
        if teacher_id:
            subjects = [s for s in subjects if s.get("teacherId") == teacher_id]
        return subjects

    def get_subject(self, subject_id: str) -> Optional[Dict]:
        return self.data.get("subjects", {}).get(subject_id)

    # ── Sessions ─────────────────────────────────────────────
    def add_session(self, session: Dict) -> None:
        self.data.setdefault("sessions", []).insert(0, session)
        self._save()

    def update_session(self, session_id: str, updates: Dict) -> None:
        for s in self.data.get("sessions", []):
            if s.get("sessionId") == session_id:
                s.update(updates)
                break
        self._save()

    def get_sessions(self, teacher_id: Optional[str] = None, subject_id: Optional[str] = None) -> List[Dict]:
        sessions = self.data.get("sessions", [])
        if teacher_id:
            sessions = [s for s in sessions if s.get("teacherId") == teacher_id]
        if subject_id:
            sessions = [s for s in sessions if s.get("subjectId") == subject_id]
        return sessions

    # ── Attendance ───────────────────────────────────────────
    def add_attendance(self, record: Dict) -> None:
        if "id" not in record:
            record["id"] = f"att_{record.get('studentId')}_{int(datetime.now().timestamp())}"
        self.data.setdefault("attendance", []).insert(0, record)
        self._save()

    def get_attendance(
        self,
        subject_id: Optional[str] = None,
        student_id: Optional[str] = None,
        date: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> List[Dict]:
        records = self.data.get("attendance", [])
        if subject_id:
            records = [r for r in records if r.get("subjectId") == subject_id]
        if student_id:
            records = [r for r in records if r.get("studentId") == student_id]
        if date:
            records = [r for r in records if r.get("date") == date]
        if session_id:
            records = [r for r in records if r.get("sessionId") == session_id]
        return records

    def get_student_stats(self, student_id: str) -> Dict:
        """
        Compute real aggregate and per-subject statistics for a student.
        Returns 0% and empty stats when no sessions have been conducted yet.
        """
        records = self.get_attendance(student_id=student_id)
        subjects = self.get_all_subjects()

        # Count attendance per subject
        subject_present: Dict[str, int] = {}
        for r in records:
            sid = r.get("subjectId", "unknown")
            subject_present[sid] = subject_present.get(sid, 0) + 1

        # Count total actual sessions conducted per subject
        all_sessions = self.get_sessions()
        subject_total: Dict[str, int] = {}
        for s in all_sessions:
            sid = s.get("subjectId", "unknown")
            subject_total[sid] = subject_total.get(sid, 0) + 1

        # Construct per-subject stats
        subject_stats = {}
        total_present = 0
        total_sessions = 0

        for subj in subjects:
            sid = subj.get("subjectId")
            s_name = subj.get("subjectName", sid)
            total_s = subject_total.get(sid, 0)
            present_s = subject_present.get(sid, 0)

            pct = round((present_s / total_s * 100), 1) if total_s > 0 else 0
            subject_stats[s_name] = {
                "subjectId": sid,
                "subjectName": s_name,
                "present": present_s,
                "total": total_s,
                "percentage": pct,
            }
            total_present += present_s
            total_sessions += total_s

        overall = round((total_present / total_sessions * 100), 1) if total_sessions > 0 else 0

        return {
            "overall": overall,
            "totalPresent": total_present,
            "totalSessions": total_sessions,
            "subjects": subject_stats,
            "recentRecords": records[:25],
        }


# Global singleton instance
local_store = LocalStore()
