import { useState, useEffect } from 'react';
import { Box, Typography, CircularProgress } from '@mui/material';

/**
 * CountdownTimer — circular countdown display for attendance sessions.
 * Shows remaining time with an animated circular progress indicator.
 */
export default function CountdownTimer({ endTime, isActive, onTimeUp }) {
  const [timeRemaining, setTimeRemaining] = useState(0);
  const [totalDuration, setTotalDuration] = useState(300); // 5 minutes default

  useEffect(() => {
    if (!endTime || !isActive) {
      setTimeRemaining(0);
      return;
    }

    const end = new Date(endTime).getTime();
    const now = Date.now();
    const total = Math.max(0, Math.floor((end - now) / 1000));
    setTotalDuration(300); // 5 minutes

    const interval = setInterval(() => {
      const remaining = Math.max(0, Math.floor((end - Date.now()) / 1000));
      setTimeRemaining(remaining);

      if (remaining <= 0) {
        clearInterval(interval);
        if (onTimeUp) onTimeUp();
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [endTime, isActive, onTimeUp]);

  const minutes = Math.floor(timeRemaining / 60);
  const seconds = timeRemaining % 60;
  const progress = totalDuration > 0 ? (timeRemaining / totalDuration) * 100 : 0;

  // Color changes based on remaining time
  const getColor = () => {
    if (timeRemaining <= 30) return '#FF5252';
    if (timeRemaining <= 60) return '#FFD740';
    return '#6C63FF';
  };

  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: 1,
      }}
    >
      <Box sx={{ position: 'relative', display: 'inline-flex' }}>
        {/* Background circle */}
        <CircularProgress
          variant="determinate"
          value={100}
          size={140}
          thickness={4}
          sx={{ color: 'rgba(148, 163, 184, 0.1)' }}
        />
        {/* Progress circle */}
        <CircularProgress
          variant="determinate"
          value={progress}
          size={140}
          thickness={4}
          sx={{
            color: getColor(),
            position: 'absolute',
            left: 0,
            transition: 'color 0.5s ease',
            '& .MuiCircularProgress-circle': {
              strokeLinecap: 'round',
              transition: 'stroke-dashoffset 0.5s ease',
            },
          }}
        />
        {/* Time display */}
        <Box
          sx={{
            top: 0,
            left: 0,
            bottom: 0,
            right: 0,
            position: 'absolute',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <Typography
            variant="h3"
            sx={{
              fontWeight: 800,
              color: getColor(),
              fontFamily: '"Inter", monospace',
              lineHeight: 1,
              transition: 'color 0.5s ease',
            }}
          >
            {String(minutes).padStart(2, '0')}:{String(seconds).padStart(2, '0')}
          </Typography>
          <Typography
            variant="caption"
            sx={{ color: '#64748B', fontWeight: 600, mt: 0.5 }}
          >
            {isActive ? 'REMAINING' : 'ENDED'}
          </Typography>
        </Box>
      </Box>
    </Box>
  );
}
