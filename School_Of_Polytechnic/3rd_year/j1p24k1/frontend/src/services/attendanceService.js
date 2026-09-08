import api from './api';

/**
 * Start an attendance session for a subject.
 */
export const startAttendance = async (subjectId) => {
  const response = await api.post('/attendance/start', { subjectId });
  return response.data;
};

/**
 * Stop the current attendance session.
 */
export const stopAttendance = async () => {
  const response = await api.post('/attendance/stop');
  return response.data;
};

/**
 * Get the current session status.
 */
export const getSessionStatus = async () => {
  const response = await api.get('/attendance/status');
  return response.data;
};

/**
 * Get attendance history with optional filters.
 */
export const getAttendanceHistory = async (params = {}) => {
  const response = await api.get('/attendance/history', { params });
  return response.data;
};

/**
 * Get attendance sessions.
 */
export const getAttendanceSessions = async (params = {}) => {
  const response = await api.get('/attendance/sessions', { params });
  return response.data;
};

/**
 * Get attendance stats for a student.
 */
export const getStudentStats = async (studentId) => {
  const response = await api.get(`/attendance/stats/${studentId}`);
  return response.data;
};

/**
 * Manually mark a student present (for teacher override or testing).
 */
export const markStudentManual = async (registrationNumber, subjectId) => {
  const response = await api.post('/attendance/mark-manual', {
    registrationNumber,
    subjectId,
  });
  return response.data;
};

/**
 * Export attendance as CSV (returns blob).
 */
export const exportAttendanceCSV = async (params = {}) => {
  const response = await api.get('/attendance/export', {
    params,
    responseType: 'blob',
  });
  // Trigger download
  const url = window.URL.createObjectURL(new Blob([response.data]));
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', `attendance_${params.date || 'all'}.csv`);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
};

import { db } from '../firebase';
import { doc, setDoc, serverTimestamp } from 'firebase/firestore';

/**
 * Submit and finalize attendance session to database (API + Firebase Firestore).
 */
export const submitAttendanceSession = async (data) => {
  const response = await api.post('/attendance/session/submit', data);

  // Directly persist in Firebase Firestore
  try {
    const sessionId = response.data?.sessionId || `session_${Date.now()}`;
    const subjectId = data.subjectId || 'IOT301';
    const teacherId = data.teacherId || '12345';

    // Save session in Firestore collection 'attendance_sessions'
    await setDoc(doc(db, 'attendance_sessions', sessionId), {
      sessionId,
      subjectId,
      teacherId,
      timestamp: serverTimestamp(),
      recordsCount: data.records?.length || 0,
      status: 'completed',
    }, { merge: true });

    // Save student attendance in Firestore collection 'attendance_records'
    if (data.records && Array.isArray(data.records)) {
      for (const rec of data.records) {
        const studentId = String(rec.registrationNumber || rec.studentId || '').trim();
        if (studentId) {
          const recId = `att_${studentId}_${sessionId}`;
          await setDoc(doc(db, 'attendance_records', recId), {
            id: recId,
            studentId,
            studentName: rec.name || `Student ${studentId}`,
            subjectId,
            sessionId,
            timestamp: serverTimestamp(),
            status: 'present',
            confidence: rec.confidence || 0.95,
          }, { merge: true });
        }
      }
    }

    // Update professor completed classes in Firestore collection 'professors'
    if (response.data?.completedClasses !== undefined) {
      await setDoc(doc(db, 'professors', teacherId), {
        completedClasses: response.data.completedClasses,
      }, { merge: true });
    }
  } catch (fe) {
    console.warn('Firestore direct write notice:', fe);
  }

  return response.data;
};

/**
 * Get professor assigned and completed classes stats.
 */
export const getProfessorStats = async (teacherId) => {
  const response = await api.get(`/attendance/professor-stats/${teacherId}`);
  return response.data;
};
