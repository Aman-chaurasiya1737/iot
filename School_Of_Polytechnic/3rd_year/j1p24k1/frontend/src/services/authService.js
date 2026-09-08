import { signInWithEmailAndPassword, signOut, onAuthStateChanged } from 'firebase/auth';
import { doc, getDoc } from 'firebase/firestore';
import { auth, db } from '../firebase';
import api from './api';

/**
 * Sign in dynamically with ID and password.
 * Automatically resolves role:
 * - 'admin' -> admin
 * - 5-digit -> professor ('teacher')
 * - 7-digit -> student ('student')
 */
export const loginDynamic = async (id, password) => {
  const trimmedId = (id || '').trim();
  const trimmedPass = (password || '').trim();

  if (!trimmedId) throw new Error('Please enter your ID / Registration Number');
  if (!trimmedPass) throw new Error('Please enter your password');

  try {
    const res = await api.post('/auth/login-dynamic', {
      id: trimmedId,
      password: trimmedPass,
    });
    const user = res.data;
    localStorage.setItem('smartattend_token', user.token || `local-${user.role}-${trimmedId}`);
    localStorage.setItem('smartattend_user', JSON.stringify(user));
    window.dispatchEvent(new Event('smartattend_auth_changed'));
    return user;
  } catch (err) {
    // If backend returned a specific error message, bubble it up
    if (err.response?.data?.detail) {
      throw new Error(err.response.data.detail);
    }

    // Fallback if backend is unreachable or local mock
    if (trimmedId.toLowerCase() === 'admin' && trimmedPass === 'admin') {
      const user = {
        uid: 'admin',
        registrationNumber: 'admin',
        name: 'System Administrator',
        role: 'admin',
        email: 'admin@school.com',
        token: 'local-admin-token',
      };
      localStorage.setItem('smartattend_token', user.token);
      localStorage.setItem('smartattend_user', JSON.stringify(user));
      window.dispatchEvent(new Event('smartattend_auth_changed'));
      return user;
    }

    if (trimmedId.length === 5 && (trimmedPass === 'admin' || trimmedPass.length > 0)) {
      const teacherNameMap = {
        '12345': 'Ritesh Pawar',
      };
      const user = {
        uid: trimmedId,
        registrationNumber: trimmedId,
        name: teacherNameMap[trimmedId] || `Prof. ${trimmedId}`,
        role: 'teacher',
        email: `${trimmedId}@faculty.school.com`,
        token: `local-teacher-${trimmedId}`,
      };
      localStorage.setItem('smartattend_token', user.token);
      localStorage.setItem('smartattend_user', JSON.stringify(user));
      window.dispatchEvent(new Event('smartattend_auth_changed'));
      return user;
    }

    if ((trimmedId.length === 7 || trimmedId.length === 8) && (trimmedPass === 'admin' || trimmedPass.length > 0)) {
      const studentNameMap = {
        '12407347': 'Aman Chaurasiya',
        '12401883': 'Chandni Singh',
        '12406752': 'Suhaan Mittal',
      };
      const user = {
        uid: `student_${trimmedId}`,
        registrationNumber: trimmedId,
        name: studentNameMap[trimmedId] || `Student ${trimmedId}`,
        role: 'student',
        email: `${trimmedId}@school.com`,
        token: `local-student-${trimmedId}`,
      };
      localStorage.setItem('smartattend_token', user.token);
      localStorage.setItem('smartattend_user', JSON.stringify(user));
      window.dispatchEvent(new Event('smartattend_auth_changed'));
      return user;
    }

    throw new Error(
      'Invalid credentials. Student ID must be 7 or 8 digits, Professor ID must be 5 digits, or enter admin.'
    );
  }
};

/**
 * Legacy login helper with explicit role.
 */
export const loginUser = async (emailOrId, password, requestedRole = 'teacher') => {
  return loginDynamic(emailOrId, password);
};

/**
 * Sign out the current user.
 */
export const logoutUser = async () => {
  localStorage.removeItem('smartattend_token');
  localStorage.removeItem('smartattend_user');
  window.dispatchEvent(new Event('smartattend_auth_changed'));
  try {
    await signOut(auth);
  } catch (e) {
    // ignore
  }
};

/**
 * Get the current user's role from local storage or Firestore.
 */
export const getUserRole = async (uid) => {
  const stored = localStorage.getItem('smartattend_user');
  if (stored) {
    try {
      const parsed = JSON.parse(stored);
      if (parsed.role) return parsed.role;
    } catch (e) {}
  }

  try {
    const userDoc = await getDoc(doc(db, 'users', uid));
    if (userDoc.exists()) {
      return userDoc.data().role || 'student';
    }
  } catch (e) {}

  return 'student';
};

/**
 * Subscribe to auth state changes.
 */
export const onAuthChange = (callback) => {
  return onAuthStateChanged(auth, callback);
};
