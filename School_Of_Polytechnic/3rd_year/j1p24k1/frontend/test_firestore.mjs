import { initializeApp } from 'firebase/app';
import { getFirestore, doc, setDoc } from 'firebase/firestore';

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

async function testWrite() {
  try {
    console.log("Testing write to Firestore...");
    await setDoc(doc(db, "test_connection", "ping"), {
      status: "ok",
      timestamp: new Date().toISOString()
    });
    console.log("Write to Firestore succeeded!");
    process.exit(0);
  } catch (err) {
    console.error("Firestore test write error:", err);
    process.exit(1);
  }
}

testWrite();
