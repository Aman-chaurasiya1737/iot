import { Box, Typography } from '@mui/material';
import VideocamOffIcon from '@mui/icons-material/VideocamOff';
import VideocamIcon from '@mui/icons-material/Videocam';

/**
 * LiveFeed — displays the webcam feed during an attendance session.
 *
 * Two layers:
 *   1. Local <video> element from getUserMedia() — instant, zero-latency preview
 *   2. Annotated JPEG from the backend (face boxes + names) overlaid on top
 *
 * Props:
 *   frame       — base64 JPEG string from backend (with face annotations)
 *   isActive    — whether the session is running
 *   localVideoRef — ref to attach to the <video> element (from useAttendance)
 *   cameraError — error string if camera permission was denied
 */
export default function LiveFeed({ frame, isActive, localVideoRef, cameraError }) {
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
        boxShadow: isActive ? '0 0 30px rgba(108, 99, 255, 0.15)' : 'none',
        transition: 'all 0.3s ease',
      }}
    >
      {/* Layer 1: Local video preview — always visible when camera is active */}
      <video
        ref={localVideoRef}
        muted
        playsInline
        autoPlay
        style={{
          position: 'absolute',
          inset: 0,
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          display: isActive ? 'block' : 'none',
        }}
      />

      {/* Layer 2: Annotated frame from backend — overlaid on top of local video */}
      {frame && isActive && (
        <img
          src={`data:image/jpeg;base64,${frame}`}
          alt="Annotated Camera Feed"
          style={{
            position: 'absolute',
            inset: 0,
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            display: 'block',
          }}
        />
      )}

      {/* Placeholder when session is not active */}
      {!isActive && !cameraError && (
        <Box
          sx={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            width: '100%',
            height: '100%',
            gap: 1,
            color: '#64748B',
          }}
        >
          <VideocamIcon sx={{ fontSize: 48, opacity: 0.3 }} />
          <Typography variant="body2" sx={{ opacity: 0.5, fontWeight: 500 }}>
            Camera inactive — start a session to begin
          </Typography>
        </Box>
      )}

      {/* Camera permission / error state */}
      {cameraError && (
        <Box
          sx={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            width: '100%',
            height: '100%',
            gap: 1.5,
            color: '#ef4444',
            px: 3,
            textAlign: 'center',
          }}
        >
          <VideocamOffIcon sx={{ fontSize: 48 }} />
          <Typography variant="body2" sx={{ fontWeight: 600 }}>
            {cameraError}
          </Typography>
        </Box>
      )}

      {/* LIVE indicator */}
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

      {/* USB Webcam badge */}
      {isActive && (
        <Box
          sx={{
            position: 'absolute',
            top: 16,
            right: 16,
            display: 'flex',
            alignItems: 'center',
            gap: 0.5,
            bgcolor: 'rgba(0,0,0,0.6)',
            backdropFilter: 'blur(8px)',
            borderRadius: 2,
            px: 1.5,
            py: 0.5,
            color: '#94a3b8',
            fontSize: '0.7rem',
            fontWeight: 600,
          }}
        >
          <VideocamIcon sx={{ fontSize: 14 }} />
          USB WEBCAM
        </Box>
      )}
    </Box>
  );
}
