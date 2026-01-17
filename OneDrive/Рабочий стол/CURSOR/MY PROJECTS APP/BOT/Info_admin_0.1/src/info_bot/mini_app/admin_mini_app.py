"""
Mini App для админ панели на Flet
"""

import asyncio
import json
import os
from typing import Dict, Any, List

import aiohttp
import flet as ft


class AdminMiniApp:
    """Mini App для админ панели"""
    
    def __init__(self):
        self.base_url = os.getenv("PUBLIC_ADMIN_URL", "").rstrip("/")
        self.stats = {}
        self.sections = []
    
    async def fetch_data(self, endpoint: str) -> Dict[str, Any]:
        """Получение данных с сервера"""
        try:
            async with aiohttp.ClientSession() as session:
                if not self.base_url:
                    return {}
                async with session.get(f"{self.base_url}{endpoint}") as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return {}
        except Exception as e:
            print(f"Error fetching data: {e}")
            return {}
    
    async def post_data(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Отправка данных на сервер"""
        try:
            async with aiohttp.ClientSession() as session:
                if not self.base_url:
                    return {"error": "PUBLIC_ADMIN_URL not configured"}
                async with session.post(f"{self.base_url}{endpoint}", json=data) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return {"error": f"HTTP {response.status}"}
        except Exception as e:
            print(f"Error posting data: {e}")
            return {"error": str(e)}
    
    async def load_stats(self):
        """Загрузка статистики"""
        self.stats = await self.fetch_data("/api/stats")
    
    async def load_sections(self):
        """Загрузка разделов"""
        data = await self.fetch_data("/api/sections")
        self.sections = data.get("sections", [])
    
    def create_stats_cards(self) -> List[ft.Card]:
        """Создание карточек статистики"""
        cards = []
        
        if not self.stats:
            return [ft.Card(
                content=ft.Container(
                    content=ft.Text("Загрузка статистики...", size=16),
                    padding=20
                )
            )]
        
        # Карточка пользователей
        users = self.stats.get("users", {})
        cards.append(ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Text("👥", size=32),
                    ft.Text("Пользователи", size=14, weight=ft.FontWeight.BOLD),
                    ft.Text(str(users.get("total", 0)), size=24, weight=ft.FontWeight.BOLD),
                    ft.Text(f"Новых: {users.get('new_week', 0)}", size=12)
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                padding=20,
                bgcolor=ft.colors.BLUE_50,
                border_radius=10
            )
        ))
        
        # Карточка контента
        content = self.stats.get("content", {})
        cards.append(ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Text("📝", size=32),
                    ft.Text("Контент", size=14, weight=ft.FontWeight.BOLD),
                    ft.Text(str(content.get("total", 0)), size=24, weight=ft.FontWeight.BOLD),
                    ft.Text(f"Активных: {content.get('active', 0)}", size=12)
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                padding=20,
                bgcolor=ft.colors.GREEN_50,
                border_radius=10
            )
        ))
        
        # Карточка разделов
        sections = self.stats.get("sections", {})
        cards.append(ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Text("📂", size=32),
                    ft.Text("Разделы", size=14, weight=ft.FontWeight.BOLD),
                    ft.Text(str(sections.get("total", 0)), size=24, weight=ft.FontWeight.BOLD),
                    ft.Text(f"Активных: {sections.get('active', 0)}", size=12)
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                padding=20,
                bgcolor=ft.colors.ORANGE_50,
                border_radius=10
            )
        ))
        
        # Карточка просмотров
        analytics = self.stats.get("analytics", {})
        cards.append(ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Text("👀", size=32),
                    ft.Text("Просмотры", size=14, weight=ft.FontWeight.BOLD),
                    ft.Text(str(analytics.get("total_views", 0)), size=24, weight=ft.FontWeight.BOLD),
                    ft.Text(f"Сегодня: {analytics.get('views_today', 0)}", size=12)
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                padding=20,
                bgcolor=ft.colors.PURPLE_50,
                border_radius=10
            )
        ))
        
        return cards
    
    def create_sections_list(self) -> ft.ListView:
        """Создание списка разделов"""
        if not self.sections:
            return ft.ListView([
                ft.Container(
                    content=ft.Text("Загрузка разделов...", size=16),
                    padding=20
                )
            ])
        
        items = []
        for section in self.sections:
            status_color = ft.colors.GREEN if section.get("is_active") else ft.colors.RED
            status_text = "✅" if section.get("is_active") else "❌"
            
            items.append(ft.Card(
                content=ft.Container(
                    content=ft.Row([
                        ft.Text(section.get("emoji", "📂"), size=24),
                        ft.Column([
                            ft.Text(section.get("title", ""), size=16, weight=ft.FontWeight.BOLD),
                            ft.Text(section.get("description", ""), size=12, color=ft.colors.GREY_600),
                            ft.Text(f"Контента: {section.get('content_count', 0)}", size=12)
                        ], expand=True),
                        ft.Text(status_text, size=20, color=status_color)
                    ]),
                    padding=15
                )
            ))
        
        return ft.ListView(items, height=400)
    
    async def create_section_dialog(self, page: ft.Page) -> ft.AlertDialog:
        """Диалог создания раздела"""
        title_field = ft.TextField(label="Название раздела", autofocus=True)
        description_field = ft.TextField(label="Описание", multiline=True, max_lines=3)
        emoji_field = ft.TextField(label="Эмодзи", hint_text="🏢")
        
        def create_section(e):
            if title_field.value:
                asyncio.create_task(self.create_section_async(
                    title_field.value,
                    description_field.value or "",
                    emoji_field.value or ""
                ))
                page.close_dialog()
                page.update()
        
        return ft.AlertDialog(
            title=ft.Text("Создать раздел"),
            content=ft.Column([
                title_field,
                description_field,
                emoji_field
            ], tight=True),
            actions=[
                ft.TextButton("Отмена", on_click=lambda e: page.close_dialog()),
                ft.ElevatedButton("Создать", on_click=create_section)
            ]
        )
    
    async def create_section_async(self, title: str, description: str, emoji: str):
        """Асинхронное создание раздела"""
        result = await self.post_data("/api/sections", {
            "title": title,
            "description": description,
            "emoji": emoji
        })
        
        if result.get("success"):
            await self.load_sections()
            print(f"Раздел '{title}' создан успешно!")
        else:
            print(f"Ошибка создания раздела: {result.get('error')}")
    
    def main(self, page: ft.Page):
        """Основная функция Mini App"""
        page.title = "Админ панель Info Bot"
        page.theme_mode = ft.ThemeMode.LIGHT
        page.padding = 20
        
        # Заголовок
        header = ft.Container(
            content=ft.Column([
                ft.Text("🎛️ Админ панель", size=28, weight=ft.FontWeight.BOLD),
                ft.Text("Управление Info Bot", size=16, color=ft.colors.GREY_600)
            ]),
            margin=ft.margin.only(bottom=20)
        )
        
        # Кнопки управления
        def show_create_section_dialog(e):
            asyncio.create_task(self.show_create_dialog(page))
        
        async def show_create_dialog(page):
            dialog = await self.create_section_dialog(page)
            page.dialog = dialog
            dialog.open = True
            page.update()
        
        control_buttons = ft.Row([
            ft.ElevatedButton(
                "➕ Создать раздел",
                icon=ft.icons.ADD,
                on_click=show_create_section_dialog
            ),
            ft.ElevatedButton(
                "🔄 Обновить",
                icon=ft.icons.REFRESH,
                on_click=lambda e: asyncio.create_task(self.refresh_data(page))
            )
        ], alignment=ft.MainAxisAlignment.CENTER)
        
        # Статистика
        stats_container = ft.Container(
            content=ft.Column([
                ft.Text("📊 Статистика", size=20, weight=ft.FontWeight.BOLD),
                ft.Row(self.create_stats_cards(), wrap=True)
            ]),
            margin=ft.margin.only(bottom=20)
        )
        
        # Разделы
        sections_container = ft.Container(
            content=ft.Column([
                ft.Text("📂 Разделы", size=20, weight=ft.FontWeight.BOLD),
                self.create_sections_list()
            ])
        )
        
        # Основной контент
        page.add(
            header,
            control_buttons,
            stats_container,
            sections_container
        )
        
        # Загрузка данных при старте
        asyncio.create_task(self.refresh_data(page))
    
    async def refresh_data(self, page: ft.Page):
        """Обновление данных"""
        await self.load_stats()
        await self.load_sections()
        
        # Обновляем UI
        page.controls[2].content.controls[1] = ft.Row(self.create_stats_cards(), wrap=True)
        page.controls[3].content.controls[1] = self.create_sections_list()
        page.update()


def main():
    """Запуск Mini App"""
    app = AdminMiniApp()
    ft.app(target=app.main, view=ft.WEB_BROWSER, port=8083)


if __name__ == "__main__":
    main()
