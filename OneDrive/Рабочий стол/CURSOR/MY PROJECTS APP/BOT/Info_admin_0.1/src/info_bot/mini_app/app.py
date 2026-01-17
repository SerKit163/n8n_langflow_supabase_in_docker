"""
Mini App на Flet 0.28.0 для админки
"""

import logging
import flet as ft
from aiohttp import web
from typing import Dict, Any, List
import json
import httpx
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)


class InfoBotMiniApp:
    """Mini App для админки инфо-бота"""
    
    def __init__(self, config: InfoBotConfig):
        self.config = config
        base_url = (config.mini_app.url or "").rstrip("/")
        self.api_base_url = f"{base_url}/api" if base_url else "/api"
        self.jwt_token = None
        
    def create_app(self) -> web.Application:
        """Создание веб-приложения"""
        app = web.Application()
        
        # Настройка маршрутов
        app.router.add_get("/", self.index_handler)
        app.router.add_get("/admin", self.admin_handler)
        app.router.add_static("/static", "static")
        
        return app
    
    async def index_handler(self, request):
        """Главная страница"""
        return web.Response(
            text="""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Info Bot Admin</title>
                <meta charset="utf-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <script src="https://cdn.jsdelivr.net/npm/flet@0.28.0/dist/flet.js"></script>
            </head>
            <body>
                <div id="flet-app"></div>
                <script>
                    flet.app(target="flet-app", main=main);
                </script>
            </body>
            </html>
            """,
            content_type="text/html"
        )
    
    async def admin_handler(self, request):
        """Админ панель"""
        return web.Response(
            text="""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Info Bot Admin Panel</title>
                <meta charset="utf-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <script src="https://cdn.jsdelivr.net/npm/flet@0.28.0/dist/flet.js"></script>
            </head>
            <body>
                <div id="flet-app"></div>
                <script>
                    flet.app(target="flet-app", main=admin_main);
                </script>
            </body>
            </html>
            """,
            content_type="text/html"
        )


def main(page: ft.Page):
    """Основная функция Flet приложения"""
    
    # Настройка страницы
    page.title = "Info Bot Admin"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 20
    page.bgcolor = ft.colors.BLUE_GREY_50
    
    # Состояние приложения
    sections = []
    contents = []
    current_section = None
    
    # Заголовок
    title = ft.Text(
        "🚀 Info Bot Admin Panel",
        size=32,
        weight=ft.FontWeight.BOLD,
        color=ft.colors.BLUE_800
    )
    
    # Карточки статистики
    stats_row = ft.Row([
        ft.Container(
            content=ft.Column([
                ft.Icon(ft.icons.PEOPLE, size=40, color=ft.colors.BLUE),
                ft.Text("Пользователи", size=16, weight=ft.FontWeight.BOLD),
                ft.Text("0", size=24, color=ft.colors.BLUE_600, key="users_count")
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor=ft.colors.WHITE,
            border_radius=10,
            shadow=ft.BoxShadow(
                spread_radius=1,
                blur_radius=15,
                color=ft.colors.with_opacity(0.1, ft.colors.BLACK),
                offset=ft.Offset(0, 5)
            ),
            expand=True
        ),
        ft.Container(
            content=ft.Column([
                ft.Icon(ft.icons.ARTICLE, size=40, color=ft.colors.GREEN),
                ft.Text("Контент", size=16, weight=ft.FontWeight.BOLD),
                ft.Text("0", size=24, color=ft.colors.GREEN_600, key="content_count")
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor=ft.colors.WHITE,
            border_radius=10,
            shadow=ft.BoxShadow(
                spread_radius=1,
                blur_radius=15,
                color=ft.colors.with_opacity(0.1, ft.colors.BLACK),
                offset=ft.Offset(0, 5)
            ),
            expand=True
        ),
        ft.Container(
            content=ft.Column([
                ft.Icon(ft.icons.SMART_TOY, size=40, color=ft.colors.ORANGE),
                ft.Text("Разделы", size=16, weight=ft.FontWeight.BOLD),
                ft.Text("0", size=24, color=ft.colors.ORANGE_600, key="sections_count")
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor=ft.colors.WHITE,
            border_radius=10,
            shadow=ft.BoxShadow(
                spread_radius=1,
                blur_radius=15,
                color=ft.colors.with_opacity(0.1, ft.colors.BLACK),
                offset=ft.Offset(0, 5)
            ),
            expand=True
        )
    ], spacing=20)
    
    # Кнопки управления
    management_buttons = ft.Row([
        ft.ElevatedButton(
            "📝 Управление контентом",
            icon=ft.icons.EDIT,
            style=ft.ButtonStyle(
                bgcolor=ft.colors.BLUE,
                color=ft.colors.WHITE
            ),
            on_click=lambda e: show_content_management()
        ),
        ft.ElevatedButton(
            "📊 Аналитика",
            icon=ft.icons.ANALYTICS,
            style=ft.ButtonStyle(
                bgcolor=ft.colors.GREEN,
                color=ft.colors.WHITE
            ),
            on_click=lambda e: show_analytics()
        ),
        ft.ElevatedButton(
            "🎨 Шаблоны",
            icon=ft.icons.TEMPLATE,
            style=ft.ButtonStyle(
                bgcolor=ft.colors.PURPLE,
                color=ft.colors.WHITE
            ),
            on_click=lambda e: show_templates()
        )
    ], spacing=10)
    
    # Список разделов
    sections_list = ft.ListView(
        height=300,
        spacing=10,
        padding=ft.padding.all(10)
    )
    
    # Диалог создания раздела
    def create_section_dialog():
        title_field = ft.TextField(
            label="Название раздела",
            hint_text="Введите название раздела"
        )
        description_field = ft.TextField(
            label="Описание",
            hint_text="Описание раздела (необязательно)",
            multiline=True,
            max_lines=3
        )
        emoji_field = ft.TextField(
            label="Эмодзи",
            hint_text="Эмодзи для раздела (необязательно)"
        )
        
        def create_section(e):
            if title_field.value:
                # Здесь будет логика создания раздела
                page.show_snack_bar(
                    ft.SnackBar(ft.Text(f"Раздел '{title_field.value}' создан!"))
                )
                create_dialog.open = False
                page.update()
                load_sections()
        
        create_dialog = ft.AlertDialog(
            title=ft.Text("Создать новый раздел"),
            content=ft.Column([
                title_field,
                description_field,
                emoji_field
            ], tight=True),
            actions=[
                ft.TextButton("Отмена", on_click=lambda e: setattr(create_dialog, 'open', False) or page.update()),
                ft.ElevatedButton("Создать", on_click=create_section)
            ],
            actions_alignment=ft.MainAxisAlignment.END
        )
        
        page.dialog = create_dialog
        create_dialog.open = True
        page.update()
    
    # Кнопка добавления раздела
    add_section_btn = ft.FloatingActionButton(
        icon=ft.icons.ADD,
        text="Добавить раздел",
        on_click=lambda e: create_section_dialog()
    )
    
    # Функции
    def load_sections():
        """Загрузка разделов"""
        # Здесь будет загрузка из API
        sections_list.controls.clear()
        
        # Примеры разделов
        sample_sections = [
            {"id": 1, "title": "О нас", "emoji": "🏢", "content_count": 3},
            {"id": 2, "title": "Услуги", "emoji": "⚙️", "content_count": 5},
            {"id": 3, "title": "Контакты", "emoji": "📞", "content_count": 2},
        ]
        
        for section in sample_sections:
            section_card = ft.Card(
                content=ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Text(f"{section['emoji']} {section['title']}", 
                                   size=18, weight=ft.FontWeight.BOLD),
                            ft.IconButton(
                                icon=ft.icons.EDIT,
                                tooltip="Редактировать",
                                on_click=lambda e, s=section: edit_section(s)
                            ),
                            ft.IconButton(
                                icon=ft.icons.DELETE,
                                tooltip="Удалить",
                                icon_color=ft.colors.RED,
                                on_click=lambda e, s=section: delete_section(s)
                            )
                        ]),
                        ft.Text(f"Контента: {section['content_count']}", 
                               size=14, color=ft.colors.GREY_600)
                    ]),
                    padding=15
                )
            )
            sections_list.controls.append(section_card)
        
        page.update()
    
    def edit_section(section):
        """Редактирование раздела"""
        page.show_snack_bar(
            ft.SnackBar(ft.Text(f"Редактирование раздела: {section['title']}"))
        )
    
    def delete_section(section):
        """Удаление раздела"""
        def confirm_delete(e):
            page.show_snack_bar(
                ft.SnackBar(ft.Text(f"Раздел '{section['title']}' удален"))
            )
            delete_dialog.open = False
            page.update()
            load_sections()
        
        delete_dialog = ft.AlertDialog(
            title=ft.Text("Подтверждение удаления"),
            content=ft.Text(f"Вы уверены, что хотите удалить раздел '{section['title']}'?"),
            actions=[
                ft.TextButton("Отмена", on_click=lambda e: setattr(delete_dialog, 'open', False) or page.update()),
                ft.ElevatedButton("Удалить", on_click=confirm_delete, 
                                style=ft.ButtonStyle(bgcolor=ft.colors.RED))
            ]
        )
        
        page.dialog = delete_dialog
        delete_dialog.open = True
        page.update()
    
    def show_content_management():
        """Показать управление контентом"""
        page.show_snack_bar(
            ft.SnackBar(ft.Text("Управление контентом - функция в разработке"))
        )
    
    def show_analytics():
        """Показать аналитику"""
        page.show_snack_bar(
            ft.SnackBar(ft.Text("Аналитика - функция в разработке"))
        )
    
    def show_templates():
        """Показать шаблоны"""
        page.show_snack_bar(
            ft.SnackBar(ft.Text("Шаблоны - функция в разработке"))
        )
    
    # Информация о версиях
    version_info = ft.Container(
        content=ft.Column([
            ft.Text("📋 Информация о версиях:", size=16, weight=ft.FontWeight.BOLD),
            ft.Text("🤖 aiogram: 3.22.0", size=14),
            ft.Text("🎨 Flet: 0.28.0", size=14),
            ft.Text("🗄️ SQLite + SQLAlchemy: 2.0.23", size=14),
            ft.Text("⚡ FastAPI: 0.104.1", size=14)
        ]),
        padding=15,
        bgcolor=ft.colors.BLUE_GREY_100,
        border_radius=10,
        margin=ft.margin.only(top=20)
    )
    
    # Сборка интерфейса
    page.add(
        ft.Column([
            title,
            ft.Divider(height=20, color=ft.colors.TRANSPARENT),
            stats_row,
            ft.Divider(height=20, color=ft.colors.TRANSPARENT),
            management_buttons,
            ft.Divider(height=20, color=ft.colors.TRANSPARENT),
            ft.Text("📂 Разделы контента", size=20, weight=ft.FontWeight.BOLD),
            sections_list,
            version_info
        ], spacing=0, scroll=ft.ScrollMode.AUTO)
    )
    
    # Загрузка данных при старте
    load_sections()


def admin_main(page: ft.Page):
    """Админская версия приложения"""
    main(page)  # Пока используем ту же логику


def create_mini_app(config: InfoBotConfig) -> web.Application:
    """
    Создание Mini App для админки
    
    Args:
        config: Конфигурация модуля
        
    Returns:
        aiohttp web application
    """
    mini_app = InfoBotMiniApp(config)
    return mini_app.create_app()