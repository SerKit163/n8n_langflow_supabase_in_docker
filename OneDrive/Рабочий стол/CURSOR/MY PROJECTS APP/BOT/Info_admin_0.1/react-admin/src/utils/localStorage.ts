/**
 * Утилиты для работы с localStorage для сохранения пользовательских настроек
 */

const STORAGE_PREFIX = 'admin_panel_';

/**
 * Сохраняет значение в localStorage с префиксом
 */
export function saveToStorage<T>(key: string, value: T): void {
  try {
    const storageKey = `${STORAGE_PREFIX}${key}`;
    localStorage.setItem(storageKey, JSON.stringify(value));
  } catch (error) {
    console.error(`Error saving to localStorage (${key}):`, error);
  }
}

/**
 * Загружает значение из localStorage с префиксом
 */
export function loadFromStorage<T>(key: string, defaultValue: T): T {
  try {
    const storageKey = `${STORAGE_PREFIX}${key}`;
    const item = localStorage.getItem(storageKey);
    if (item === null) {
      return defaultValue;
    }
    return JSON.parse(item) as T;
  } catch (error) {
    console.error(`Error loading from localStorage (${key}):`, error);
    return defaultValue;
  }
}

/**
 * Удаляет значение из localStorage
 */
export function removeFromStorage(key: string): void {
  try {
    const storageKey = `${STORAGE_PREFIX}${key}`;
    localStorage.removeItem(storageKey);
  } catch (error) {
    console.error(`Error removing from localStorage (${key}):`, error);
  }
}

// Для использования без React hooks
export const pageSettings = {
  /**
   * Сохраняет настройки страницы
   */
  save: <T extends Record<string, any>>(pageName: string, settings: T): void => {
    saveToStorage(`page_settings_${pageName}`, settings);
  },

  /**
   * Загружает настройки страницы
   */
  load: <T extends Record<string, any>>(pageName: string, defaultSettings: T): T => {
    return loadFromStorage<T>(`page_settings_${pageName}`, defaultSettings);
  },

  /**
   * Сбрасывает настройки страницы
   */
  reset: (pageName: string): void => {
    removeFromStorage(`page_settings_${pageName}`);
  },
};

