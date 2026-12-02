const RENDER_API_BASE = 'https://seeds-r3p5.onrender.com/api/v1';

function normalizeApiBase(value?: string): string {
  const configured = (value || '').trim().replace(/\/$/, '');
  if (!configured) return RENDER_API_BASE;
  if (configured === '/api/v1') return RENDER_API_BASE;
  if (configured.startsWith('http://') || configured.startsWith('https://')) {
    return configured.endsWith('/api/v1') ? configured : `${configured}/api/v1`;
  }
  return configured.endsWith('/api/v1') ? configured : `${configured}/api/v1`;
}

export const API_BASE = normalizeApiBase(import.meta.env.VITE_API_URL);

export function getToken(): string | null {
  return localStorage.getItem('seeds_token');
}

export function setToken(token: string | null): void {
  if (token) {
    localStorage.setItem('seeds_token', token);
  } else {
    localStorage.removeItem('seeds_token');
  }
}

export async function apiRequest<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const method = (options.method || 'GET').toUpperCase();
  const url = `${API_BASE}${path}`;
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {}),
  };

  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  let res: Response;
  try {
    res = await fetch(url, {
      ...options,
      headers,
    });
  } catch (error) {
    const backendError = error instanceof Error ? error.message : String(error);
    console.error('[SEEDS API] Network request failed', {
      url,
      method,
      responseStatus: null,
      backendError,
    });
    throw new Error(`Could not connect to SEEDS (${method} ${path}). Check your connection and try again.`);
  }

  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const errData = await res.json();
      if (typeof errData.detail === 'string') {
        msg = errData.detail;
      } else if (Array.isArray(errData.detail)) {
        msg = errData.detail.map((d: any) => {
          const field = Array.isArray(d.loc) ? d.loc.slice(1).join('.') : '';
          return `${field ? `${field}: ` : ''}${d.msg || JSON.stringify(d)}`;
        }).join(', ');
      }
    } catch {
      // The response may not contain JSON.
    }
    console.error('[SEEDS API] Request returned an error', {
      url,
      method,
      responseStatus: res.status,
      backendError: msg,
    });
    throw new Error(msg);
  }

  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return res.json();
  }
  return res.text() as unknown as T;
}

export async function downloadProtectedFile(path: string, filename: string): Promise<void> {
  const token = getToken();
  const res = await fetch(`${API_BASE}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    throw new Error('Failed to download file.');
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
