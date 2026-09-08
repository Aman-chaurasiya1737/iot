import api from './api';

export const getAdminUsers = async () => {
  const res = await api.get('/admin/users');
  return res.data;
};

export const addStudent = async (formData) => {
  const res = await api.post('/admin/add-student', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return res.data;
};

export const addProfessor = async (formData) => {
  const res = await api.post('/admin/add-professor', formData);
  return res.data;
};

export const deleteStudent = async (regNo) => {
  const res = await api.delete(`/admin/student/${regNo}`);
  return res.data;
};

export const deleteProfessor = async (regNo) => {
  const res = await api.delete(`/admin/professor/${regNo}`);
  return res.data;
};

export const syncCsvRoster = async () => {
  const res = await api.post('/admin/sync-csv');
  return res.data;
};

