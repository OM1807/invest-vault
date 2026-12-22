import { useCallback, useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Bell } from 'lucide-react';
import { api, getAccessToken } from '@/lib/api';

const WS_BASE_URL = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000';

interface Notice {
  id: number;
  text: string;
  link: string;
  is_read: boolean;
  created_at: string;
}

export default function NotificationBell() {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [items, setItems] = useState<Notice[]>([]);
  const [unread, setUnread] = useState(0);
  const [open, setOpen] = useState(false);

  const load = useCallback(
    () =>
      api
        .get<{ unread: number; results: Notice[] }>('/notifications/')
        .then((res) => {
          setItems(res.data.results);
          setUnread(res.data.unread);
        })
        .catch(() => {}),
    [],
  );

  const markRead = useCallback(
    (id?: number) => api.post('/notifications/', id ? { id } : {}).then(load).catch(() => {}),
    [load],
  );

  useEffect(() => {
    let cancelled = false;
    let ws: WebSocket;
    let timer: number;
    const connect = () => {
      // The REST call also renews an expired token before the socket opens.
      load().then(() => {
        if (cancelled) return;
        ws = new WebSocket(`${WS_BASE_URL}/ws/notifications/?token=${getAccessToken()}`);
        ws.onopen = () => load();
        ws.onmessage = () => load();
        ws.onclose = () => {
          if (!cancelled) timer = window.setTimeout(connect, 3000);
        };
      });
    };
    connect();
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
      ws?.close();
    };
  }, [load]);

  // A message in the conversation you are viewing counts as read.
  useEffect(() => {
    const seen = items.find((n) => !n.is_read && n.link === pathname && pathname.startsWith('/chat/'));
    if (seen) markRead(seen.id);
  }, [items, pathname, markRead]);

  return (
    <div className="relative">
      <button className="relative p-2 text-slate-300 hover:text-white" onClick={() => setOpen(!open)} aria-label="Notifications">
        <Bell className="h-5 w-5" />
        {unread > 0 && (
          <span className="absolute -top-0.5 -right-0.5 rounded-full bg-accent-500 px-1.5 text-[10px] text-white">{unread}</span>
        )}
      </button>
      {open && (
        <div className="fixed right-2 top-14 z-50 w-72 max-h-96 overflow-y-auto rounded-md border border-white/10 bg-ink-900 shadow-xl sm:absolute sm:right-0 sm:top-full">
          <button className="w-full px-3 py-2 text-right text-xs text-slate-400 hover:text-white" onClick={() => markRead()}>
            Mark all as read
          </button>
          {items.length === 0 && <p className="px-3 pb-3 text-sm text-slate-400">No notifications yet.</p>}
          {items.map((n) => (
            <button
              key={n.id}
              className={`block w-full border-t border-white/10 px-3 py-2 text-left text-sm hover:bg-white/5 ${n.is_read ? 'text-slate-400' : 'text-white'}`}
              onClick={() => {
                markRead(n.id);
                setOpen(false);
                navigate(n.link);
              }}
            >
              {n.text}
              <span className="block text-xs text-slate-500">{new Date(n.created_at).toLocaleString()}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
