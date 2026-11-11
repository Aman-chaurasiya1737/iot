import { useState, useEffect, useCallback } from 'react';
import {
  Box,
  Typography,
  Button,
  Card,
  CardContent,
  Grid,
  Alert,
  Snackbar,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  Divider,
  CircularProgress,
} from '@mui/material';
import {
  Stop as StopIcon,
  PlayArrow as PlayIcon,
  CheckCircle as CheckIcon,
  Download as DownloadIcon,
  Send as SubmitIcon,
  ArrowBack as BackIcon,
  History as HistoryIcon,
} from '@mui/icons-material';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { useAttendance } from '../hooks/useAttendance';
import {
  startAttendance,
  stopAttendance,
  markStudentManual,
  exportAttendanceCSV,
  submitAttendanceSession,
} from '../services/attendanceService';
import { getSubjects } from '../services/studentService';
import { getAdminUsers } from '../services/adminService';
import LiveFeed from '../components/LiveFeed';
import CountdownTimer from '../components/CountdownTimer';
import RecognizedList from '../components/RecognizedList';

export default function AttendanceSession() {
  const location = useLocation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const {
    isConnected,
    currentFrame,
    recognizedStudents,
    sessionInfo,
    isSessionActive,
    cameraError,
    localVideoRef,
    connect,
    disconnect,
    startBrowserCamera,
    stopBrowserCamera,
    resetSession,
  } = useAttendance();

  const [subjects, setSubjects] = useState([]);
  const [subjectId, setSubjectId] = useState(location.state?.subjectId || 'IOT301');
  const [loading, setLoading] = useState(false);
  const [submitLoading, setSubmitLoading] = useState(false);
  const [error, setError] = useState('');
  const [sessionStarted, setSessionStarted] = useState(false);
  const [sessionStopped, setSessionStopped] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [submitSuccess, setSubmitSuccess] = useState('');
  const [manualSuccess, setManualSuccess] = useState('');
  const [snackbar, setSnackbar] = useState({ open: false, message: '' });
  const [registeredStudents, setRegisteredStudents] = useState([]);

  // Load subjects & registered students
  useEffect(() => {
    async function fetchData() {
      try {
        const res = await getSubjects();
        if (res.subjects && res.subjects.length > 0) {
          setSubjects(res.subjects);
          if (!location.state?.subjectId) {
            setSubjectId(res.subjects[0].subjectId);
          }
        }
      } catch (err) {
        console.warn('Failed to load subjects:', err);
      }

      try {
        const usersRes = await getAdminUsers();
        if (usersRes.students) {
          setRegisteredStudents(
            usersRes.students.map((s) => ({ reg: s.registrationNumber, name: s.name }))
          );
        }
      } catch (err) {
        setRegisteredStudents([
          { reg: '12407347', name: 'Aman Chaurasiya (12407347)' },
          { reg: '12401883', name: 'Chandni Singh (12401883)' },
          { reg: '12406752', name: 'Suhaan Mittal (12406752)' },
        ]);
      }
    }
    fetchData();
  }, [location.state]);

  // Connect WebSocket when component mounts
  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  // Show snackbar when new student is recognized
  useEffect(() => {
    if (recognizedStudents.length > 0) {
      const latest = recognizedStudents[0];
      setSnackbar({
        open: true,
        message: `✓ ${latest.name} (${latest.registrationNumber}) recognized & marked present`,
      });
    }
  }, [recognizedStudents.length]);

  const handleStart = async () => {
    if (!subjectId) {
      setError('Please select a subject first.');
      return;
    }

    setLoading(true);
    setError('');
    setSubmitSuccess('');
    setSubmitted(false);
    setSessionStopped(false);
    try {
      resetSession();
      // Start browser camera FIRST so frames are ready when session opens
      await startBrowserCamera();
      await startAttendance(subjectId);
      setSessionStarted(true);
      setSnackbar({ open: true, message: '🚀 Live facial recognition session started!' });
    } catch (err) {
      const msg =
        err.response?.data?.detail || err.message || 'Failed to start attendance session';
      setError(msg);
      stopBrowserCamera();
    } finally {
      setLoading(false);
    }
  };

  const handleStop = async () => {
    setLoading(true);
    try {
      stopBrowserCamera();
      await stopAttendance();
      setSessionStarted(false);
      setSessionStopped(true);
      setSnackbar({
        open: true,
        message: 'Attendance session stopped. Review and click "Submit Attendance" to save.',
      });
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'Failed to stop session';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const handleTimeUp = useCallback(() => {
    setSessionStarted(false);
    setSessionStopped(true);
    setSnackbar({
      open: true,
      message: '⏰ Attendance timer completed! Please submit attendance.',
    });
  }, []);

  const handleManualMark = async (regNo) => {
    try {
      await markStudentManual(regNo, subjectId);
      setManualSuccess(`Marked ${regNo} present!`);
      setSnackbar({
        open: true,
        message: `✓ Student ${regNo} marked present`,
      });
      setTimeout(() => setManualSuccess(''), 3000);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Failed to mark attendance');
    }
  };

  const handleSubmitAttendance = async () => {
    setSubmitLoading(true);
    setError('');
    try {
      const res = await submitAttendanceSession({
        subjectId,
        teacherId: user?.registrationNumber || '12345',
        records: recognizedStudents,
      });
      setSubmitted(true);
      setSubmitSuccess(
        res.message ||
          `Attendance successfully submitted to database! ${recognizedStudents.length} student(s) recorded.`
      );
      setSnackbar({
        open: true,
        message: '✓ Attendance successfully saved and committed to database!',
      });
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Failed to submit attendance');
    } finally {
      setSubmitLoading(false);
    }
  };

  return (
    <Box sx={{ pb: 4 }}>
      {/* Top Header */}
      <Box
        sx={{
          display: 'flex',
          flexDirection: { xs: 'column', md: 'row' },
          justifyContent: 'space-between',
          alignItems: { xs: 'flex-start', md: 'center' },
          gap: 2,
          mb: 3,
          pb: 2,
          borderBottom: '1px solid #e2e8f0',
        }}
      >
        <Box>
          <Typography variant="h5" sx={{ fontWeight: 800, color: '#0f172a' }}>
            Live Attendance Session
          </Typography>
          <Typography variant="body2" sx={{ color: '#64748b', mt: 0.5 }}>
            InsightFace real-time recognition via camera feed.
          </Typography>
        </Box>

        {/* Action Controls */}
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, flexWrap: 'wrap' }}>
          {/* Subject Dropdown */}
          <FormControl size="small" sx={{ minWidth: 220 }}>
            <InputLabel>Select Course</InputLabel>
            <Select
              value={subjectId}
              label="Select Course"
              disabled={sessionStarted}
              onChange={(e) => setSubjectId(e.target.value)}
              sx={{ bgcolor: '#ffffff' }}
            >
              {subjects.map((sub) => (
                <MenuItem key={sub.subjectId} value={sub.subjectId}>
                  {sub.code || sub.subjectId} — {sub.subjectName}
                </MenuItem>
              ))}
              {subjects.length === 0 && (
                <MenuItem value="IOT301">Internet of Things (IOT301)</MenuItem>
              )}
            </Select>
          </FormControl>

          {!sessionStarted ? (
            <Button
              id="start-session-btn"
              variant="contained"
              size="medium"
              startIcon={<PlayIcon />}
              onClick={handleStart}
              disabled={loading || !subjectId}
              sx={{
                bgcolor: '#0284c7',
                '&:hover': { bgcolor: '#0369a1' },
                fontWeight: 700,
              }}
            >
              Start Session
            </Button>
          ) : (
            <Button
              id="stop-session-btn"
              variant="contained"
              size="medium"
              startIcon={<StopIcon />}
              onClick={handleStop}
              disabled={loading}
              sx={{
                bgcolor: '#ef4444',
                '&:hover': { bgcolor: '#dc2626' },
                fontWeight: 700,
              }}
            >
              Stop Session
            </Button>
          )}

          {/* Prominent Submit Attendance Button */}
          {(sessionStopped || recognizedStudents.length > 0) && !submitted && (
            <Button
              id="submit-attendance-btn"
              variant="contained"
              size="medium"
              color="success"
              startIcon={submitLoading ? <CircularProgress size={18} sx={{ color: '#fff' }} /> : <SubmitIcon />}
              onClick={handleSubmitAttendance}
              disabled={submitLoading}
              sx={{
                bgcolor: '#10b981',
                '&:hover': { bgcolor: '#059669' },
                fontWeight: 700,
                boxShadow: '0 2px 8px rgba(16, 185, 129, 0.3)',
              }}
            >
              {submitLoading ? 'Submitting...' : 'Submit Attendance'}
            </Button>
          )}

          <Button
            variant="outlined"
            size="medium"
            startIcon={<DownloadIcon />}
            onClick={() => exportAttendanceCSV({ subjectId })}
            sx={{
              borderColor: '#cbd5e1',
              color: '#475569',
              '&:hover': { borderColor: '#0284c7', color: '#0284c7' },
            }}
          >
            Export CSV
          </Button>
        </Box>
      </Box>

      {/* Submission Success Banner */}
      {submitted && (
        <Alert
          severity="success"
          icon={<CheckIcon fontSize="inherit" />}
          sx={{ mb: 3, borderRadius: 2 }}
          action={
            <Box sx={{ display: 'flex', gap: 1 }}>
              <Button
                color="inherit"
                size="small"
                startIcon={<HistoryIcon />}
                onClick={() => navigate('/teacher/history')}
              >
                View History
              </Button>
              <Button
                color="inherit"
                size="small"
                startIcon={<BackIcon />}
                onClick={() => navigate('/teacher')}
              >
                Dashboard
              </Button>
            </Box>
          }
        >
          {submitSuccess}
        </Alert>
      )}

      {/* Session Stopped Banner reminding to submit */}
      {sessionStopped && !submitted && (
        <Alert
          severity="info"
          sx={{ mb: 3, borderRadius: 2 }}
          action={
            <Button
              color="inherit"
              size="small"
              variant="contained"
              startIcon={<SubmitIcon />}
              onClick={handleSubmitAttendance}
              disabled={submitLoading}
              sx={{ bgcolor: '#0284c7', color: '#fff', '&:hover': { bgcolor: '#0369a1' } }}
            >
              Submit Attendance Now
            </Button>
          }
        >
          Session is stopped. <strong>{recognizedStudents.length} student(s)</strong> marked present. Click "Submit Attendance Now" to commit to database.
        </Alert>
      )}

      {/* Camera error banner */}
      {cameraError && (
        <Alert severity="warning" sx={{ mb: 3, borderRadius: 2 }}>
          📷 {cameraError}
        </Alert>
      )}

      {error && (
        <Alert severity="error" onClose={() => setError('')} sx={{ mb: 3, borderRadius: 2 }}>
          {error}
        </Alert>
      )}

      {manualSuccess && (
        <Alert severity="success" onClose={() => setManualSuccess('')} sx={{ mb: 3, borderRadius: 2 }}>
          {manualSuccess}
        </Alert>
      )}

      <Grid container spacing={3}>
        {/* Live Camera Stream */}
        <Grid item xs={12} md={8}>
          <Card sx={{ height: '100%', border: '1px solid #e0f2fe', bgcolor: '#ffffff' }}>
            <CardContent sx={{ p: 2.5 }}>
              <LiveFeed
                frame={currentFrame}
                isActive={sessionStarted}
                localVideoRef={localVideoRef}
                cameraError={cameraError}
              />
            </CardContent>
          </Card>
        </Grid>

        {/* Sidebar: Countdown & Recognized List & Quick Mark */}
        <Grid item xs={12} md={4}>
          {/* Countdown Timer */}
          <Card sx={{ mb: 2.5, border: '1px solid #e0f2fe', bgcolor: '#ffffff' }}>
            <CardContent sx={{ p: 2.5 }}>
              <CountdownTimer
                durationMinutes={5}
                isActive={sessionStarted}
                onTimeUp={handleTimeUp}
              />
            </CardContent>
          </Card>

          {/* Registered Students Manual Mark Override */}
          <Card sx={{ mb: 2.5, border: '1px solid #e0f2fe', bgcolor: '#ffffff' }}>
            <CardContent sx={{ p: 2.5 }}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1.5 }}>
                <Typography variant="subtitle2" sx={{ fontWeight: 700, color: '#0f172a' }}>
                  Student Roster (Manual Mark)
                </Typography>
                <Chip
                  label={`${recognizedStudents.length}/${registeredStudents.length} Present`}
                  size="small"
                  sx={{ bgcolor: '#ecfdf5', color: '#059669', fontWeight: 700 }}
                />
              </Box>

              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1, maxHeight: 220, overflowY: 'auto' }}>
                {registeredStudents.map((s) => {
                  const isMarked = recognizedStudents.some(
                    (r) => r.registrationNumber === s.reg
                  );

                  return (
                    <Box
                      key={s.reg}
                      sx={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        p: 1.2,
                        borderRadius: 1.5,
                        bgcolor: '#f8fafc',
                        border: '1px solid #e2e8f0',
                      }}
                    >
                      <Box>
                        <Typography variant="body2" sx={{ fontWeight: 600, color: '#0f172a' }}>
                          {s.name}
                        </Typography>
                        <Typography variant="caption" sx={{ color: '#64748b' }}>
                          ID: {s.reg}
                        </Typography>
                      </Box>

                      {isMarked ? (
                        <Chip
                          icon={<CheckIcon />}
                          label="Marked"
                          size="small"
                          color="success"
                          sx={{ fontWeight: 700 }}
                        />
                      ) : (
                        <Button
                          size="small"
                          variant="outlined"
                          onClick={() => handleManualMark(s.reg)}
                          sx={{
                            fontSize: '0.75rem',
                            py: 0.5,
                            px: 1.2,
                            borderColor: '#0284c7',
                            color: '#0284c7',
                            bgcolor: '#f0f9ff',
                            textTransform: 'none',
                            fontWeight: 600,
                            '&:hover': {
                              borderColor: '#0369a1',
                              bgcolor: '#e0f2fe',
                            },
                          }}
                        >
                          Mark Present
                        </Button>
                      )}
                    </Box>
                  );
                })}
                {registeredStudents.length === 0 && (
                  <Typography variant="caption" sx={{ color: '#94a3b8', textAlign: 'center', py: 2 }}>
                    No registered students found. Add students in Admin Dashboard.
                  </Typography>
                )}
              </Box>
            </CardContent>
          </Card>

          {/* Live Recognized Students Stream */}
          <Card sx={{ border: '1px solid #e0f2fe', bgcolor: '#ffffff' }}>
            <CardContent sx={{ p: 2.5 }}>
              <RecognizedList students={recognizedStudents} />
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Snackbar notifications */}
      <Snackbar
        open={snackbar.open}
        autoHideDuration={4000}
        onClose={() => setSnackbar({ ...snackbar, open: false })}
        message={snackbar.message}
      />
    </Box>
  );
}
