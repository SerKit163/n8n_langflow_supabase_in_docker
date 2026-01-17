const SESSION_KEY = 'admin_session_key';
const ADMIN_ID_KEY = 'admin_id';
const ADMIN_TG_KEY = 'admin_tg_id';

export function getSessionKey(): string | null {
  try {
    return localStorage.getItem(SESSION_KEY);
  } catch {
    return null;
  }
}

export function setSessionKey(value: string): void {
  try {
    localStorage.setItem(SESSION_KEY, value);
  } catch {
    // ignore
  }
}

export function clearSessionKey(): void {
  try {
    localStorage.removeItem(SESSION_KEY);
    localStorage.removeItem(ADMIN_ID_KEY);
    localStorage.removeItem(ADMIN_TG_KEY);
  } catch {
    // ignore
  }
}

export function setAdminIds(adminId?: number, telegramId?: number): void {
  try {
    if (adminId != null) {
      localStorage.setItem(ADMIN_ID_KEY, String(adminId));
    }
    if (telegramId != null) {
      localStorage.setItem(ADMIN_TG_KEY, String(telegramId));
    }
  } catch {
    // ignore
  }
}

export function getAdminId(): number | null {
  try {
    const v = localStorage.getItem(ADMIN_ID_KEY);
    return v ? Number(v) : null;
  } catch {
    return null;
  }
}

export function getAdminTelegramId(): number | null {
  try {
    const v = localStorage.getItem(ADMIN_TG_KEY);
    return v ? Number(v) : null;
  } catch {
    return null;
  }
}

