import axios, { AxiosResponse } from 'axios';
import {
  ApiResponse,
  StatsResponse,
  SectionsResponse,
  CreateSectionRequest,
  UpdateSectionRequest,
  ContentsResponse,
  CreateContentRequest,
  UpdateContentRequest,
  UsersResponse,
  CategoriesResponse,
  CreateCategoryRequest,
  UpdateCategoryRequest,
  AdminsResponse,
  UploadResponse,
  BotSettings,
  SystemSettings,
  AnalyticsOverview,
  UserAnalytics,
  ContentAnalytics,
  TagsResponse,
  TagCreateRequest,
  TagUpdateRequest,
  MigrationStatus,
  MigrationResult,
  ApplyMigrationsResponse,
} from '../types';
import { getSessionKey, getAdminId } from '../utils/session';

class APIService {
  private baseURL: string;

  constructor() {
    this.baseURL = process.env.REACT_APP_API_URL || '/api';
  }

  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const url = `${this.baseURL}${endpoint}`;
    const sessionKey = getSessionKey();
    
    // Если body - FormData, не устанавливаем Content-Type (браузер сделает это сам)
    const isFormData = options.body instanceof FormData;
    const headers: HeadersInit = {
      ...(sessionKey ? { 'x-session-key': sessionKey } : {}),
      ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
      ...options.headers,
    };
    
    const config: RequestInit = {
      headers,
      ...options,
    };

    const response = await fetch(url, config);

    let payload: any = null;
    try {
      payload = await response.json();
    } catch {
      /* ignore parse errors */
    }

    if (!response.ok) {
      const err: any = new Error(
        payload?.detail ||
        payload?.message ||
        `HTTP error! status: ${response.status}`
      );
      err.status = response.status;
      err.detail = payload?.detail || payload;
      throw err;
    }

    return payload as T;
  }

  // Statistics
  async getStats(): Promise<any> {
    return this.request<any>('/stats');
  }

  // Sections
  async getSections(includeInactive?: boolean): Promise<SectionsResponse> {
    const qs = includeInactive ? '?include_inactive=true' : '';
    return this.request<SectionsResponse>(`/sections${qs}`);
  }

  async getSection(sectionId: number): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/sections/${sectionId}`);
  }

  async createSection(data: CreateSectionRequest): Promise<ApiResponse> {
    return this.request<ApiResponse>('/sections', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateSection(sectionId: number, data: UpdateSectionRequest): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/sections/${sectionId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async deleteSection(sectionId: number, deleteRelated: boolean = true): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/sections/${sectionId}?delete_related=${deleteRelated}`, {
      method: 'DELETE',
    });
  }

  async reorderSections(sectionIds: number[]): Promise<ApiResponse> {
    const sections = sectionIds.map((id, index) => ({
      id,
      order_index: index + 1,
    }));
    return this.request<ApiResponse>('/sections/reorder', {
      method: 'POST',
      body: JSON.stringify({ sections }),
    });
  }

  // Contents
  async getContents(params?: {
    section_id?: number;
    page?: number;
    per_page?: number;
    include_inactive?: boolean;
  }): Promise<ContentsResponse> {
    const { section_id, page, per_page, include_inactive } = params || {};
    const qsParts: string[] = [];
    if (page) qsParts.push(`page=${page}`);
    if (per_page) qsParts.push(`per_page=${per_page}`);
    if (include_inactive) qsParts.push('include_inactive=true');
    const qs = qsParts.length ? `?${qsParts.join('&')}` : '';

    if (section_id) {
      return this.request<ContentsResponse>(`/sections/${section_id}/contents${qs}`);
    }
    return this.request<ContentsResponse>(`/contents${qs}`);
  }

  async getContent(contentId: number): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/contents/${contentId}`);
  }

  async createContent(data: CreateContentRequest): Promise<ApiResponse> {
    return this.request<ApiResponse>('/contents', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateContent(contentId: number, data: UpdateContentRequest): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/contents/${contentId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async deleteContent(contentId: number): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/contents/${contentId}`, {
      method: 'DELETE',
    });
  }

  async reorderContents(contentIds: number[]): Promise<ApiResponse> {
    const contents = contentIds.map((id, index) => ({
      id,
      order_index: index + 1,
    }));
    return this.request<ApiResponse>('/contents/reorder', {
      method: 'POST',
      body: JSON.stringify({ sections: contents }),
    });
  }

  // Users
  async getUsers(): Promise<UsersResponse> {
    return this.request<UsersResponse>('/users');
  }

  async updateUserStatus(userId: number, isActive: boolean): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/users/${userId}/status`, {
      method: 'PUT',
      body: JSON.stringify({ is_active: isActive }),
    });
  }

  async getUserFavorites(userId: number, includeInactive?: boolean): Promise<{ favorites: any[] }> {
    const qs = includeInactive ? '?include_inactive=true' : '';
    return this.request<{ favorites: any[] }>(`/users/${userId}/favorites${qs}`);
  }

  async deleteUser(userId: number): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/users/${userId}`, {
      method: 'DELETE',
    });
  }

  async getFavorites(includeInactive?: boolean): Promise<{ users: any[] }> {
    const qs = includeInactive ? '?include_inactive=true' : '';
    return this.request<{ users: any[] }>(`/favorites${qs}`);
  }

  // Database tables (for raw table data access)
  async getTableData(tableName: string, limit: number = 1000, offset: number = 0): Promise<{
    success: boolean;
    columns: string[];
    rows: any[];
    total_count: number;
    limit: number;
    offset: number;
  }> {
    return this.request<{
      success: boolean;
      columns: string[];
      rows: any[];
      total_count: number;
      limit: number;
      offset: number;
    }>(`/database/table/${tableName}?limit=${limit}&offset=${offset}`);
  }

  // Tags
  async getTags(includeInactive?: boolean): Promise<TagsResponse> {
    const qs = includeInactive ? '?include_inactive=true' : '';
    return this.request<TagsResponse>(`/tags${qs}`);
  }

  async getTag(tagId: number): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/tags/${tagId}`);
  }

  async createTag(data: TagCreateRequest): Promise<ApiResponse> {
    return this.request<ApiResponse>('/tags', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateTag(tagId: number, data: TagUpdateRequest): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/tags/${tagId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async deleteTag(tagId: number): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/tags/${tagId}`, {
      method: 'DELETE',
    });
  }

  // Categories
  async getCategories(includeInactive?: boolean): Promise<CategoriesResponse> {
    const params = new URLSearchParams();
    if (includeInactive) {
      params.append('include_inactive', 'true');
    }
    params.append('per_page', '100'); // Увеличиваем лимит для получения всех категорий
    const qs = params.toString() ? `?${params.toString()}` : '';
    return this.request<CategoriesResponse>(`/categories${qs}`);
  }

  async getCategoryTree(): Promise<CategoriesResponse> {
    return this.request<CategoriesResponse>('/categories/tree');
  }

  async getCategory(categoryId: number): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/categories/${categoryId}`);
  }

  async createCategory(data: CreateCategoryRequest): Promise<ApiResponse> {
    return this.request<ApiResponse>('/categories', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateCategory(categoryId: number, data: UpdateCategoryRequest): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/categories/${categoryId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async deleteCategory(categoryId: number, deleteRelated: boolean = true): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/categories/${categoryId}?delete_related=${deleteRelated}`, {
      method: 'DELETE',
    });
  }

  async reorderCategories(categoryIds: number[]): Promise<ApiResponse> {
    const categories = categoryIds.map((id, index) => ({
      id,
      order_index: index + 1,
    }));
    return this.request<ApiResponse>('/categories/reorder', {
      method: 'POST',
      body: JSON.stringify({ sections: categories }),
    });
  }

  // Admins
  async getAdmins(): Promise<AdminsResponse> {
    return this.request<AdminsResponse>('/settings/admins');
  }

  async getEditors(): Promise<AdminsResponse> {
    return this.request<AdminsResponse>('/settings/editors');
  }

  async createAdmin(telegramId: number, role: string): Promise<ApiResponse> {
    return this.request<ApiResponse>('/settings/admins', {
      method: 'POST',
      body: JSON.stringify({ telegram_id: telegramId, role }),
    });
  }

  async toggleAdmin(adminId: number): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/settings/admins/${adminId}/toggle`, {
      method: 'POST',
    });
  }

  async deleteAdmin(adminId: number): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/settings/admins/${adminId}`, {
      method: 'DELETE',
    });
  }

  // File Upload
  async getMediaPreview(fileId: string, type: string = 'photo'): Promise<{ success: boolean; url: string; type: string }> {
    const response = await fetch(`${this.baseURL}/media-preview/${fileId}?type=${type}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      throw new Error(`Failed to get media preview: ${response.statusText}`);
    }

    return await response.json();
  }

  async getPendingFileId(type: 'voice' | 'video_note'): Promise<{ file_id: string | null; session_id?: string }> {
    const adminId = getAdminId();
    if (!adminId) {
      throw new Error('Admin ID not found');
    }

    return this.request<{ file_id: string | null; session_id?: string }>(`/get-pending-file-id?type=${type}&admin_id=${adminId}`);
  }

  /**
   * Получение ожидающего File ID с поддержкой session_id для изоляции
   */
  async getPendingFileIdWithSession(type: string, sessionId?: string, adminId?: number): Promise<{ file_id: string | null; session_id?: string }> {
    const effectiveAdminId = adminId ?? getAdminId();
    if (!effectiveAdminId) {
      throw new Error('Admin ID not found');
    }

    const params = new URLSearchParams({
      type,
      admin_id: effectiveAdminId.toString(),
    });
    
    if (sessionId) {
      params.append('session_id', sessionId);
    }

    return this.request<{ file_id: string | null; session_id?: string }>(`/get-pending-file-id?${params.toString()}`);
  }

  /**
   * Генерация уникального session_id для изоляции данных при одновременной работе
   */
  generateSessionId(adminId: number, type: string): string {
    return `${adminId}_${type}_${Date.now()}`;
  }

  /**
   * Загрузка файла с поддержкой session_id для изоляции данных
   */
  async uploadFile(file: File, type: string, adminId?: number, sessionId?: string): Promise<UploadResponse & { session_id?: string }> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('type', type);
    const effectiveAdminId = adminId ?? getAdminId();
    if (!effectiveAdminId) {
      throw new Error('Admin ID not found. Перезайдите в админку.');
    }
    formData.append('admin_id', effectiveAdminId.toString());
    
    // Генерируем session_id если не указан
    const effectiveSessionId = sessionId || this.generateSessionId(effectiveAdminId, type);
    formData.append('session_id', effectiveSessionId);

    const response = await fetch(`${this.baseURL}/upload-file`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    return await response.json();
  }

  /**
   * Создание ожидающего запроса на File ID с session_id
   */
  async createPendingFileId(type: string, adminId?: number, sessionId?: string): Promise<{ success: boolean; session_id: string; message?: string }> {
    const effectiveAdminId = adminId ?? getAdminId();
    if (!effectiveAdminId) {
      throw new Error('Admin ID not found. Перезайдите в админку.');
    }
    
    const effectiveSessionId = sessionId || this.generateSessionId(effectiveAdminId, type);
    
    return this.request<{ success: boolean; session_id: string; message?: string }>('/create-pending-file-id', {
      method: 'POST',
      body: JSON.stringify({
        admin_id: effectiveAdminId,
        type,
        session_id: effectiveSessionId,
      }),
    });
  }

  /**
   * Получение File ID по session_id
   */
  async getPendingFileIdBySession(sessionId: string): Promise<{ success: boolean; pending_info: any }> {
    return this.request<{ success: boolean; pending_info: any }>(`/get-pending-file-id-by-session/${sessionId}`);
  }

  // Settings
  async getBotSettings(): Promise<ApiResponse> {
    return this.request<ApiResponse>('/settings/bot');
  }

  async updateBotToken(token: string): Promise<ApiResponse> {
    return this.request<ApiResponse>('/settings/bot/token', {
      method: 'POST',
      body: JSON.stringify({ token }),
    });
  }

  async testBotToken(token: string): Promise<ApiResponse> {
    return this.request<ApiResponse>('/settings/bot/test-token', {
      method: 'POST',
      body: JSON.stringify({ token }),
    });
  }

  async getPaginationSettings(): Promise<{ success: boolean; settings: { categories_per_page: number; content_per_page: number; favorites_per_page: number } }> {
    return this.request<{ success: boolean; settings: { categories_per_page: number; content_per_page: number; favorites_per_page: number } }>('/settings/pagination');
  }

  async updatePaginationSettings(settings: { categories_per_page?: number; content_per_page?: number; favorites_per_page?: number }): Promise<ApiResponse> {
    return this.request<ApiResponse>('/settings/pagination', {
      method: 'POST',
      body: JSON.stringify(settings),
    });
  }

  async getSystemSettings(): Promise<SystemSettings> {
    return this.request<SystemSettings>('/settings/system');
  }

  async updateSystemSettings(settings: Partial<SystemSettings>): Promise<ApiResponse> {
    return this.request<ApiResponse>('/settings/system', {
      method: 'POST',
      body: JSON.stringify(settings),
    });
  }

  async getDevModeStatus(): Promise<{ development_mode: boolean; log_level: string }> {
    return this.request<{ development_mode: boolean; log_level: string }>('/settings/system/dev-mode');
  }

  // Bot Management
  async getBotStatus(): Promise<any> {
    return this.request<any>('/settings/bot');
  }

  async startBot(): Promise<ApiResponse> {
    return this.request<ApiResponse>('/settings/bot/start', {
      method: 'POST',
    });
  }

  async stopBot(): Promise<ApiResponse> {
    return this.request<ApiResponse>('/settings/bot/stop', {
      method: 'POST',
    });
  }

  async restartBot(): Promise<ApiResponse> {
    return this.request<ApiResponse>('/settings/bot/restart', {
      method: 'POST',
    });
  }

  // Migrations
  async getMigrationStatus(): Promise<MigrationStatus> {
    return this.request<MigrationStatus>('/migrations/status');
  }

  async applyAllMigrations(): Promise<ApplyMigrationsResponse> {
    return this.request<ApplyMigrationsResponse>('/migrations/apply', {
      method: 'POST',
    });
  }

  async applySingleMigration(migrationVersion: string): Promise<MigrationResult> {
    return this.request<MigrationResult>(`/migrations/apply/${migrationVersion}`, {
      method: 'POST',
    });
  }

  // Analytics
  async getAnalyticsOverview(): Promise<AnalyticsOverview> {
    return this.request<AnalyticsOverview>('/analytics/overview');
  }

  async getUserAnalytics(): Promise<UserAnalytics> {
    return this.request<UserAnalytics>('/analytics/users');
  }

  async getContentAnalytics(): Promise<ContentAnalytics> {
    return this.request<ContentAnalytics>('/analytics/content');
  }

  // Auth
  async login(telegramId: number, password?: string): Promise<ApiResponse> {
    const body: any = { telegram_id: telegramId };
    if (password) {
      body.password = password;
    }
    return this.request<ApiResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(body),
    });
  }

  async register(telegramId: number, botToken: string, password: string, passwordConfirm: string): Promise<any> {
    return this.request('/auth/register', {
      method: 'POST',
      body: JSON.stringify({
        telegram_id: telegramId,
        bot_token: botToken,
        password: password,
        password_confirm: passwordConfirm,
      }),
    });
  }

  async needsRegistration(): Promise<{ needs_registration: boolean }> {
    return this.request('/auth/needs-registration', {
      method: 'GET',
    });
  }

  async logout(): Promise<ApiResponse> {
    const sessionKey = getSessionKey();
    return this.request<ApiResponse>('/auth/logout', {
      method: 'POST',
      body: JSON.stringify({ session_key: sessionKey }),
    });
  }

  async checkAuth(): Promise<ApiResponse> {
    return this.request<ApiResponse>('/auth/check');
  }

  async validateSession(): Promise<ApiResponse> {
    const sessionKey = getSessionKey();
    return this.request<ApiResponse>('/auth/validate-session', {
      method: 'POST',
      body: JSON.stringify({ session_key: sessionKey }),
    });
  }

  // Welcome Messages
  async getWelcomeMessages(includeInactive?: boolean): Promise<any> {
    const qs = includeInactive ? '?include_inactive=true' : '';
    return this.request<any>(`/welcome-messages${qs}`);
  }

  async createWelcomeMessage(data: any): Promise<ApiResponse> {
    return this.request<ApiResponse>('/welcome-messages', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateWelcomeMessage(id: number, data: any): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/welcome-messages/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async deleteWelcomeMessage(id: number): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/welcome-messages/${id}`, {
      method: 'DELETE',
    });
  }

  // Mailing
  async sendMailing(message: string, targetType: string = 'favorites', parseMode: string = 'HTML'): Promise<{
    success: boolean;
    sent: number;
    failed: number;
    total: number;
    failed_users?: Array<{ telegram_id: number; error: string }>;
    error?: string;
  }> {
    return this.request('/mailing/send', {
      method: 'POST',
      body: JSON.stringify({ message, target_type: targetType, parse_mode: parseMode }),
    });
  }

  // Campaigns
  async getCampaigns(): Promise<{ success: boolean; campaigns: any[] }> {
    return this.request('/campaigns', {
      method: 'GET',
    });
  }

  async createCampaign(data: {
    title: string;
    message: string;
    target_type: string;
    parse_mode?: string;
    scheduled_at?: string;
    created_by?: number;
  }): Promise<{ success: boolean; campaign: any }> {
    return this.request('/campaigns', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateCampaign(id: number, data: any): Promise<{ success: boolean; campaign: any }> {
    return this.request(`/campaigns/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async deleteCampaign(id: number): Promise<{ success: boolean; message: string }> {
    return this.request(`/campaigns/${id}`, {
      method: 'DELETE',
    });
  }

  // Bot Management
  async getAllBots(): Promise<{ success: boolean; bots: any[] }> {
    return this.request('/bots', {
      method: 'GET',
    });
  }

  async getBot(botId: number): Promise<{ success: boolean; bot: any }> {
    return this.request(`/bots/${botId}`, {
      method: 'GET',
    });
  }

  async getActiveBotToken(): Promise<{ success: boolean; bot_token?: string; bot_name?: string; bot_id?: number }> {
    return this.request<{ success: boolean; bot_token?: string; bot_name?: string; bot_id?: number }>('/bots/active/token');
  }

  async createBot(data: { bot_token: string; bot_name: string; bot_username?: string }): Promise<{ success: boolean; bot: any }> {
    return this.request('/bots', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateBot(botId: number, data: { bot_name?: string; bot_username?: string }): Promise<{ success: boolean; bot: any }> {
    return this.request(`/bots/${botId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async activateBot(botId: number): Promise<{ success: boolean; message: string }> {
    return this.request(`/bots/${botId}/activate`, {
      method: 'POST',
    });
  }

  async deleteBot(botId: number): Promise<{ success: boolean; message: string }> {
    return this.request(`/bots/${botId}`, {
      method: 'DELETE',
    });
  }

  async getBotInfoFromTelegram(botId: number): Promise<{ success: boolean; bot_info: any }> {
    return this.request(`/bots/${botId}/info`, {
      method: 'GET',
    });
  }

  async testBotTokenByToken(token: string): Promise<{ success: boolean; bot_info: any }> {
    return this.request('/bots/test-token', {
      method: 'POST',
      body: JSON.stringify({ token }),
    });
  }

  async testBot(botId: number, adminId: number): Promise<{ success: boolean; message: string; bot_info: any }> {
    return this.request(`/bots/${botId}/test`, {
      method: 'POST',
      body: JSON.stringify({ admin_id: adminId }),
    });
  }

  // Telegram Widget Authentication
  async loginWithTelegram(telegramData: any): Promise<any> {
    return this.request('/auth/telegram-widget', {
      method: 'POST',
      body: JSON.stringify(telegramData),
    });
  }

  // Database Management
  async clearDatabase(
    confirmation: string, 
    keepSuperAdmin: boolean = true,
    keepAdmins: boolean = true,
    keepEditors: boolean = true
  ): Promise<{
    success: boolean;
    message: string;
    deleted_records: Record<string, number | string>;
    kept_super_admin: any;
  }> {
    return this.request('/database/clear', {
      method: 'POST',
      body: JSON.stringify({
        confirmation,
        keep_super_admin: keepSuperAdmin,
        keep_admins: keepAdmins,
        keep_editors: keepEditors,
      }),
    });
  }

  // Export/Import Structure
  async exportStructure(
    includeMedia: boolean,
    templateName: string,
    description: string
  ): Promise<Blob> {
    const sessionKey = getSessionKey();
    const response = await fetch(`${this.baseURL}/export/structure`, {
      method: 'POST',
      headers: {
        ...(sessionKey ? { 'x-session-key': sessionKey } : {}),
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        include_media: includeMedia,
        template_name: templateName,
        description: description,
      }),
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Export failed' }));
      throw new Error(error.detail || 'Export failed');
    }

    return await response.blob();
  }

  async importStructure(
    file: File,
    replaceExisting: boolean,
    uploadMedia: boolean
  ): Promise<{
    success: boolean;
    message: string;
    imported: Record<string, any[]>;
    errors: string[];
  }> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('replace_existing', JSON.stringify(replaceExisting));
    formData.append('upload_media', JSON.stringify(uploadMedia));

    return this.request('/import/structure', {
      method: 'POST',
      body: formData,
    });
  }

  // Notification Preferences
  async getNotificationPreferences(): Promise<{ success: boolean; preferences: any[] }> {
    return this.request<{ success: boolean; preferences: any[] }>('/notification-preferences');
  }

  async getNotificationPreference(telegramId: number): Promise<{ success: boolean; preference: any }> {
    return this.request<{ success: boolean; preference: any }>(`/notification-preferences/${telegramId}`);
  }

  async updateNotificationPreference(telegramId: number, preferences: { receive_in_bot: boolean; receive_in_channel: boolean }): Promise<ApiResponse> {
    return this.request<ApiResponse>(`/notification-preferences/${telegramId}`, {
      method: 'PUT',
      body: JSON.stringify(preferences),
    });
  }

  async getNotificationRecipients(notificationType: string = 'common'): Promise<{ success: boolean; recipients: any[] }> {
    return this.request<{ success: boolean; recipients: any[] }>(`/notification-recipients?notification_type=${notificationType}`);
  }

  // Private Channel Settings
  async getPrivateChannelSettings(): Promise<any> {
    return this.request<any>('/settings/private-channel');
  }

  async savePrivateChannelSettings(settings: { channel_id?: string; channel_invite_link?: string }): Promise<ApiResponse> {
    return this.request<ApiResponse>('/settings/private-channel', {
      method: 'POST',
      body: JSON.stringify(settings),
    });
  }

  async testPrivateChannel(channelId?: string, inviteLink?: string): Promise<ApiResponse> {
    return this.request<ApiResponse>('/settings/bot/test-private-channel', {
      method: 'POST',
      body: JSON.stringify({ channel_id: channelId, channel_invite_link: inviteLink }),
    });
  }
}

export const apiService = new APIService();
export default apiService;
