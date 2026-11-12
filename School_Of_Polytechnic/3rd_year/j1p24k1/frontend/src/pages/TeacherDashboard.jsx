import { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Alert,
} from '@mui/material';
import {
  PlayArrow as PlayIcon,
  Today as TodayIcon,
  AssignmentTurnedIn as CompletedIcon,
  MenuBook as BookIcon,
  HourglassEmpty as RemainingIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { getSubjects } from '../services/studentService';
import { getAttendanceHistory, getProfessorStats } from '../services/attendanceService';

function StatCard({ title, value, icon, color = '#0284c7', bgColor = '#f0f9ff' }) {
  return (
    <Card
      sx={{
        height: '100%',
        bgcolor: '#ffffff',
        border: '1px solid #e2e8f0',
        boxShadow: '0 1px 3px rgba(0,0,0,0.05)',
      }}
    >
      <CardContent sx={{ p: 3 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Box>
            <Typography variant="body2" sx={{ color: '#64748b', fontWeight: 600, mb: 0.5 }}>
              {title}
            </Typography>
            <Typography variant="h3" sx={{ fontWeight: 800, color: '#0f172a' }}>
              {value}
            </Typography>
          </Box>
          <Box
            sx={{
              p: 1.5,
              borderRadius: 2,
              bgcolor: bgColor,
              color,
              display: 'flex',
              alignItems: 'center',
            }}
          >
            {icon}
          </Box>
        </Box>
      </CardContent>
    </Card>
  );
}

export default function TeacherDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [subjects, setSubjects] = useState([]);
  const [selectedSubject, setSelectedSubject] = useState('');
  const [todayCount, setTodayCount] = useState(0);
  const [profStats, setProfStats] = useState({
    assignedClasses: 20,
    completedClasses: 0,
    remainingClasses: 20,
  });
  const [error, setError] = useState('');

  useEffect(() => {
    if (!user) return;
    const teacherId = user.registrationNumber || user.uid;

    async function loadData() {
      try {
        const subjectRes = await getSubjects(teacherId);
        const loadedSubjects = subjectRes.subjects || [];
        setSubjects(loadedSubjects);
        if (loadedSubjects.length > 0) {
          setSelectedSubject((prev) => prev || loadedSubjects[0].subjectId);
        }

        const today = new Date().toISOString().split('T')[0];
        const historyRes = await getAttendanceHistory({ date: today });
        setTodayCount(historyRes.total || 0);

        const statsRes = await getProfessorStats(teacherId);
        if (statsRes?.stats) {
          setProfStats(statsRes.stats);
        }
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to load dashboard data.');
      }
    }

    loadData();
  }, [user]);

  const handleStartAttendance = () => {
    if (!selectedSubject) {
      setError('Please select a subject first.');
      return;
    }
    navigate('/teacher/attendance', { state: { subjectId: selectedSubject } });
  };

  return (
    <Box>
      <Box sx={{ mb: 4, pb: 2, borderBottom: '1px solid #e2e8f0' }}>
        <Typography variant="h5" sx={{ fontWeight: 800, color: '#0f172a', mb: 0.5 }}>
          Faculty Dashboard
        </Typography>
        <Typography variant="body2" sx={{ color: '#64748b' }}>
          Welcome back, <strong>{user?.name || 'Professor'}</strong> (ID: {user?.registrationNumber || user?.uid})!
        </Typography>
      </Box>

      {error && (
        <Alert severity="warning" onClose={() => setError('')} sx={{ mb: 3, borderRadius: 2 }}>
          {error}
        </Alert>
      )}

      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Classes Assigned"
            value={profStats.assignedClasses}
            icon={<BookIcon sx={{ fontSize: 28 }} />}
            color="#0284c7"
            bgColor="#f0f9ff"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Classes Completed"
            value={profStats.completedClasses}
            icon={<CompletedIcon sx={{ fontSize: 28 }} />}
            color="#10b981"
            bgColor="#ecfdf5"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Classes Remaining"
            value={profStats.remainingClasses}
            icon={<RemainingIcon sx={{ fontSize: 28 }} />}
            color="#f59e0b"
            bgColor="#fffbeb"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Today's Attendance"
            value={todayCount}
            icon={<TodayIcon sx={{ fontSize: 28 }} />}
            color="#0ea5e9"
            bgColor="#e0f2fe"
          />
        </Grid>
      </Grid>

      <Card sx={{ border: '1px solid #e0f2fe', bgcolor: '#ffffff' }}>
        <CardContent sx={{ p: 4 }}>
          <Typography variant="h6" sx={{ fontWeight: 700, mb: 1, color: '#0f172a' }}>
            Start Live Attendance Session
          </Typography>
          <Typography variant="body2" sx={{ color: '#64748b', mb: 3 }}>
            Select your assigned course to launch the AI camera stream, review recognized students, and finalize attendance.
          </Typography>

          <Grid container spacing={3} alignItems="center">
            <Grid item xs={12} sm={7}>
              <FormControl fullWidth size="medium">
                <InputLabel id="subject-select-label">Select Course / Subject</InputLabel>
                <Select
                  labelId="subject-select-label"
                  id="subject-select"
                  value={selectedSubject}
                  onChange={(e) => {
                    setSelectedSubject(e.target.value);
                    setError('');
                  }}
                  label="Select Course / Subject"
                  sx={{ bgcolor: '#ffffff' }}
                >
                  {subjects.map((sub) => (
                    <MenuItem key={sub.subjectId} value={sub.subjectId}>
                      <strong>{sub.code || sub.subjectId}</strong> — {sub.subjectName}
                    </MenuItem>
                  ))}
                  {subjects.length === 0 && (
                    <MenuItem disabled>No subjects assigned yet.</MenuItem>
                  )}
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={5}>
              <Button
                id="start-attendance-btn"
                variant="contained"
                size="large"
                fullWidth
                disabled={!selectedSubject}
                startIcon={<PlayIcon />}
                onClick={handleStartAttendance}
                sx={{
                  py: 1.8,
                  bgcolor: '#0284c7',
                  fontSize: '1rem',
                  fontWeight: 700,
                  '&:hover': { bgcolor: '#0369a1' },
                }}
              >
                Launch Attendance Session
              </Button>
            </Grid>
          </Grid>
        </CardContent>
      </Card>
    </Box>
  );
}
