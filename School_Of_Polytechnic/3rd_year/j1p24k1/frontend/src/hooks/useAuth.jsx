import { useState, useEffect, useContext, createContext, useCallback } from 'react';
import { onAuthStateChanged } from 'firebase/auth';
import { doc, getDoc } from 'firebase/firestore';
import { auth, db } from '../firebase';

const AuthContext = createContext(null);

/**
 * AuthProvider — wraps app with authentication state (supports local demo mode and Firebase).
 */
export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const stored = localStorage.getItem('smartattend_user');
      return stored ? JSON.parse(stored) : null;
    } catch (e) {
      return null;
    }
  });

  const [role, setRole] = useState(() => {
    try {
      const stored = localStorage.getItem('smartattend_user');
      return stored ? JSON.parse(stored).role : null;
    } catch (e) {
      return null;
    }
  });

  const [loading, setLoading] = useState(false);

  const syncLocalAuth = useCallback(() => {
    try {
      const stored = localStorage.getItem('smartattend_user');
      if (stored) {
        const parsed = JSON.parse(stored);
        setUser(parsed);
        setRole(parsed.role || 'teacher');
      } else {
        setUser(null);
        setRole(null);
      }
    } catch (e) {
      setUser(null);
      setRole(null);
    }
  }, []);

  useEffect(() => {
    // Check local storage on mount
    syncLocalAuth();

    // Listen for local auth updates
    window.addEventListener('smartattend_auth_changed', syncLocalAuth);

    // Also listen to Firebase if active
    let unsubscribe = () => {};
    try {
      unsubscribe = onAuthStateChanged(auth, async (firebaseUser) => {
        if (firebaseUser) {
          try {
            const userDoc = await getDoc(doc(db, 'users', firebaseUser.uid));
            const r = userDoc.exists() ? (userDoc.data().role || 'student') : 'student';
            const userObj = {
              uid: firebaseUser.uid,
              email: firebaseUser.email,
              name: firebaseUser.displayName || firebaseUser.email?.split('@')[0],
              role: r,
            };
            setUser(userObj);
            setRole(r);
            localStorage.setItem('smartattend_user', JSON.stringify(userObj));
          } catch (err) {
            console.warn('Firebase user doc fetch fallback:', err);
          }
        }
      });
    } catch (e) {
      // Firebase not active
    }

    return () => {
      window.removeEventListener('smartattend_auth_changed', syncLocalAuth);
      unsubscribe();
    };
  }, [syncLocalAuth]);

  /**
   * Switch between Teacher and Student roles on the fly.
   */
  const switchRole = useCallback((newRole) => {
    const regNumber = user?.registrationNumber || '12401883';
    const isTeacher = newRole === 'teacher';
    const token = isTeacher ? 'demo-teacher-token' : `demo-student-${regNumber}`;

    const studentMap = {
      '12407347': 'Aman Chaurasiya',
      '12401883': 'Chandni Singh',
      '12406752': 'Suhaan Mittal',
    };

    const newUser = isTeacher
      ? {
          uid: '12345',
          registrationNumber: '12345',
          email: '12345@faculty.school.com',
          name: 'Ritesh Pawar',
          role: 'teacher',
          token,
        }
      : {
          uid: `student_${regNumber}`,
          registrationNumber: regNumber,
          email: `${regNumber}@school.com`,
          name: studentMap[regNumber] || user?.name || `Student ${regNumber}`,
          role: 'student',
          token,
        };

    localStorage.setItem('smartattend_token', token);
    localStorage.setItem('smartattend_user', JSON.stringify(newUser));
    setUser(newUser);
    setRole(newRole);
    window.dispatchEvent(new Event('smartattend_auth_changed'));
  }, [user]);

  const value = {
    user,
    role,
    loading,
    isTeacher: role === 'teacher',
    isStudent: role === 'student',
    isAuthenticated: !!user,
    switchRole,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

/**
 * Hook to access auth state.
 */
export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
