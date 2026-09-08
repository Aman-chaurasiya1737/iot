import api from './api';

/**
 * Get all students.
 */
export const getStudents = async () => {
  const response = await api.get('/students/');
  return response.data;
};

/**
 * Get a single student.
 */
export const getStudent = async (registrationNumber) => {
  const response = await api.get(`/students/${registrationNumber}`);
  return response.data;
};

/**
 * Create a new student.
 */
export const createStudent = async (studentData) => {
  const response = await api.post('/students/', studentData);
  return response.data;
};

/**
 * Update a student.
 */
export const updateStudent = async (registrationNumber, studentData) => {
  const response = await api.put(`/students/${registrationNumber}`, studentData);
  return response.data;
};

/**
 * Delete a student.
 */
export const deleteStudent = async (registrationNumber) => {
  const response = await api.delete(`/students/${registrationNumber}`);
  return response.data;
};

/**
 * Get all subjects.
 */
export const getSubjects = async (teacherId) => {
  const params = teacherId ? { teacherId } : {};
  const response = await api.get('/subjects/', { params });
  return response.data;
};

/**
 * Create a new subject.
 */
export const createSubject = async (subjectData) => {
  const response = await api.post('/subjects/', subjectData);
  return response.data;
};
