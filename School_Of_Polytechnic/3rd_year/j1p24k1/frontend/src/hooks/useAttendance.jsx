import { useState, useEffect, useRef, useCallback } from 'react';

/**
 * Hook to manage WebSocket connection and browser camera streaming for live attendance.
 *
 * In browser camera mode (default/cloud):
 *   - Opens the user's USB webcam via getUserMedia()
 *   - Captures frames from a canvas at ~10fps
 *   - Sends binary JPEG frames to the backend over WebSocket
 *   - Receives annotated frames + recognition results back
 *
 * In server camera mode (local only):
 *   - No camera access from browser
 *   - WebSocket receives frames broadcasted by the backend's recognition loop
 */
export function useAttendance() {
  const [isConnected, setIsConnected] = useState(false);
  const [currentFrame, setCurrentFrame] = useState(null);
  const [recognizedStudents, setRecognizedStudents] = useState([]);
  const [sessionInfo, setSessionInfo] = useState(null);
  const [isSessionActive, setIsSessionActive] = useState(false);
  const [cameraError, setCameraError] = useState(null);

  const wsRef = useRef(null);
  const localVideoRef = useRef(null);       // <video> element for local webcam preview
  const canvasRef = useRef(null);           // offscreen canvas for frame capture
  const streamRef = useRef(null);           // MediaStream from getUserMedia
  const frameIntervalRef = useRef(null);    // setInterval handle for frame sending

  // ── WebSocket connection ──────────────────────────────────

  const connect = useCallback(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const isLocalhost =
      window.location.hostname === 'localhost' ||
      window.location.hostname === '127.0.0.1';
    // On localhost, Vite proxies /ws to backend; on production, connect directly
    const wsHost = isLocalhost
      ? window.location.host
      : window.location.host; // Same host in single-container deployment
    const wsUrl = `${protocol}//${wsHost}/ws/attendance`;

    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;
    ws.binaryType = 'arraybuffer'; // Enable binary frame receiving

    ws.onopen = () => {
      console.log('WebSocket connected');
      setIsConnected(true);
    };

    ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);

        switch (message.type) {
          case 'frame':
            setCurrentFrame(message.data.frame);
            setSessionInfo(message.data.sessionInfo);
            if (message.data.sessionInfo) {
              setIsSessionActive(message.data.sessionInfo.status === 'active');
            }
            break;

          case 'student_recognized':
            setRecognizedStudents((prev) => {
              const exists = prev.find(
                (s) => s.registrationNumber === message.data.registrationNumber
              );
              if (exists) return prev;
              return [message.data, ...prev];
            });
            break;

          case 'session_end':
            setIsSessionActive(false);
            setCurrentFrame(null);
            break;

          default:
            break;
        }
      } catch {
        // Binary frame echoes or non-JSON messages — safely ignored
      }
    };

    ws.onclose = () => {
      console.log('WebSocket disconnected');
      setIsConnected(false);
    };

    ws.onerror = (err) => {
      console.error('WebSocket error:', err);
    };
  }, []);

  const disconnect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsConnected(false);
  }, []);

  // ── Browser camera streaming ──────────────────────────────

  /**
   * Start the browser's USB webcam and stream JPEG frames to the backend.
   * Call this when the attendance session starts.
   */
  const startBrowserCamera = useCallback(async () => {
    setCameraError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' },
        audio: false,
      });

      streamRef.current = stream;

      // Attach to local <video> element if ref is set
      if (localVideoRef.current) {
        localVideoRef.current.srcObject = stream;
        await localVideoRef.current.play().catch(() => {});
      }

      // Create offscreen canvas for frame extraction
      const canvas = document.createElement('canvas');
      canvas.width = 640;
      canvas.height = 480;
      canvasRef.current = canvas;

      // Send frames at ~10fps over WebSocket
      frameIntervalRef.current = setInterval(() => {
        const ws = wsRef.current;
        if (!ws || ws.readyState !== WebSocket.OPEN) return;

        const video = localVideoRef.current;
        if (!video || video.readyState < 2) return; // Not ready

        const ctx = canvas.getContext('2d');
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

        canvas.toBlob(
          (blob) => {
            if (!blob) return;
            blob.arrayBuffer().then((buf) => {
              if (ws.readyState === WebSocket.OPEN) {
                ws.send(buf);
              }
            });
          },
          'image/jpeg',
          0.75 // 75% quality — good balance of quality vs bandwidth
        );
      }, 100); // 10fps

      console.log('Browser camera started, streaming frames to backend');
    } catch (err) {
      const msg =
        err.name === 'NotAllowedError'
          ? 'Camera permission denied. Please allow camera access in your browser.'
          : err.name === 'NotFoundError'
          ? 'No camera found. Please connect a USB webcam.'
          : `Camera error: ${err.message}`;
      setCameraError(msg);
      console.error('Camera error:', err);
    }
  }, []);

  /**
   * Stop streaming and release the webcam.
   * Call this when the session stops.
   */
  const stopBrowserCamera = useCallback(() => {
    if (frameIntervalRef.current) {
      clearInterval(frameIntervalRef.current);
      frameIntervalRef.current = null;
    }

    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

    if (localVideoRef.current) {
      localVideoRef.current.srcObject = null;
    }

    console.log('Browser camera stopped');
  }, []);

  const resetSession = useCallback(() => {
    setRecognizedStudents([]);
    setCurrentFrame(null);
    setSessionInfo(null);
    setIsSessionActive(false);
    setCameraError(null);
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopBrowserCamera();
      disconnect();
    };
  }, [stopBrowserCamera, disconnect]);

  return {
    isConnected,
    currentFrame,
    recognizedStudents,
    sessionInfo,
    isSessionActive,
    cameraError,
    localVideoRef,   // Attach to a <video> element in the component
    connect,
    disconnect,
    startBrowserCamera,
    stopBrowserCamera,
    resetSession,
  };
}
