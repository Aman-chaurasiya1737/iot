import { initializeApp } from 'firebase/app';
import { getFirestore, doc, setDoc, getDoc, collection, getDocs, serverTimestamp } from 'firebase/firestore';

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

async function testSubmitAttendance() {
  console.log("Submitting test attendance session to Firestore...");
  const sessionId = `session_${Date.now()}`;
  const subjectId = 'IOT301';
  const teacherId = '12345';

  // 1. Write attendance session
  await setDoc(doc(db, 'attendance_sessions', sessionId), {
    sessionId,
    subjectId,
    teacherId,
    timestamp: serverTimestamp(),
    recordsCount: 2,
    status: 'completed'
  }, { merge: true });
  console.log(`✓ Created attendance session: ${sessionId}`);

  // 2. Mark attendance for real trained students: 12401883 and 12407347
  const students = [
    { registrationNumber: '12401883', name: 'Rahul Sharma', confidence: 0.96 },
    { registrationNumber: '12407347', name: 'Vikram Malhotra', confidence: 0.95 }
  ];

  for (const s of students) {
    const recId = `att_${s.registrationNumber}_${sessionId}`;
    await setDoc(doc(db, 'attendance_records', recId), {
      id: recId,
      studentId: s.registrationNumber,
      studentName: s.name,
      subjectId,
      sessionId,
      timestamp: serverTimestamp(),
      status: 'present',
      confidence: s.confidence
    }, { merge: true });
    console.log(`✓ Created attendance record for ${s.name} (${s.registrationNumber})`);
  }

  // 3. Update professor completedClasses in Firestore
  const profDoc = await getDoc(doc(db, 'professors', teacherId));
  const currentCompleted = profDoc.exists() ? (profDoc.data().completedClasses || 0) : 0;
  const newCompleted = currentCompleted + 1;

  await setDoc(doc(db, 'professors', teacherId), {
    completedClasses: newCompleted,
    lastClassTimestamp: serverTimestamp()
  }, { merge: true });
  console.log(`✓ Updated Professor ${teacherId} completedClasses to ${newCompleted}`);

  // 4. Verify reading back from Firestore
  const checkSession = await getDoc(doc(db, 'attendance_sessions', sessionId));
  console.log("Verified session exists:", checkSession.exists(), checkSession.data());

  const checkProf = await getDoc(doc(db, 'professors', teacherId));
  console.log("Verified professor classes:", checkProf.data()?.completedClasses);

  console.log("🎉 Firestore live attendance submission test SUCCESSFUL!");
  process.exit(0);
}

testSubmitAttendance().catch(err => {
  console.error("Failed:", err);
  process.exit(1);
});
