import { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  Avatar,
  Chip,
  Divider,
  CircularProgress,
} from '@mui/material';
import {
  Person as PersonIcon,
  Email as EmailIcon,
  School as SchoolIcon,
  Badge as BadgeIcon,
} from '@mui/icons-material';
import { doc, getDoc } from 'firebase/firestore';
import { db } from '../firebase';
import { useAuth } from '../hooks/useAuth';

export default function StudentProfile() {
  const { user } = useAuth();
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadProfile();
  }, [user]);

  const loadProfile = async () => {
    if (!user) return;
    try {
      const userDoc = await getDoc(doc(db, 'users', user.uid));
      if (userDoc.exists()) {
        setProfile(userDoc.data());
      }

      // Also try to get student data
      const regNumber = userDoc.data()?.registrationNumber;
      if (regNumber) {
        const studentDoc = await getDoc(doc(db, 'students', regNumber));
        if (studentDoc.exists()) {
          setProfile((prev) => ({ ...prev, ...studentDoc.data(), registrationNumber: regNumber }));
        }
      }
    } catch (err) {
      console.error('Error loading profile:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
        <CircularProgress sx={{ color: '#6C63FF' }} />
      </Box>
    );
  }

  const InfoRow = ({ icon, label, value }) => (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, py: 1.5 }}>
      <Box sx={{ color: '#6C63FF', display: 'flex' }}>{icon}</Box>
      <Box>
        <Typography variant="caption" sx={{ color: '#64748B', fontWeight: 600 }}>
          {label}
        </Typography>
        <Typography variant="body1" sx={{ fontWeight: 500 }}>
          {value || 'Not set'}
        </Typography>
      </Box>
    </Box>
  );

  return (
    <Box>
      <Typography variant="h4" sx={{ fontWeight: 800, mb: 4 }}>
        My Profile
      </Typography>

      <Grid container spacing={3}>
        <Grid item xs={12} md={5}>
          <Card>
            <CardContent sx={{ p: 4, textAlign: 'center' }}>
              <Avatar
                sx={{
                  width: 120,
                  height: 120,
                  mx: 'auto',
                  mb: 2,
                  bgcolor: '#6C63FF',
                  fontSize: '2.5rem',
                  fontWeight: 800,
                  boxShadow: '0 8px 30px rgba(108, 99, 255, 0.3)',
                }}
              >
                {(profile?.name?.[0] || user?.email?.[0] || 'U').toUpperCase()}
              </Avatar>
              <Typography variant="h5" sx={{ fontWeight: 700, mb: 0.5 }}>
                {profile?.name || 'Student'}
              </Typography>
              <Chip
                label="Student"
                size="small"
                sx={{
                  background: 'linear-gradient(135deg, #00D9FF, #00A8C6)',
                  color: '#fff',
                  fontWeight: 600,
                }}
              />
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={7}>
          <Card>
            <CardContent sx={{ p: 4 }}>
              <Typography variant="h6" sx={{ fontWeight: 700, mb: 2 }}>
                Personal Information
              </Typography>
              <Divider sx={{ mb: 2, borderColor: 'rgba(148, 163, 184, 0.08)' }} />

              <InfoRow
                icon={<BadgeIcon />}
                label="Registration Number"
                value={profile?.registrationNumber}
              />
              <InfoRow
                icon={<PersonIcon />}
                label="Full Name"
                value={profile?.name}
              />
              <InfoRow
                icon={<EmailIcon />}
                label="Email"
                value={profile?.email || user?.email}
              />
              <InfoRow
                icon={<SchoolIcon />}
                label="Branch"
                value={profile?.branch}
              />
              <InfoRow
                icon={<SchoolIcon />}
                label="Semester"
                value={profile?.semester}
              />
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
}
