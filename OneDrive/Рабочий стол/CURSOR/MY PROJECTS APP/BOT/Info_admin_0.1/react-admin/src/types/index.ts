// API Response Types
export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  message?: string;
  error?: string;
}

// Migration Types
export interface Migration {
  version: string;
  name: string;
  description?: string;
  file_path?: string;
  file_name?: string;
}

export interface MigrationStatus {
  applied_count: number;
  pending_count: number;
  pending_migrations: Migration[];
  applied_migrations: string[];
  error?: string;
}

export interface MigrationResult {
  success: boolean;
  version?: string;
  name?: string;
  message?: string;
  error?: string;
}

export interface ApplyMigrationsResponse {
  success: boolean;
  total: number;
  successful: number;
  failed: number;
  results: MigrationResult[];
}

// Statistics Types
export interface StatsResponse {
  users: {
    total: number;
    new_week: number;
    active_day: number;
  };
  content: {
    total: number;
    active: number;
  };
  staff: {
    total: number;
    active: number;
    admins: number;
    editors: number;
    super_admins: number;
  };
  sections: {
    total: number;
    active: number;
  };
  categories: {
    total: number;
    active: number;
  };
  analytics: {
    total_views: number;
    views_today: number;
    popular_content?: string | null;
  };
}

// Section Types
export interface Section {
  id: number;
  title: string;
  description?: string;
  emoji?: string;
  button_text?: string;
  button_emoji?: string;
  order_index: number;
  is_active: boolean;
  is_orphaned?: boolean;
  created_at: string;
  updated_at: string;
}

export interface CreateSectionRequest {
  title: string;
  description?: string;
  emoji?: string;
  button_text?: string;
  button_emoji?: string;
}

export interface UpdateSectionRequest extends Partial<CreateSectionRequest> {
  order_index?: number;
  is_active?: boolean;
}

export interface SectionsResponse {
  sections: Section[];
  total: number;
}

// Content Types
export interface Content {
  id: number;
  section_id: number;
  category_id?: number;
  title: string;
  text?: string;
  photo_file_id?: string;
  video_file_id?: string;
  document_file_id?: string;
  audio_file_id?: string;
  voice_file_id?: string;
  video_note_file_id?: string;
  button_text?: string;
  button_url?: string;
  button_callback?: string;
  parse_mode?: string;
  disable_web_page_preview?: boolean;
  show_favorites_button?: boolean;
  show_order_button?: boolean;
  order_button_text?: string;
  order_type?: string;
  order_confirmation_message?: string;
  order_thank_you_message?: string;
  show_contact_button?: boolean;
  contact_button_text?: string;
  contact_type?: string;
  contact_info?: string;
  contact_request_name?: boolean;
  contact_request_phone?: boolean;
  contact_request_message?: boolean;
  is_media_only?: boolean;
  order_index: number;
  is_active: boolean;
  is_orphaned?: boolean;
  created_at: string;
  updated_at: string;
  section?: Section;
}

export interface CreateContentRequest {
  section_id: number;
  category_id?: number;
  title: string;
  text?: string;
  photo_file_id?: string;
  video_file_id?: string;
  document_file_id?: string;
  audio_file_id?: string;
  voice_file_id?: string;
  video_note_file_id?: string;
  button_text?: string;
  button_url?: string;
  button_callback?: string;
  parse_mode?: string;
  disable_web_page_preview?: boolean;
  show_favorites_button?: boolean;
  show_order_button?: boolean;
  order_button_text?: string;
  order_type?: string;
  order_confirmation_message?: string;
  order_thank_you_message?: string;
  show_contact_button?: boolean;
  contact_button_text?: string;
  contact_type?: string;
  contact_info?: string;
  contact_request_name?: boolean;
  contact_request_phone?: boolean;
  contact_request_message?: boolean;
  order_index?: number;
  is_active?: boolean;
  is_media_only?: boolean;
}

export interface UpdateContentRequest extends Partial<CreateContentRequest> {
  order_index?: number;
  is_active?: boolean;
}

export interface ContentsResponse {
  contents: Content[];
  total: number;
}

// User Types
export interface User {
  id: number;
  telegram_id: number;
  username?: string;
  first_name: string;
  last_name?: string;
  is_premium: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  last_activity?: string;
}

export interface UsersResponse {
  users: User[];
  total: number;
}

// Category Types
export interface Category {
  id: number;
  section_id?: number;
  title: string;
  description?: string;
  emoji?: string;
  parent_id?: number;
  order_index: number;
  is_active: boolean;
  is_orphaned?: boolean;
  created_at: string;
  updated_at: string;
  children?: Category[];
}

export interface CreateCategoryRequest {
  section_id: number;
  title: string;
  description?: string;
  emoji?: string;
  parent_id?: number;
  order_index?: number;
}

export interface UpdateCategoryRequest extends Partial<CreateCategoryRequest> {
  is_active?: boolean;
}

export interface CategoriesResponse {
  categories: Category[];
  total: number;
}

// Tags
export interface Tag {
  id: number;
  tag_name: string;
  tag_value: string;
  display_name: string;
  description?: string;
  parse_mode?: string;
  is_active: boolean;
  order_index: number;
  created_at: string;
  updated_at: string;
}

export interface TagCreateRequest {
  tag_name: string;
  tag_value: string;
  display_name: string;
  description?: string;
  parse_mode?: string;
  is_active?: boolean;
  order_index?: number;
}

export interface TagUpdateRequest extends Partial<TagCreateRequest> {}

export interface TagsResponse {
  tags: Tag[];
  total?: number;
}

// Admin Types
export interface Admin {
  id: number;
  telegram_id: number;
  username?: string;
  first_name: string;
  last_name?: string;
  is_bot: boolean;
  language_code?: string;
  is_premium: boolean;
  role: 'super_admin' | 'admin' | 'editor';
  is_super_admin: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  last_login?: string;
}

export interface AdminsResponse {
  admins: Admin[];
  total: number;
}

// Bot Instance Types
export interface BotInstance {
  id: number;
  bot_token: string;
  bot_name: string;
  bot_username?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface CreateBotRequest {
  bot_token: string;
  bot_name: string;
  bot_username?: string;
}

export interface UpdateBotRequest {
  bot_name?: string;
  bot_username?: string;
}

export interface BotsResponse {
  success: boolean;
  bots: BotInstance[];
}

export interface BotResponse {
  success: boolean;
  bot: BotInstance;
}

export interface BotInfoResponse {
  success: boolean;
  bot_info: {
    id: number;
    is_bot: boolean;
    first_name: string;
    username: string;
    can_join_groups: boolean;
    can_read_all_group_messages: boolean;
    supports_inline_queries: boolean;
  };
}

export interface BotTestResponse {
  success: boolean;
  message: string;
  bot_info: {
    id: number;
    username: string;
    first_name: string;
  };
}


// Upload Types
export interface UploadResponse {
  success: boolean;
  file_id: string;
  filename: string;
  type: string;
  session_id?: string;
}

// Pending File ID Types
export interface PendingFileIdRequest {
  admin_id: number;
  type: string;
  session_id?: string;
}

export interface PendingFileIdResponse {
  success: boolean;
  session_id: string;
  message?: string;
}

export interface PendingFileIdInfo {
  id: number;
  telegram_id: number;
  media_type: string;
  session_id: string | null;
  is_pending: boolean;
  file_id: string | null;
  created_at: string | null;
  completed_at: string | null;
  request_timestamp: string | null;
}

// Notification Preferences Types
export interface NotificationPreferences {
  id?: number;
  telegram_id: number;
  receive_in_bot: boolean;
  receive_in_channel: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface NotificationRecipient {
  telegram_id: number;
  username?: string;
  first_name?: string;
  last_name?: string;
  role: string;
  receive_in_bot: boolean;
  receive_in_channel: boolean;
}

export interface PrivateChannelSettings {
  success: boolean;
  channel_id?: string;
  channel_invite_link?: string;
  error?: string;
}

// Settings Types
export interface BotSettings {
  bot_token?: string;
  admin_ids: number[];
  webhook_url?: string;
  enable_polling: boolean;
}

export interface SystemSettings {
  auto_update_stats?: boolean;
  development_mode?: boolean;
  user_action_logging?: boolean;
  error_notifications?: boolean;
  new_user_notifications?: boolean;
  email_notifications?: boolean;
  notification_email?: string;
  content_sort_order?: 'order' | 'created_desc' | 'created_asc' | 'updated_desc' | 'updated_asc';
  // Старые поля для совместимости
  language?: string;
  theme?: 'light' | 'dark';
  compact_mode?: boolean;
  session_timeout?: number;
  push_notifications?: boolean;
  report_frequency?: string;
}

// Analytics Types
export interface AnalyticsOverview {
  total_users: number;
  total_content: number;
  total_views: number;
  total_interactions: number;
  staff_total: number;
  staff_active: number;
  period: string;
}

export interface UserAnalytics {
  total_users: number;
  new_users_today: number;
  new_users_week: number;
  active_users_today: number;
  active_users_week: number;
}

export interface ContentAnalytics {
  total_content: number;
  total_views: number;
  views_today: number;
  views_week: number;
  popular_content: {
    id: number;
    title: string;
    section_title?: string;
    views_count: number;
    favorites_count: number;
  }[];
}

// Theme Types
export interface Theme {
  mode: 'light' | 'dark';
  primary: string;
  secondary: string;
  background: string;
  surface: string;
  text: {
    primary: string;
    secondary: string;
  };
}

// Navigation Types
export interface MenuItem {
  id: string;
  label: string;
  icon: string;
  path?: string;
  children?: MenuItem[];
}

export interface MenuSection {
  title: string;
  items: MenuItem[];
}
