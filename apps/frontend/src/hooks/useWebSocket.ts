import { useEffect, useRef } from 'react';
import { useLiveStore } from '../store/liveStore';

export function useWebSocket(url: string = import.meta.env.VITE_WS_URL || 'ws://localhost:8001/ws/live') {
  const addEvent = useLiveStore((state) => state.addEvent);
  const setWsConnected = useLiveStore((state) => state.setWsConnected);
  const socketRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let reconnectTimeout: ReturnType<typeof setTimeout>;

    function connect() {
      try {
        const ws = new WebSocket(url);
        socketRef.current = ws;

        ws.onopen = () => {
          setWsConnected(true);
        };

        ws.onmessage = (messageEvent) => {
          try {
            const data = JSON.parse(messageEvent.data);
            if (data && (data.station_id || data.id)) {
              addEvent(data);
            }
          } catch (err) {
            console.error('[WebSocket] JSON parse error:', err);
          }
        };

        ws.onerror = (error) => {
          console.warn('[WebSocket] Connection error:', error);
          setWsConnected(false);
        };

        ws.onclose = () => {
          setWsConnected(false);
          reconnectTimeout = setTimeout(() => {
            connect();
          }, 3000);
        };
      } catch (e) {
        setWsConnected(false);
        reconnectTimeout = setTimeout(connect, 3000);
      }
    }

    connect();

    return () => {
      clearTimeout(reconnectTimeout);
      if (socketRef.current) {
        socketRef.current.close();
      }
    };
  }, [url, addEvent, setWsConnected]);
}
