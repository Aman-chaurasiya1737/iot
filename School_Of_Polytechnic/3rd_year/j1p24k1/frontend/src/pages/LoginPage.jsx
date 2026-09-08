import { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  TextField,
  Button,
  Typography,
  Alert,
  CircularProgress,
  InputAdornment,
  IconButton,
  Divider,
  FormControlLabel,
  Checkbox,
} from '@mui/material';
import {
  Visibility,
  VisibilityOff,
  Badge as BadgeIcon,
  Lock as LockIcon,
  FaceRetouchingNatural as FaceIcon,
  Login as LoginIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { loginDynamic } from '../services/authService';
import { useAuth } from '../hooks/useAuth';

export default function LoginPage() {
  const { user, role } = useAuth();
  const navigate = useNavigate();

  const [id, setId] = useState(() => localStorage.getItem('smartattend_saved_id') || '12401883');
  const [password, setPassword] = useState('admin');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // If already logged in, redirect automatically to their dashboard
  useEffect(() => {
    if (user && role) {
      if (role === 'admin') navigate('/admin');
      else if (role === 'teacher') navigate('/teacher');
      else if (role === 'student') navigate('/student');
    }
  }, [user, role, navigate]);

  const handleLogin = async (e) => {
    if (e) e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const loggedUser = await loginDynamic(id, password);

      if (rememberMe) {
        localStorage.setItem('smartattend_saved_id', id.trim());
      } else {
        localStorage.removeItem('smartattend_saved_id');
      }

      // Route dynamically based on user role
      if (loggedUser.role === 'admin') {
        navigate('/admin');
      } else if (loggedUser.role === 'teacher') {
        navigate('/teacher');
      } else {
        navigate('/student');
      }
    } catch (err) {
      console.error('Login error:', err);
      setError(err.message || 'Login failed. Please check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  const handleQuickFill = (presetId) => {
    setId(presetId);
    setPassword('admin');
  };

  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 50%, #f8fafc 100%)',
        p: 2,
      }}
    >
      <Card
        sx={{
          width: '100%',
          maxWidth: 440,
          bgcolor: '#ffffff',
          borderRadius: 3,
          border: '1px solid #bae6fd',
          boxShadow: '0 8px 30px rgba(2, 132, 199, 0.08)',
        }}
      >
        {/* Header Branding */}
        <Box
          sx={{
            textAlign: 'center',
            pt: 4,
            pb: 2,
            px: 3,
          }}
        >
          <Box
            sx={{
              display: 'inline-flex',
              p: 1.5,
              borderRadius: 3,
              bgcolor: '#e0f2fe',
              color: '#0284c7',
              mb: 1.5,
            }}
          >
            <FaceIcon sx={{ fontSize: 36 }} />
          </Box>
          <Typography
            variant="h4"
            sx={{
              fontWeight: 800,
              color: '#0284c7',
              mb: 0.5,
              letterSpacing: '-0.02em',
            }}
          >
            SmartAttend
          </Typography>
          <Typography variant="body2" sx={{ color: '#64748b' }}>
            Face Recognition Attendance System
          </Typography>
        </Box>

        <CardContent sx={{ px: 3.5, pb: 4, pt: 1 }}>
          {error && (
            <Alert
              severity="error"
              onClose={() => setError('')}
              sx={{
                mb: 2.5,
                borderRadius: 2,
                fontSize: '0.85rem',
              }}
            >
              {error}
            </Alert>
          )}

          {/* Unified Dynamic Login Form */}
          <Box component="form" onSubmit={handleLogin}>
            <TextField
              id="id-input"
              fullWidth
              label="Registration No. / ID"
              placeholder="e.g. 12401883, 12345, or admin"
              value={id}
              onChange={(e) => setId(e.target.value)}
              required
              sx={{ mb: 2.5 }}
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start">
                    <BadgeIcon sx={{ color: '#0284c7', fontSize: 20 }} />
                  </InputAdornment>
                ),
              }}
            />

            <TextField
              id="password-input"
              fullWidth
              label="Password"
              type={showPassword ? 'text' : 'password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              sx={{ mb: 1.5 }}
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start">
                    <LockIcon sx={{ color: '#0284c7', fontSize: 20 }} />
                  </InputAdornment>
                ),
                endAdornment: (
                  <InputAdornment position="end">
                    <IconButton
                      onClick={() => setShowPassword(!showPassword)}
                      edge="end"
                      size="small"
                      sx={{ color: '#64748b' }}
                    >
                      {showPassword ? <VisibilityOff /> : <Visibility />}
                    </IconButton>
                  </InputAdornment>
                ),
              }}
            />

            <FormControlLabel
              control={
                <Checkbox
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  size="small"
                  sx={{ color: '#0284c7', '&.Mui-checked': { color: '#0284c7' } }}
                />
              }
              label={
                <Typography variant="body2" sx={{ color: '#64748b', fontSize: '0.85rem' }}>
                  Remember login ID on this device
                </Typography>
              }
              sx={{ mb: 2.5 }}
            />

            <Button
              id="login-button"
              type="submit"
              fullWidth
              variant="contained"
              size="large"
              disabled={loading}
              startIcon={!loading && <LoginIcon />}
              sx={{
                py: 1.3,
                fontSize: '1rem',
                fontWeight: 700,
                borderRadius: 2,
                bgcolor: '#0284c7',
                '&:hover': { bgcolor: '#0369a1' },
              }}
            >
              {loading ? <CircularProgress size={24} sx={{ color: '#fff' }} /> : 'Sign In'}
            </Button>
          </Box>

          <Divider sx={{ my: 3, borderColor: '#e2e8f0' }}>
            <Typography variant="caption" sx={{ color: '#94a3b8', fontWeight: 600 }}>
              QUICK TEST LOGINS
            </Typography>
          </Divider>

          {/* Quick preset chips */}
          <Box sx={{ display: 'flex', gap: 1, justifyContent: 'center', flexWrap: 'wrap' }}>
            <Button
              size="small"
              variant="outlined"
              onClick={() => handleQuickFill('12401883')}
              sx={{
                fontSize: '0.75rem',
                borderColor: '#bae6fd',
                color: '#0284c7',
                '&:hover': { borderColor: '#0284c7', bgcolor: '#f0f9ff' },
              }}
            >
              Student (12401883)
            </Button>

            <Button
              size="small"
              variant="outlined"
              onClick={() => handleQuickFill('12345')}
              sx={{
                fontSize: '0.75rem',
                borderColor: '#bae6fd',
                color: '#0284c7',
                '&:hover': { borderColor: '#0284c7', bgcolor: '#f0f9ff' },
              }}
            >
              Professor (12345)
            </Button>

            <Button
              size="small"
              variant="outlined"
              onClick={() => handleQuickFill('admin')}
              sx={{
                fontSize: '0.75rem',
                borderColor: '#bae6fd',
                color: '#0284c7',
                '&:hover': { borderColor: '#0284c7', bgcolor: '#f0f9ff' },
              }}
            >
              Admin (admin)
            </Button>
          </Box>

          <Typography
            variant="caption"
            sx={{
              display: 'block',
              textAlign: 'center',
              mt: 2,
              color: '#94a3b8',
              fontSize: '0.75rem',
            }}
          >
            System detects role automatically from ID (7 digits: Student, 5 digits: Professor, admin: Admin)
          </Typography>
        </CardContent>
      </Card>
    </Box>
  );
}
