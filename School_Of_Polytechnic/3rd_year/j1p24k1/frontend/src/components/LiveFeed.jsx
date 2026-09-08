import { Box } from '@mui/material';

/**
 * LiveFeed — displays the webcam stream from WebSocket.
 * Receives base64 JPEG frames and renders them as an image.
 */
export default function LiveFeed({ frame, isActive }) {
  return (
    <Box
      sx={{
        position: 'relative',
        width: '100%',
        aspectRatio: '4/3',
        borderRadius: 3,
        overflow: 'hidden',
        background: '#000',
        border: isActive
          ? '2px solid rgba(108, 99, 255, 0.5)'
          : '2px solid rgba(148, 163, 184, 0.1)',
        boxShadow: isActive
          ? '0 0 30px rgba(108, 99, 255, 0.15)'
          : 'none',
        transition: 'all 0.3s ease',
      }}
    >
      {frame ? (
        <img
          src={`data:image/jpeg;base64,${frame}`}
          alt="Live Camera Feed"
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            display: 'block',
          }}
        />
      ) : (
        <Box
          sx={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            width: '100%',
            height: '100%',
            color: '#64748B',
            fontSize: '1.1rem',
            fontWeight: 500,
          }}
        >
          {isActive ? 'Connecting to camera...' : 'Camera inactive'}
        </Box>
      )}

      {/* Live indicator */}
      {isActive && (
        <Box
          sx={{
            position: 'absolute',
            top: 16,
            left: 16,
            display: 'flex',
            alignItems: 'center',
            gap: 1,
            bgcolor: 'rgba(0,0,0,0.6)',
            backdropFilter: 'blur(8px)',
            borderRadius: 2,
            px: 1.5,
            py: 0.5,
          }}
        >
          <Box
            sx={{
              width: 8,
              height: 8,
              borderRadius: '50%',
              bgcolor: '#FF5252',
              animation: 'pulse 1.5s infinite',
              '@keyframes pulse': {
                '0%': { opacity: 1, transform: 'scale(1)' },
                '50%': { opacity: 0.5, transform: 'scale(1.3)' },
                '100%': { opacity: 1, transform: 'scale(1)' },
              },
            }}
          />
          <Box sx={{ color: '#fff', fontSize: '0.75rem', fontWeight: 700, letterSpacing: '0.05em' }}>
            LIVE
          </Box>
        </Box>
      )}
    </Box>
  );
}
