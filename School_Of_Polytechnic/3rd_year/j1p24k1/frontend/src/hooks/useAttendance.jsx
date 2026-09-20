import { useState, useEffect, useRef, useCallback } from 'react';

/**
 * Hook to manage WebSocket connection for live attendance streaming.
 */
export function useAttendance() {
  const [isConnected, setIsConnected] = useState(false);
  const [currentFrame, setCurrentFrame] = useState(null);
  const [recognizedStudents, setRecognizedStudents] = useState([]);
  const [sessionInfo, setSessionInfo] = useState(null);
  const [isSessionActive, setIsSessionActive] = useState(false);
  const wsRef = useRef(null);

  const connect = useCallback(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const isLocalhost = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';
    // On localhost, Vite proxies /ws to backend; on LAN, connect directly to backend port 8000
    const wsHost = isLocalhost
      ? window.location.host
      : `${window.location.hostname}:8000`;
    const wsUrl = `${protocol}//${wsHost}/ws/attendance`;

    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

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
      } catch (err) {
        console.error('WebSocket message parse error:', err);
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

  const resetSession = useCallback(() => {
    setRecognizedStudents([]);
    setCurrentFrame(null);
    setSessionInfo(null);
    setIsSessionActive(false);
  }, []);

  useEffect(() => {
    return () => {
      disconnect();
    };
  }, [disconnect]);

  return {
    isConnected,
    currentFrame,
    recognizedStudents,
    sessionInfo,
    isSessionActive,
    connect,
    disconnect,
    resetSession,
  };
}
