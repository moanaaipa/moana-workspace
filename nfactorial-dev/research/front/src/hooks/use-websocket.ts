import { WEBSOCKET_URL } from '@/services';
import { useEffect, useRef, useCallback } from 'react';

const useWebSocket = (
  onMessage: (message: any) => void,
  chatId: string | undefined
) => {
  const socketRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const intentionalCloseRef = useRef(false);

  const connectWebSocket = useCallback(() => {
    if (chatId) {
      intentionalCloseRef.current = false;
      const websocketUrl = `${WEBSOCKET_URL}/ws/${chatId}`;
      socketRef.current = new WebSocket(websocketUrl);

      socketRef.current.onopen = () => {
        console.log('WebSocket connection established');
      };

      socketRef.current.onmessage = (event) => {
        if (process.env.NODE_ENV === 'development') {
          console.log(JSON.parse(event.data));
        }
        if (onMessage) onMessage(JSON.parse(event.data));
      };

      socketRef.current.onerror = (error) => {
        console.error('WebSocket error:', error);
      };

      socketRef.current.onclose = () => {
        if (!intentionalCloseRef.current) {
          console.warn('WebSocket closed, reconnecting...');
          reconnectTimeoutRef.current = setTimeout(connectWebSocket, 5000);
        }
      };
    }
  }, [chatId]);

  useEffect(() => {
    if (chatId) {
      connectWebSocket();
      return () => {
        if (socketRef.current) {
          socketRef.current.close();
        }
        if (reconnectTimeoutRef.current) {
          clearTimeout(reconnectTimeoutRef.current);
        }
      };
    }
  }, [chatId, connectWebSocket]);

  return { closeWebSocket: () => socketRef.current?.close() };
};

export default useWebSocket;
