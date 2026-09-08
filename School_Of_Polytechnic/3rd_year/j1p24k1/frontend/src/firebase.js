import { initializeApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';
import { getFirestore } from 'firebase/firestore';
import { getStorage } from 'firebase/storage';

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

export const auth = getAuth(app);
export const db = getFirestore(app);
export const storage = getStorage(app);
export default app;
