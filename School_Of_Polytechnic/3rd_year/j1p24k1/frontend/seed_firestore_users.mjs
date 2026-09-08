import fs from 'fs';
import path from 'path';
import { initializeApp } from 'firebase/app';
import { getFirestore, doc, setDoc, deleteDoc, collection, getDocs } from 'firebase/firestore';

const firebaseConfig = {
  apiKey: "AIzaSyAJ1-NIBeGMg0R2Uv1DnmFRH_84g7bJhj8",
  authDomain: "smart-attendance-system-fd24c.firebaseapp.com",
  projectId: "smart-attendance-system-fd24c",
  storageBucket: "smart-attendance-system-fd24c.firebasestorage.app",
  messagingSenderId: "1014574098517",
  appId: "1:1014574098517:web:236435c050b1255a5f0cdc",
  measurementId: "G-X3QSFV02RN"
};

const app = initializeApp(firebaseConfig);
const db = getFirestore(app);

function parseCSV(filePath) {
  const content = fs.readFileSync(filePath, 'utf-8').trim();
  const lines = content.split(/\r?\n/).filter(line => line.trim().length > 0);
  if (lines.length <= 1) return [];
  const headers = lines[0].split(',').map(h => h.trim());
  return lines.slice(1).map(line => {
    const values = line.split(',').map(v => v.trim());
    const obj = {};
    headers.forEach((h, idx) => {
      obj[h] = values[idx] || '';
    });
    return obj;
  });
}

async function seedFirebase() {
  console.log("Starting Firebase Firestore user creation from CSVs...");

  const studentsCsvPath = "c:\\Users\\aman1\\Desktop\\IoT\\students.csv";
  const teacherCsvPath = "c:\\Users\\aman1\\Desktop\\IoT\\teacher.csv";

  const students = parseCSV(studentsCsvPath);
  const teachers = parseCSV(teacherCsvPath);

  console.log(`Found ${students.length} students in ${studentsCsvPath}`);
  console.log(`Found ${teachers.length} teachers in ${teacherCsvPath}`);

  // Clean up fake Aman Kumar doc if it exists
  try {
    await deleteDoc(doc(db, "students", "1234567"));
    await deleteDoc(doc(db, "users", "student_1234567"));
    await deleteDoc(doc(db, "users", "1234567"));
    console.log("Deleted any fake 1234567 (Aman Kumar) from Firestore.");
  } catch (e) {
    console.warn("Notice while deleting fake user:", e.message);
  }

  // 1. Seed Students
  for (const s of students) {
    const reg = s.registration || s.registrationNumber;
    if (!reg) continue;
    const studentData = {
      uid: `student_${reg}`,
      registrationNumber: reg,
      name: s.name,
      email: `${reg}@school.com`,
      branch: s.branch || 'IoT & Automation',
      semester: s.semester || '5th',
      role: 'student',
      hasEmbedding: true,
      updatedAt: new Date().toISOString()
    };

    // Save to 'students' collection (doc ID = registrationNumber)
    await setDoc(doc(db, "students", reg), studentData, { merge: true });
    // Save to 'users' collection
    await setDoc(doc(db, "users", `student_${reg}`), studentData, { merge: true });
    await setDoc(doc(db, "users", reg), studentData, { merge: true });
    console.log(`✓ Firestore: Registered student ${reg} - ${s.name}`);
  }

  // 2. Seed Teachers
  for (const t of teachers) {
    const reg = t.registration || t.registrationNumber;
    if (!reg) continue;
    const assigned = parseInt(t.assignedClasses || '20', 10);
    const completed = parseInt(t.completedClasses || '0', 10);

    const teacherData = {
      uid: reg,
      registrationNumber: reg,
      name: t.name,
      email: `${reg}@faculty.school.com`,
      department: t.department || 'IoT & Computer Science',
      role: 'teacher',
      assignedClasses: assigned,
      completedClasses: completed,
      updatedAt: new Date().toISOString()
    };

    // Save to 'professors' collection
    await setDoc(doc(db, "professors", reg), teacherData, { merge: true });
    // Save to 'users' collection
    await setDoc(doc(db, "users", reg), teacherData, { merge: true });
    console.log(`✓ Firestore: Registered professor ${reg} - ${t.name}`);
  }

  // 3. Seed Admin
  const adminData = {
    uid: "admin",
    registrationNumber: "admin",
    name: "System Administrator",
    email: "admin@school.com",
    role: "admin",
    updatedAt: new Date().toISOString()
  };
  await setDoc(doc(db, "users", "admin"), adminData, { merge: true });
  console.log("✓ Firestore: Registered Admin user");

  console.log("🎉 Firestore successfully populated with real students and teachers!");
  process.exit(0);
}

seedFirebase().catch(err => {
  console.error("Firebase seeding failed:", err);
  process.exit(1);
});
