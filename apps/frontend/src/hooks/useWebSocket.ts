import { useEffect } from 'react';
import { useLiveStore } from '../store/liveStore';

export function useWebSocket(url: string = 'ws://localhost:8000/ws/live') {
  const addEvent = useLiveStore((state) => state.addEvent);

  useEffect(() => {
    const ws = new WebSocket(url);
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data && data.station_id) {
          addEvent(data);
        }
      } catch (err) {
        console.error('WS Parse Error', err);
      }
    };
    return () => ws.close();
  }, [url, addEvent]);
}
