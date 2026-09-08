import { Box, Typography, Tooltip } from '@mui/material';
import { useMemo } from 'react';

/**
 * AttendanceCalendar — heatmap-style calendar showing attendance days.
 */
export default function AttendanceCalendar({ records = [] }) {
  const calendarData = useMemo(() => {
    const today = new Date();
    const year = today.getFullYear();
    const month = today.getMonth();

    // Count attendance per day for current month
    const dayCounts = {};
    records.forEach((record) => {
      const date = record.date;
      if (date) {
        dayCounts[date] = (dayCounts[date] || 0) + 1;
      }
    });

    // Generate calendar grid
    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const monthName = today.toLocaleDateString('en-US', { month: 'long', year: 'numeric' });

    const days = [];
    // Empty cells for days before first day
    for (let i = 0; i < firstDay; i++) {
      days.push({ day: null, date: null, count: 0 });
    }
    // Actual days
    for (let d = 1; d <= daysInMonth; d++) {
      const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
      days.push({ day: d, date: dateStr, count: dayCounts[dateStr] || 0 });
    }

    return { days, monthName };
  }, [records]);

  const getColor = (count) => {
    if (count === 0) return 'rgba(148, 163, 184, 0.06)';
    if (count === 1) return 'rgba(108, 99, 255, 0.25)';
    if (count <= 3) return 'rgba(108, 99, 255, 0.5)';
    return 'rgba(108, 99, 255, 0.8)';
  };

  const weekdays = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

  return (
    <Box>
      <Typography variant="h6" sx={{ fontWeight: 700, mb: 2, fontSize: '1rem' }}>
        {calendarData.monthName}
      </Typography>

      {/* Weekday headers */}
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: 0.5, mb: 0.5 }}>
        {weekdays.map((day) => (
          <Box
            key={day}
            sx={{
              textAlign: 'center',
              fontSize: '0.7rem',
              color: '#64748B',
              fontWeight: 600,
              py: 0.5,
            }}
          >
            {day}
          </Box>
        ))}
      </Box>

      {/* Calendar grid */}
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: 0.5 }}>
        {calendarData.days.map((cell, idx) => (
          <Tooltip
            key={idx}
            title={cell.day ? `${cell.date}: ${cell.count} classes` : ''}
            arrow
          >
            <Box
              sx={{
                aspectRatio: '1',
                borderRadius: 1.5,
                bgcolor: cell.day ? getColor(cell.count) : 'transparent',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '0.75rem',
                color: cell.count > 0 ? '#F1F5F9' : '#4A5568',
                fontWeight: cell.count > 0 ? 700 : 400,
                cursor: cell.day ? 'pointer' : 'default',
                transition: 'all 0.2s ease',
                '&:hover': cell.day ? {
                  transform: 'scale(1.1)',
                  bgcolor: 'rgba(108, 99, 255, 0.4)',
                } : {},
              }}
            >
              {cell.day}
            </Box>
          </Tooltip>
        ))}
      </Box>

      {/* Legend */}
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mt: 2, justifyContent: 'center' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <Box sx={{ width: 12, height: 12, borderRadius: 0.5, bgcolor: 'rgba(148, 163, 184, 0.06)' }} />
          <Typography variant="caption" sx={{ color: '#64748B' }}>Absent</Typography>
        </Box>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <Box sx={{ width: 12, height: 12, borderRadius: 0.5, bgcolor: 'rgba(108, 99, 255, 0.5)' }} />
          <Typography variant="caption" sx={{ color: '#64748B' }}>Present</Typography>
        </Box>
      </Box>
    </Box>
  );
}
