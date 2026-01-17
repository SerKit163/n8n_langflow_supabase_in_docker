"""
Мобильное приложение для админ панели на Flet
"""

import asyncio
import json
import os
from datetime import datetime
from typing import List, Dict, Any

import aiohttp
import flet as ft


class AdminMobileApp:
    def __init__(self):
        public_admin_url = os.getenv("PUBLIC_ADMIN_URL", "").rstrip("/")
        self.api_base = f"{public_admin_url}/api" if public_admin_url else ""
        self.sections = []
        self.users = []
        self.stats = {}
        
    def main(self, page: ft.Page):
        """Основная функция приложения"""
        page.title = "Info Bot - Админ панель"
        page.theme_mode = ft.ThemeMode.LIGHT
        page.padding = 20
        page.bgcolor = ft.colors.BLUE_GREY_50
        
        # Создание навигации
        self.create_navigation(page)
        
        # Загрузка данных
        asyncio.create_task(self.load_initial_data(page))
        
    def create_navigation(self, page: ft.Page):
        """Создание навигации"""
        # Верхняя панель
        app_bar = ft.AppBar(
            title=ft.Text("🤖 Info Bot Admin", size=20, weight=ft.FontWeight.BOLD),
            bgcolor=ft.colors.BLUE_700,
            color=ft.colors.WHITE,
            center_title=True,
            actions=[
                ft.IconButton(
                    icon=ft.icons.REFRESH,
                    on_click=lambda e: asyncio.create_task(self.refresh_data(page))
                )
            ]
        )
        
        # Нижняя навигация
        navigation = ft.NavigationBar(
            destinations=[
                ft.NavigationDestination(
                    icon=ft.icons.DASHBOARD,
                    label="Главная"
                ),
                ft.NavigationDestination(
                    icon=ft.icons.FOLDER,
                    label="Разделы"
                ),
                ft.NavigationDestination(
                    icon=ft.icons.PEOPLE,
                    label="Пользователи"
                ),
                ft.NavigationDestination(
                    icon=ft.icons.ANALYTICS,
                    label="Аналитика"
                )
            ],
            on_change=lambda e: self.on_navigation_change(e, page)
        )
        
        # Основной контент
        self.content = ft.Container(
            content=ft.Column(
                controls=[
                    ft.ProgressRing(visible=True)
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            ),
            expand=True
        )
        
        # Добавление элементов на страницу
        page.add(
            app_bar,
            self.content,
            navigation
        )
        
        # Инициализация
        self.current_page = 0
        self.page = page
        
    async def load_initial_data(self, page: ft.Page):
        """Загрузка начальных данных"""
        try:
            await self.load_stats()
            await self.load_sections()
            await self.load_users()
            self.show_dashboard()
        except Exception as e:
            self.show_error(f"Ошибка загрузки данных: {str(e)}")
            
    async def load_stats(self):
        """Загрузка статистики"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.api_base}/stats") as response:
                    if response.status == 200:
                        self.stats = await response.json()
                    else:
                        self.stats = {}
        except Exception as e:
            print(f"Ошибка загрузки статистики: {e}")
            self.stats = {}
            
    async def load_sections(self):
        """Загрузка разделов"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.api_base}/sections") as response:
                    if response.status == 200:
                        self.sections = await response.json()
                    else:
                        self.sections = []
        except Exception as e:
            print(f"Ошибка загрузки разделов: {e}")
            self.sections = []
            
    async def load_users(self):
        """Загрузка пользователей"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.api_base}/users") as response:
                    if response.status == 200:
                        self.users = await response.json()
                    else:
                        self.users = []
        except Exception as e:
            print(f"Ошибка загрузки пользователей: {e}")
            self.users = []
            
    async def refresh_data(self, page: ft.Page):
        """Обновление данных"""
        self.show_loading()
        await self.load_initial_data(page)
        
    def show_loading(self):
        """Показ индикатора загрузки"""
        self.content.content = ft.Column(
            controls=[
                ft.ProgressRing(),
                ft.Text("Загрузка...", size=16)
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER
        )
        self.page.update()
        
    def show_error(self, message: str):
        """Показ ошибки"""
        self.content.content = ft.Column(
            controls=[
                ft.Icon(ft.icons.ERROR, size=48, color=ft.colors.RED),
                ft.Text(message, size=16, color=ft.colors.RED),
                ft.ElevatedButton(
                    "Повторить",
                    on_click=lambda e: asyncio.create_task(self.refresh_data(self.page))
                )
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER
        )
        self.page.update()
        
    def show_dashboard(self):
        """Показ главной страницы"""
        stats_cards = []
        
        # Карточки статистики
        stats_data = [
            ("👥", "Пользователи", self.stats.get("users", 0)),
            ("📂", "Разделы", self.stats.get("sections", 0)),
            ("📄", "Контент", self.stats.get("contents", 0)),
            ("🟢", "Активные", self.stats.get("active_users", 0))
        ]
        
        for icon, title, value in stats_data:
            stats_cards.append(
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Text(icon, size=32),
                            ft.Text(str(value), size=24, weight=ft.FontWeight.BOLD),
                            ft.Text(title, size=12, color=ft.colors.GREY_600)
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER
                    ),
                    bgcolor=ft.colors.WHITE,
                    border_radius=15,
                    padding=20,
                    width=150,
                    height=120,
                    shadow=ft.BoxShadow(
                        spread_radius=1,
                        blur_radius=15,
                        color=ft.colors.with_opacity(0.1, ft.colors.BLACK),
                        offset=ft.Offset(0, 5)
                    )
                )
            )
            
        # Быстрые действия
        quick_actions = ft.Row(
            controls=[
                ft.ElevatedButton(
                    "➕ Добавить раздел",
                    icon=ft.icons.ADD,
                    on_click=lambda e: self.show_add_section_dialog()
                ),
                ft.ElevatedButton(
                    "📊 Аналитика",
                    icon=ft.icons.ANALYTICS,
                    on_click=lambda e: self.on_navigation_change(
                        ft.ControlEvent(data="3"), self.page
                    )
                )
            ],
            alignment=ft.MainAxisAlignment.SPACE_EVENLY
        )
        
        # Последние разделы
        recent_sections = []
        for section in self.sections[:3]:
            recent_sections.append(
                ft.ListTile(
                    leading=ft.Text(section.get("emoji", "📂"), size=24),
                    title=ft.Text(section.get("title", "Без названия")),
                    subtitle=ft.Text(
                        "Активен" if section.get("is_active") else "Неактивен",
                        color=ft.colors.GREEN if section.get("is_active") else ft.colors.RED
                    ),
                    trailing=ft.IconButton(
                        icon=ft.icons.EDIT,
                        on_click=lambda e, s=section: self.show_edit_section_dialog(s)
                    )
                )
            )
            
        self.content.content = ft.Column(
            controls=[
                ft.Text("📊 Статистика", size=20, weight=ft.FontWeight.BOLD),
                ft.Row(
                    controls=stats_cards,
                    alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                    wrap=True
                ),
                ft.Divider(),
                ft.Text("⚡ Быстрые действия", size=18, weight=ft.FontWeight.BOLD),
                quick_actions,
                ft.Divider(),
                ft.Text("📂 Последние разделы", size=18, weight=ft.FontWeight.BOLD),
                ft.Container(
                    content=ft.Column(controls=recent_sections),
                    bgcolor=ft.colors.WHITE,
                    border_radius=15,
                    padding=10
                )
            ],
            scroll=ft.ScrollMode.AUTO
        )
        self.page.update()
        
    def show_sections(self):
        """Показ страницы разделов"""
        sections_list = []
        
        for section in self.sections:
            sections_list.append(
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[
                                        ft.Text(section.get("emoji", "📂"), size=24),
                                        ft.Text(
                                            section.get("title", "Без названия"),
                                            size=16,
                                            weight=ft.FontWeight.BOLD,
                                            expand=True
                                        ),
                                        ft.Switch(
                                            value=section.get("is_active", False),
                                            on_change=lambda e, s=section: self.toggle_section_status(s, e.control.value)
                                        )
                                    ]
                                ),
                                ft.Text(
                                    section.get("description", "Без описания"),
                                    size=12,
                                    color=ft.colors.GREY_600
                                ),
                                ft.Row(
                                    controls=[
                                        ft.Text(f"Порядок: {section.get('order_index', 0)}", size=10),
                                        ft.Text(
                                            f"Контент: {section.get('content_count', 0)}",
                                            size=10
                                        )
                                    ]
                                ),
                                ft.Row(
                                    controls=[
                                        ft.ElevatedButton(
                                            "✏️ Редактировать",
                                            on_click=lambda e, s=section: self.show_edit_section_dialog(s)
                                        ),
                                        ft.ElevatedButton(
                                            "🗑️ Удалить",
                                            color=ft.colors.RED,
                                            on_click=lambda e, s=section: self.delete_section(s)
                                        )
                                    ]
                                )
                            ]
                        ),
                        padding=15
                    )
                )
            )
            
        self.content.content = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Text("📂 Разделы", size=20, weight=ft.FontWeight.BOLD, expand=True),
                        ft.ElevatedButton(
                            "➕ Добавить",
                            icon=ft.icons.ADD,
                            on_click=lambda e: self.show_add_section_dialog()
                        )
                    ]
                ),
                ft.Column(
                    controls=sections_list,
                    scroll=ft.ScrollMode.AUTO
                )
            ],
            scroll=ft.ScrollMode.AUTO
        )
        self.page.update()
        
    def show_users(self):
        """Показ страницы пользователей"""
        users_list = []
        
        for user in self.users:
            users_list.append(
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[
                                        ft.CircleAvatar(
                                            content=ft.Text(
                                                user.get("first_name", "U")[0].upper(),
                                                color=ft.colors.WHITE
                                            ),
                                            bgcolor=ft.colors.BLUE_700
                                        ),
                                        ft.Column(
                                            controls=[
                                                ft.Text(
                                                    f"{user.get('first_name', '')} {user.get('last_name', '')}".strip(),
                                                    size=16,
                                                    weight=ft.FontWeight.BOLD
                                                ),
                                                ft.Text(
                                                    f"@{user.get('username', 'без username')}",
                                                    size=12,
                                                    color=ft.colors.GREY_600
                                                )
                                            ],
                                            expand=True
                                        )
                                    ]
                                ),
                                ft.Text(
                                    f"ID: {user.get('telegram_id', 'N/A')}",
                                    size=10,
                                    color=ft.colors.GREY_500
                                ),
                                ft.Text(
                                    f"Регистрация: {self.format_date(user.get('created_at'))}",
                                    size=10,
                                    color=ft.colors.GREY_500
                                )
                            ]
                        ),
                        padding=15
                    )
                )
            )
            
        self.content.content = ft.Column(
            controls=[
                ft.Text("👥 Пользователи", size=20, weight=ft.FontWeight.BOLD),
                ft.Text(f"Всего: {len(self.users)}", size=14, color=ft.colors.GREY_600),
                ft.Column(
                    controls=users_list,
                    scroll=ft.ScrollMode.AUTO
                )
            ],
            scroll=ft.ScrollMode.AUTO
        )
        self.page.update()
        
    def show_analytics(self):
        """Показ страницы аналитики"""
        analytics_content = ft.Column(
            controls=[
                ft.Text("📊 Аналитика", size=20, weight=ft.FontWeight.BOLD),
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text("📈 Общая статистика", size=16, weight=ft.FontWeight.BOLD),
                                ft.Row(
                                    controls=[
                                        ft.Column(
                                            controls=[
                                                ft.Text("👁️", size=32),
                                                ft.Text(str(self.stats.get("total_views", 0)), size=20, weight=ft.FontWeight.BOLD),
                                                ft.Text("Просмотры", size=12)
                                            ],
                                            horizontal_alignment=ft.CrossAxisAlignment.CENTER
                                        ),
                                        ft.Column(
                                            controls=[
                                                ft.Text("🔥", size=32),
                                                ft.Text(self.stats.get("popular_section", "Нет данных"), size=16, weight=ft.FontWeight.BOLD),
                                                ft.Text("Популярный раздел", size=12)
                                            ],
                                            horizontal_alignment=ft.CrossAxisAlignment.CENTER
                                        )
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_EVENLY
                                )
                            ]
                        ),
                        padding=20
                    )
                ),
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text("📊 Статистика по разделам", size=16, weight=ft.FontWeight.BOLD),
                                ft.Text("Детальная аналитика будет доступна в веб-версии", size=12, color=ft.colors.GREY_600)
                            ]
                        ),
                        padding=20
                    )
                )
            ],
            scroll=ft.ScrollMode.AUTO
        )
        
        self.content.content = analytics_content
        self.page.update()
        
    def on_navigation_change(self, e, page: ft.Page):
        """Обработка изменения навигации"""
        self.current_page = int(e.control.selected_index)
        
        if self.current_page == 0:
            self.show_dashboard()
        elif self.current_page == 1:
            self.show_sections()
        elif self.current_page == 2:
            self.show_users()
        elif self.current_page == 3:
            self.show_analytics()
            
    def show_add_section_dialog(self):
        """Показ диалога добавления раздела"""
        title_field = ft.TextField(label="Название раздела", expand=True)
        description_field = ft.TextField(label="Описание", multiline=True, max_lines=3)
        emoji_field = ft.TextField(label="Эмодзи", hint_text="📂")
        order_field = ft.TextField(label="Порядок", value="0", keyboard_type=ft.KeyboardType.NUMBER)
        
        def save_section(e):
            asyncio.create_task(self.add_section({
                "title": title_field.value,
                "description": description_field.value,
                "emoji": emoji_field.value,
                "order_index": int(order_field.value or 0)
            }))
            page.close(dlg)
            
        dlg = ft.AlertDialog(
            title=ft.Text("Добавить раздел"),
            content=ft.Column(
                controls=[
                    title_field,
                    description_field,
                    emoji_field,
                    order_field
                ],
                height=300
            ),
            actions=[
                ft.TextButton("Отмена", on_click=lambda e: page.close(dlg)),
                ft.TextButton("Сохранить", on_click=save_section)
            ]
        )
        
        page.open(dialog=dlg)
        
    def show_edit_section_dialog(self, section):
        """Показ диалога редактирования раздела"""
        title_field = ft.TextField(label="Название", value=section.get("title", ""), expand=True)
        description_field = ft.TextField(label="Описание", value=section.get("description", ""), multiline=True, max_lines=3)
        emoji_field = ft.TextField(label="Эмодзи", value=section.get("emoji", ""))
        order_field = ft.TextField(label="Порядок", value=str(section.get("order_index", 0)), keyboard_type=ft.KeyboardType.NUMBER)
        active_switch = ft.Switch(label="Активен", value=section.get("is_active", True))
        
        def save_changes(e):
            asyncio.create_task(self.update_section(section["id"], {
                "title": title_field.value,
                "description": description_field.value,
                "emoji": emoji_field.value,
                "order_index": int(order_field.value or 0),
                "is_active": active_switch.value
            }))
            page.close(dlg)
            
        dlg = ft.AlertDialog(
            title=ft.Text("Редактировать раздел"),
            content=ft.Column(
                controls=[
                    title_field,
                    description_field,
                    emoji_field,
                    order_field,
                    active_switch
                ],
                height=350
            ),
            actions=[
                ft.TextButton("Отмена", on_click=lambda e: page.close(dlg)),
                ft.TextButton("Сохранить", on_click=save_changes)
            ]
        )
        
        page.open(dialog=dlg)
        
    async def add_section(self, data):
        """Добавление раздела"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.api_base}/sections",
                    json=data
                ) as response:
                    if response.status == 200:
                        await self.refresh_data(self.page)
                        self.show_snackbar("Раздел успешно добавлен!", ft.colors.GREEN)
                    else:
                        self.show_snackbar("Ошибка добавления раздела", ft.colors.RED)
        except Exception as e:
            self.show_snackbar(f"Ошибка: {str(e)}", ft.colors.RED)
            
    async def update_section(self, section_id, data):
        """Обновление раздела"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.put(
                    f"{self.api_base}/sections/{section_id}",
                    json=data
                ) as response:
                    if response.status == 200:
                        await self.refresh_data(self.page)
                        self.show_snackbar("Раздел успешно обновлен!", ft.colors.GREEN)
                    else:
                        self.show_snackbar("Ошибка обновления раздела", ft.colors.RED)
        except Exception as e:
            self.show_snackbar(f"Ошибка: {str(e)}", ft.colors.RED)
            
    async def delete_section(self, section):
        """Удаление раздела"""
        def confirm_delete(e):
            asyncio.create_task(self.perform_delete_section(section["id"]))
            page.close(dlg)
            
        dlg = ft.AlertDialog(
            title=ft.Text("Подтверждение"),
            content=ft.Text(f"Вы уверены, что хотите удалить раздел '{section.get('title', '')}'?"),
            actions=[
                ft.TextButton("Отмена", on_click=lambda e: page.close(dlg)),
                ft.TextButton("Удалить", on_click=confirm_delete, style=ft.ButtonStyle(color=ft.colors.RED))
            ]
        )
        
        page.open(dialog=dlg)
        
    async def perform_delete_section(self, section_id):
        """Выполнение удаления раздела"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.delete(f"{self.api_base}/sections/{section_id}") as response:
                    if response.status == 200:
                        await self.refresh_data(self.page)
                        self.show_snackbar("Раздел успешно удален!", ft.colors.GREEN)
                    else:
                        self.show_snackbar("Ошибка удаления раздела", ft.colors.RED)
        except Exception as e:
            self.show_snackbar(f"Ошибка: {str(e)}", ft.colors.RED)
            
    async def toggle_section_status(self, section, is_active):
        """Переключение статуса раздела"""
        await self.update_section(section["id"], {
            "title": section.get("title", ""),
            "description": section.get("description", ""),
            "emoji": section.get("emoji", ""),
            "order_index": section.get("order_index", 0),
            "is_active": is_active
        })
        
    def show_snackbar(self, message: str, color: str = ft.colors.BLUE):
        """Показ уведомления"""
        self.page.snack_bar = ft.SnackBar(
            content=ft.Text(message),
            bgcolor=color
        )
        self.page.snack_bar.open = True
        self.page.update()
        
    def format_date(self, date_str):
        """Форматирование даты"""
        try:
            if date_str:
                return datetime.fromisoformat(date_str.replace('Z', '+00:00')).strftime('%d.%m.%Y')
            return "Неизвестно"
        except:
            return "Неизвестно"


def main(page: ft.Page):
    """Главная функция"""
    app = AdminMobileApp()
    app.main(page)


if __name__ == "__main__":
    ft.app(target=main, view=ft.WEB_BROWSER, port=8083)
