import { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  TextField,
  Button,
  Tabs,
  Tab,
  Alert,
  CircularProgress,
  Table,
  TableHead,
  TableRow,
  TableCell,
  TableBody,
  TableContainer,
  Paper,
  Chip,
  IconButton,
  Tooltip,
  Divider,
} from '@mui/material';
import {
  PersonAdd as StudentAddIcon,
  SupervisorAccount as ProfessorAddIcon,
  CloudUpload as UploadIcon,
  Delete as DeleteIcon,
  CheckCircle as SuccessIcon,
  AdminPanelSettings as AdminIcon,
  Logout as LogoutIcon,
  School as SchoolIcon,
  Badge as BadgeIcon,
  FaceRetouchingNatural as FaceIcon,
  Lock as LockIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { logoutUser } from '../services/authService';
import {
  getAdminUsers,
  addStudent,
  addProfessor,
  deleteStudent,
  deleteProfessor,
  syncCsvRoster,
} from '../services/adminService';
import { Sync as SyncIcon } from '@mui/icons-material';

export default function AdminDashboard() {
  const navigate = useNavigate();
  const [currentTab, setCurrentTab] = useState(0); // 0: Add Student, 1: Add Professor, 2: Roster Directory
  const [loading, setLoading] = useState(false);
  const [rosterLoading, setRosterLoading] = useState(true);
  const [successMessage, setSuccessMessage] = useState('');
  const [errorMessage, setErrorMessage] = useState('');

  // Roster state
  const [studentsList, setStudentsList] = useState([]);
  const [professorsList, setProfessorsList] = useState([]);

  // Student Form State
  const [studentName, setStudentName] = useState('');
  const [studentRegNo, setStudentRegNo] = useState('');
  const [studentPassword, setStudentPassword] = useState('admin');
  const [studentBranch, setStudentBranch] = useState('IoT & Automation');
  const [studentSemester, setStudentSemester] = useState('5th');
  const [selectedPhotos, setSelectedPhotos] = useState([]);
  const [photoPreviews, setPhotoPreviews] = useState([]);

  // Professor Form State
  const [profName, setProfName] = useState('');
  const [profRegNo, setProfRegNo] = useState('');
  const [profPassword, setProfPassword] = useState('admin');
  const [profDept, setProfDept] = useState('IoT & Computer Science');

  useEffect(() => {
    loadRoster();
  }, []);

  const loadRoster = async () => {
    setRosterLoading(true);
    try {
      const data = await getAdminUsers();
      setStudentsList(data.students || []);
      setProfessorsList(data.professors || []);
    } catch (err) {
      console.error('Failed to load roster:', err);
    } finally {
      setRosterLoading(false);
    }
  };

  const handlePhotoSelect = (e) => {
    const files = Array.from(e.target.files);
    setSelectedPhotos(files);

    // Create image previews
    const previews = files.map((file) => URL.createObjectURL(file));
    setPhotoPreviews(previews);
  };

  const handleAddStudent = async (e) => {
    e.preventDefault();
    setErrorMessage('');
    setSuccessMessage('');

    const cleanReg = studentRegNo.trim();
    if (cleanReg.length !== 7 && cleanReg.length !== 8) {
      setErrorMessage(`Student Registration Number must be 7 or 8 characters/digits! Current: ${cleanReg.length}`);
      return;
    }

    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('name', studentName.trim());
      formData.append('registrationNumber', cleanReg);
      formData.append('password', studentPassword.trim());
      formData.append('branch', studentBranch.trim());
      formData.append('semester', studentSemester.trim());

      for (let i = 0; i < selectedPhotos.length; i++) {
        formData.append('photos', selectedPhotos[i]);
      }

      const res = await addStudent(formData);
      setSuccessMessage(res.message || 'Student added and face model trained successfully!');

      // Reset form
      setStudentName('');
      setStudentRegNo('');
      setStudentPassword('admin');
      setSelectedPhotos([]);
      setPhotoPreviews([]);

      // Reload roster
      await loadRoster();
    } catch (err) {
      console.error('Error adding student:', err);
      setErrorMessage(err.response?.data?.detail || err.message || 'Failed to register student');
    } finally {
      setLoading(false);
    }
  };

  const handleAddProfessor = async (e) => {
    e.preventDefault();
    setErrorMessage('');
    setSuccessMessage('');

    const cleanReg = profRegNo.trim();
    if (cleanReg.length !== 5) {
      setErrorMessage(`Professor ID must be exactly 5 characters/digits! Current: ${cleanReg.length}`);
      return;
    }

    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('name', profName.trim());
      formData.append('registrationNumber', cleanReg);
      formData.append('password', profPassword.trim());
      formData.append('department', profDept.trim());

      const res = await addProfessor(formData);
      setSuccessMessage(res.message || 'Professor registered successfully!');

      // Reset form
      setProfName('');
      setProfRegNo('');
      setProfPassword('admin');

      // Reload roster
      await loadRoster();
    } catch (err) {
      console.error('Error adding professor:', err);
      setErrorMessage(err.response?.data?.detail || err.message || 'Failed to register professor');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteStudent = async (regNo) => {
    if (!window.confirm(`Are you sure you want to delete Student ${regNo}?`)) return;
    try {
      await deleteStudent(regNo);
      setSuccessMessage(`Student ${regNo} deleted successfully.`);
      await loadRoster();
    } catch (err) {
      setErrorMessage(err.message || 'Failed to delete student');
    }
  };

  const handleDeleteProfessor = async (regNo) => {
    if (!window.confirm(`Are you sure you want to delete Professor ${regNo}?`)) return;
    try {
      await deleteProfessor(regNo);
      setSuccessMessage(`Professor ${regNo} deleted successfully.`);
      await loadRoster();
    } catch (err) {
      setErrorMessage(err.message || 'Failed to delete professor');
    }
  };

  const handleSyncCsv = async () => {
    setLoading(true);
    setSuccessMessage('');
    setErrorMessage('');
    try {
      const res = await syncCsvRoster();
      setSuccessMessage(res.message || 'Successfully synced users from students.csv and teacher.csv!');
      await loadRoster();
    } catch (err) {
      setErrorMessage(err.response?.data?.detail || err.message || 'Failed to sync from CSV');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    await logoutUser();
    navigate('/login');
  };

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: '#f8fafc', p: { xs: 2, md: 4 } }}>
      {/* Top Header */}
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          mb: 4,
          pb: 2,
          borderBottom: '1px solid #e2e8f0',
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Box
            sx={{
              p: 1.2,
              borderRadius: 2,
              bgcolor: '#e0f2fe',
              color: '#0284c7',
              display: 'flex',
              alignItems: 'center',
            }}
          >
            <AdminIcon sx={{ fontSize: 28 }} />
          </Box>
          <Box>
            <Typography variant="h5" sx={{ fontWeight: 800, color: '#0f172a' }}>
              Admin Dashboard
            </Typography>
            <Typography variant="body2" sx={{ color: '#64748b' }}>
              Academic Portal User Management & Face Recognition Training
            </Typography>
          </Box>
        </Box>

        <Box sx={{ display: 'flex', gap: 1.5, alignItems: 'center' }}>
          <Button
            id="sync-csv-btn"
            variant="contained"
            size="small"
            startIcon={loading ? <CircularProgress size={16} sx={{ color: '#fff' }} /> : <SyncIcon />}
            onClick={handleSyncCsv}
            disabled={loading}
            sx={{
              bgcolor: '#0284c7',
              '&:hover': { bgcolor: '#0369a1' },
              fontWeight: 700,
              textTransform: 'none',
            }}
          >
            Sync from CSV
          </Button>

          <Button
            variant="outlined"
            color="inherit"
            size="small"
            startIcon={<LogoutIcon />}
            onClick={handleLogout}
            sx={{
              borderColor: '#cbd5e1',
              color: '#475569',
              '&:hover': { borderColor: '#ef4444', color: '#ef4444' },
            }}
          >
            Logout
          </Button>
        </Box>
      </Box>

      {/* Quick Summary Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={4}>
          <Card sx={{ bgcolor: '#ffffff', border: '1px solid #e0f2fe' }}>
            <CardContent sx={{ p: 2.5, display: 'flex', alignItems: 'center', gap: 2 }}>
              <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: '#f0f9ff', color: '#0284c7' }}>
                <SchoolIcon fontSize="large" />
              </Box>
              <Box>
                <Typography variant="caption" sx={{ color: '#64748b', fontWeight: 600 }}>
                  Total Students
                </Typography>
                <Typography variant="h4" sx={{ fontWeight: 800, color: '#0f172a' }}>
                  {studentsList.length}
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={4}>
          <Card sx={{ bgcolor: '#ffffff', border: '1px solid #e0f2fe' }}>
            <CardContent sx={{ p: 2.5, display: 'flex', alignItems: 'center', gap: 2 }}>
              <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: '#ecfdf5', color: '#10b981' }}>
                <FaceIcon fontSize="large" />
              </Box>
              <Box>
                <Typography variant="caption" sx={{ color: '#64748b', fontWeight: 600 }}>
                  Face Models Trained
                </Typography>
                <Typography variant="h4" sx={{ fontWeight: 800, color: '#10b981' }}>
                  {studentsList.filter((s) => s.hasEmbedding).length}
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={4}>
          <Card sx={{ bgcolor: '#ffffff', border: '1px solid #e0f2fe' }}>
            <CardContent sx={{ p: 2.5, display: 'flex', alignItems: 'center', gap: 2 }}>
              <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: '#eff6ff', color: '#3b82f6' }}>
                <ProfessorAddIcon fontSize="large" />
              </Box>
              <Box>
                <Typography variant="caption" sx={{ color: '#64748b', fontWeight: 600 }}>
                  Faculty Professors
                </Typography>
                <Typography variant="h4" sx={{ fontWeight: 800, color: '#0f172a' }}>
                  {professorsList.length}
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Notifications */}
      {successMessage && (
        <Alert severity="success" onClose={() => setSuccessMessage('')} sx={{ mb: 3, borderRadius: 2 }}>
          {successMessage}
        </Alert>
      )}
      {errorMessage && (
        <Alert severity="error" onClose={() => setErrorMessage('')} sx={{ mb: 3, borderRadius: 2 }}>
          {errorMessage}
        </Alert>
      )}

      {/* Navigation Tabs */}
      <Box sx={{ borderBottom: 1, borderColor: '#e2e8f0', mb: 3 }}>
        <Tabs
          value={currentTab}
          onChange={(e, val) => {
            setCurrentTab(val);
            setSuccessMessage('');
            setErrorMessage('');
          }}
          sx={{
            '& .MuiTab-root': {
              textTransform: 'none',
              fontWeight: 700,
              fontSize: '0.95rem',
              color: '#64748b',
              minHeight: 48,
              '&.Mui-selected': { color: '#0284c7' },
            },
            '& .MuiTabs-indicator': {
              backgroundColor: '#0284c7',
              height: 3,
              borderRadius: '3px 3px 0 0',
            },
          }}
        >
          <Tab icon={<StudentAddIcon />} iconPosition="start" label="Add New Student (7 or 8-digit ID)" />
          <Tab icon={<ProfessorAddIcon />} iconPosition="start" label="Add New Professor (5-digit ID)" />
          <Tab icon={<BadgeIcon />} iconPosition="start" label="Registered Roster" />
        </Tabs>
      </Box>

      {/* TAB 0: ADD NEW STUDENT */}
      {currentTab === 0 && (
        <Card sx={{ maxWidth: 850, mx: 'auto', border: '1px solid #e2e8f0', boxShadow: '0 2px 8px rgba(0,0,0,0.04)' }}>
          <CardContent sx={{ p: 4 }}>
            <Box sx={{ mb: 3 }}>
              <Typography variant="h6" sx={{ fontWeight: 700, color: '#0f172a' }}>
                Register New Student
              </Typography>
              <Typography variant="body2" sx={{ color: '#64748b' }}>
                Student Registration Number must be <strong>7 or 8 characters</strong>. Upload face photos to train the recognition model.
              </Typography>
            </Box>

            <Box component="form" onSubmit={handleAddStudent}>
              <Grid container spacing={2.5}>
                <Grid item xs={12} sm={6}>
                  <TextField
                    id="student-name"
                    label="Full Name"
                    fullWidth
                    required
                    value={studentName}
                    onChange={(e) => setStudentName(e.target.value)}
                    placeholder="e.g. Full Name"
                  />
                </Grid>

                <Grid item xs={12} sm={6}>
                  <TextField
                    id="student-regno"
                    label="Registration Number (7 or 8 Digits)"
                    fullWidth
                    required
                    value={studentRegNo}
                    onChange={(e) => setStudentRegNo(e.target.value.trim())}
                    placeholder="e.g. 12401883 or 7654321"
                    helperText={`${studentRegNo.length} characters ${
                      studentRegNo.length > 0 && studentRegNo.length !== 7 && studentRegNo.length !== 8
                        ? '❌ Must be 7 or 8 digits'
                        : '✓'
                    }`}
                    error={studentRegNo.length > 0 && studentRegNo.length !== 7 && studentRegNo.length !== 8}
                  />
                </Grid>

                <Grid item xs={12} sm={6}>
                  <TextField
                    id="student-password"
                    label="Password"
                    type="password"
                    fullWidth
                    required
                    value={studentPassword}
                    onChange={(e) => setStudentPassword(e.target.value)}
                    placeholder="e.g. admin"
                  />
                </Grid>

                <Grid item xs={12} sm={3}>
                  <TextField
                    label="Branch"
                    fullWidth
                    value={studentBranch}
                    onChange={(e) => setStudentBranch(e.target.value)}
                  />
                </Grid>

                <Grid item xs={12} sm={3}>
                  <TextField
                    label="Semester"
                    fullWidth
                    value={studentSemester}
                    onChange={(e) => setStudentSemester(e.target.value)}
                  />
                </Grid>

                {/* Face Photos Upload Section */}
                <Grid item xs={12}>
                  <Box
                    sx={{
                      border: '2px dashed #bae6fd',
                      bgcolor: '#f0f9ff',
                      p: 3,
                      borderRadius: 3,
                      textAlign: 'center',
                    }}
                  >
                    <UploadIcon sx={{ fontSize: 40, color: '#0284c7', mb: 1 }} />
                    <Typography variant="body1" sx={{ fontWeight: 700, color: '#0369a1', mb: 0.5 }}>
                      Upload Face Photos for AI Recognition Model
                    </Typography>
                    <Typography variant="body2" sx={{ color: '#64748b', mb: 2 }}>
                      Upload 2 to 5 clear photos of the student's face so InsightFace can extract embeddings.
                    </Typography>

                    <Button
                      variant="contained"
                      component="label"
                      size="small"
                      startIcon={<UploadIcon />}
                      sx={{ bgcolor: '#0284c7', '&:hover': { bgcolor: '#0369a1' } }}
                    >
                      Choose Photo Files
                      <input
                        id="student-photos-input"
                        type="file"
                        hidden
                        multiple
                        accept="image/*"
                        onChange={handlePhotoSelect}
                      />
                    </Button>

                    {selectedPhotos.length > 0 && (
                      <Box sx={{ mt: 2 }}>
                        <Typography variant="caption" sx={{ fontWeight: 700, color: '#0284c7', display: 'block', mb: 1 }}>
                          {selectedPhotos.length} photo(s) selected:
                        </Typography>
                        <Box sx={{ display: 'flex', gap: 1, justifyContent: 'center', flexWrap: 'wrap' }}>
                          {photoPreviews.map((src, idx) => (
                            <Box
                              key={idx}
                              component="img"
                              src={src}
                              alt="preview"
                              sx={{
                                width: 56,
                                height: 56,
                                objectFit: 'cover',
                                borderRadius: 2,
                                border: '2px solid #0284c7',
                              }}
                            />
                          ))}
                        </Box>
                      </Box>
                    )}
                  </Box>
                </Grid>

                <Grid item xs={12}>
                  <Button
                    id="submit-student-btn"
                    type="submit"
                    variant="contained"
                    fullWidth
                    size="large"
                    disabled={loading || (studentRegNo.length !== 7 && studentRegNo.length !== 8)}
                    sx={{
                      py: 1.4,
                      bgcolor: '#0284c7',
                      fontSize: '1rem',
                      '&:hover': { bgcolor: '#0369a1' },
                    }}
                  >
                    {loading ? (
                      <CircularProgress size={24} sx={{ color: '#fff' }} />
                    ) : (
                      'Register Student & Train Face Model'
                    )}
                  </Button>
                </Grid>
              </Grid>
            </Box>
          </CardContent>
        </Card>
      )}

      {/* TAB 1: ADD NEW PROFESSOR */}
      {currentTab === 1 && (
        <Card sx={{ maxWidth: 700, mx: 'auto', border: '1px solid #e2e8f0', boxShadow: '0 2px 8px rgba(0,0,0,0.04)' }}>
          <CardContent sx={{ p: 4 }}>
            <Box sx={{ mb: 3 }}>
              <Typography variant="h6" sx={{ fontWeight: 700, color: '#0f172a' }}>
                Register New Professor / Faculty
              </Typography>
              <Typography variant="body2" sx={{ color: '#64748b' }}>
                Professor Registration Number must be strictly <strong>5 characters</strong>.
              </Typography>
            </Box>

            <Box component="form" onSubmit={handleAddProfessor}>
              <Grid container spacing={2.5}>
                <Grid item xs={12}>
                  <TextField
                    id="prof-name"
                    label="Professor Full Name"
                    fullWidth
                    required
                    value={profName}
                    onChange={(e) => setProfName(e.target.value)}
                    placeholder="e.g. Prof. Sharma"
                  />
                </Grid>

                <Grid item xs={12} sm={6}>
                  <TextField
                    id="prof-regno"
                    label="Employee / Faculty ID (5 Digits)"
                    fullWidth
                    required
                    value={profRegNo}
                    onChange={(e) => setProfRegNo(e.target.value.trim())}
                    placeholder="e.g. 12345"
                    helperText={`${profRegNo.length}/5 characters ${
                      profRegNo.length > 0 && profRegNo.length !== 5 ? '❌ Must be exactly 5' : '✓'
                    }`}
                    error={profRegNo.length > 0 && profRegNo.length !== 5}
                  />
                </Grid>

                <Grid item xs={12} sm={6}>
                  <TextField
                    id="prof-password"
                    label="Password"
                    type="password"
                    fullWidth
                    required
                    value={profPassword}
                    onChange={(e) => setProfPassword(e.target.value)}
                    placeholder="e.g. admin"
                  />
                </Grid>

                <Grid item xs={12}>
                  <TextField
                    label="Department"
                    fullWidth
                    value={profDept}
                    onChange={(e) => setProfDept(e.target.value)}
                  />
                </Grid>

                <Grid item xs={12}>
                  <Button
                    id="submit-prof-btn"
                    type="submit"
                    variant="contained"
                    fullWidth
                    size="large"
                    disabled={loading || profRegNo.length !== 5}
                    sx={{
                      py: 1.4,
                      bgcolor: '#0284c7',
                      fontSize: '1rem',
                      '&:hover': { bgcolor: '#0369a1' },
                    }}
                  >
                    {loading ? (
                      <CircularProgress size={24} sx={{ color: '#fff' }} />
                    ) : (
                      'Register Professor'
                    )}
                  </Button>
                </Grid>
              </Grid>
            </Box>
          </CardContent>
        </Card>
      )}

      {/* TAB 2: ROSTER DIRECTORY */}
      {currentTab === 2 && (
        <Box>
          {/* Students Section */}
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
            <Typography variant="h6" sx={{ fontWeight: 700, color: '#0f172a' }}>
              Registered Students (Trained Model & Rostered)
            </Typography>
            <Button
              size="small"
              variant="outlined"
              startIcon={<SyncIcon />}
              onClick={handleSyncCsv}
              disabled={loading}
              sx={{ borderColor: '#bae6fd', color: '#0284c7', textTransform: 'none', fontWeight: 600 }}
            >
              Re-sync External CSVs
            </Button>
          </Box>
          <TableContainer component={Paper} sx={{ mb: 4, border: '1px solid #e2e8f0', borderRadius: 2 }}>
            <Table>
              <TableHead sx={{ bgcolor: '#f8fafc' }}>
                <TableRow>
                  <TableCell sx={{ fontWeight: 700, color: '#475569' }}>Reg. Number</TableCell>
                  <TableCell sx={{ fontWeight: 700, color: '#475569' }}>Name</TableCell>
                  <TableCell sx={{ fontWeight: 700, color: '#475569' }}>Branch & Sem</TableCell>
                  <TableCell sx={{ fontWeight: 700, color: '#475569' }}>Photos</TableCell>
                  <TableCell sx={{ fontWeight: 700, color: '#475569' }}>AI Face Model</TableCell>
                  <TableCell align="right" sx={{ fontWeight: 700, color: '#475569' }}>Action</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {studentsList.map((student) => (
                  <TableRow key={student.registrationNumber} hover>
                    <TableCell sx={{ fontWeight: 700, color: '#0284c7' }}>
                      {student.registrationNumber}
                    </TableCell>
                    <TableCell sx={{ fontWeight: 600 }}>{student.name}</TableCell>
                    <TableCell sx={{ color: '#64748b' }}>
                      {student.branch || 'IoT'} ({student.semester || '5th'})
                    </TableCell>
                    <TableCell>{student.photoCount || 0} photos</TableCell>
                    <TableCell>
                      <Chip
                        size="small"
                        label={student.hasEmbedding ? 'Trained' : 'Untrained'}
                        color={student.hasEmbedding ? 'success' : 'warning'}
                        variant={student.hasEmbedding ? 'filled' : 'outlined'}
                        sx={{ fontWeight: 700, fontSize: '0.75rem' }}
                      />
                    </TableCell>
                    <TableCell align="right">
                      <Tooltip title="Delete Student">
                        <IconButton
                          size="small"
                          color="error"
                          onClick={() => handleDeleteStudent(student.registrationNumber)}
                        >
                          <DeleteIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                ))}
                {studentsList.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={6} align="center" sx={{ py: 3, color: '#94a3b8' }}>
                      No students registered yet. Add one from the "Add New Student" tab.
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </TableContainer>

          {/* Professors Section */}
          <Typography variant="h6" sx={{ fontWeight: 700, mb: 2, color: '#0f172a' }}>
            Registered Professors (5-digit ID)
          </Typography>
          <TableContainer component={Paper} sx={{ border: '1px solid #e2e8f0', borderRadius: 2 }}>
            <Table>
              <TableHead sx={{ bgcolor: '#f8fafc' }}>
                <TableRow>
                  <TableCell sx={{ fontWeight: 700, color: '#475569' }}>Employee / ID</TableCell>
                  <TableCell sx={{ fontWeight: 700, color: '#475569' }}>Name</TableCell>
                  <TableCell sx={{ fontWeight: 700, color: '#475569' }}>Department</TableCell>
                  <TableCell sx={{ fontWeight: 700, color: '#475569' }}>Role</TableCell>
                  <TableCell align="right" sx={{ fontWeight: 700, color: '#475569' }}>Action</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {professorsList.map((prof) => (
                  <TableRow key={prof.registrationNumber} hover>
                    <TableCell sx={{ fontWeight: 700, color: '#0284c7' }}>
                      {prof.registrationNumber}
                    </TableCell>
                    <TableCell sx={{ fontWeight: 600 }}>{prof.name}</TableCell>
                    <TableCell sx={{ color: '#64748b' }}>{prof.department || 'IoT'}</TableCell>
                    <TableCell>
                      <Chip
                        size="small"
                        label="Faculty"
                        sx={{ bgcolor: '#e0f2fe', color: '#0369a1', fontWeight: 700 }}
                      />
                    </TableCell>
                    <TableCell align="right">
                      <Tooltip title="Delete Professor">
                        <IconButton
                          size="small"
                          color="error"
                          onClick={() => handleDeleteProfessor(prof.registrationNumber)}
                        >
                          <DeleteIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                ))}
                {professorsList.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={5} align="center" sx={{ py: 3, color: '#94a3b8' }}>
                      No professors registered yet.
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </TableContainer>
        </Box>
      )}
    </Box>
  );
}
