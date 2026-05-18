'use client';
import { useState, useEffect, useCallback, useRef } from 'react';
import { WS_BASE_URL } from '@/lib/constants';
import type { RenderProgressMessage } from '@/types';

export function useWebSocket(jobId: string | null) {
  const [progress, setProgress] = useState<RenderProgressMessage | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!jobId) return;

    const ws = new WebSocket(`${WS_BASE_URL}/ws/render/${jobId}`);
    wsRef.current = ws;

    ws.onopen = () => setIsConnected(true);

    ws.onmessage = (event) => {
      try {
        const data: RenderProgressMessage = JSON.parse(event.data);
        setProgress(data);
      } catch {
        // ignore parse errors
      }
    };

    ws.onclose = () => {
      setIsConnected(false);
    };

    ws.onerror = () => {
      setIsConnected(false);
    };

    return () => {
      ws.close();
      wsRef.current = null;
    };
  }, [jobId]);

  const disconnect = useCallback(() => {
    wsRef.current?.close();
  }, []);

  return { progress, isConnected, disconnect };
}
