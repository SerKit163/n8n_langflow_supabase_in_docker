"""
Запуск веб-сервера для админ панели
"""

import asyncio
import logging
from aiohttp import web, web_request
from aiohttp.web import Request, Response
import aiofiles
import os
from pathlib import Path
from src.info_bot.api.database_api import DatabaseAPI

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def serve_admin_panel(request: Request) -> Response:
    """Сервирование админ панели"""
    try:
        # Путь к HTML файлу
        html_path = Path("admin_panel.html")
        
        if not html_path.exists():
            return web.Response(
                text="<h1>Админ панель не найдена</h1><p>Файл admin_panel.html не существует</p>",
                content_type="text/html",
                status=404
            )
        
        # Чтение HTML файла
        async with aiofiles.open(html_path, 'r', encoding='utf-8') as f:
            content = await f.read()
        
        return web.Response(
            text=content,
            content_type="text/html"
        )
        
    except Exception as e:
        logger.error(f"Ошибка сервирования админ панели: {e}")
        return web.Response(
            text="<h1>Ошибка сервера</h1><p>Не удалось загрузить админ панель</p>",
            content_type="text/html",
            status=500
        )


async def serve_static(request: Request) -> Response:
    """Сервирование статических файлов"""
    try:
        # Получение пути к файлу
        file_path = request.match_info['path']
        static_path = Path("static") / file_path
        
        if not static_path.exists():
            return web.Response(status=404)
        
        # Определение MIME типа
        mime_types = {
            '.css': 'text/css',
            '.js': 'application/javascript',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.svg': 'image/svg+xml',
            '.ico': 'image/x-icon'
        }
        
        content_type = mime_types.get(static_path.suffix, 'application/octet-stream')
        
        # Чтение файла
        async with aiofiles.open(static_path, 'rb') as f:
            content = await f.read()
        
        return web.Response(
            body=content,
            content_type=content_type
        )
        
    except Exception as e:
        logger.error(f"Ошибка сервирования статического файла: {e}")
        return web.Response(status=500)


async def api_stats(request: Request) -> Response:
    """API для получения статистики"""
    try:
        # Получение статистики из базы данных
        db_api = request.app['db_api']
        stats = await db_api.get_stats()
        
        return web.json_response(stats)
        
    except Exception as e:
        logger.error(f"Ошибка получения статистики: {e}")
        return web.json_response({"error": "Ошибка получения статистики"}, status=500)


async def api_sections(request: Request) -> Response:
    """API для получения разделов"""
    try:
        # Получение разделов из базы данных
        db_api = request.app['db_api']
        sections = await db_api.get_sections()
        
        return web.json_response({"sections": sections})
        
    except Exception as e:
        logger.error(f"Ошибка получения разделов: {e}")
        return web.json_response({"error": "Ошибка получения разделов"}, status=500)


async def api_create_section(request: Request) -> Response:
    """API для создания раздела"""
    try:
        data = await request.json()
        title = data.get('title')
        description = data.get('description', '')
        emoji = data.get('emoji', '')
        
        if not title:
            return web.json_response({"error": "Название раздела обязательно"}, status=400)
        
        db_api = request.app['db_api']
        section = await db_api.create_section(title, description, emoji)
        
        if section:
            return web.json_response({"success": True, "section": section})
        else:
            return web.json_response({"error": "Ошибка создания раздела"}, status=500)
        
    except Exception as e:
        logger.error(f"Ошибка создания раздела: {e}")
        return web.json_response({"error": "Ошибка создания раздела"}, status=500)


async def api_update_section(request: Request) -> Response:
    """API для обновления раздела"""
    try:
        section_id = int(request.match_info['section_id'])
        data = await request.json()
        
        db_api = request.app['db_api']
        section = await db_api.update_section(section_id, **data)
        
        if section:
            return web.json_response({"success": True, "section": section})
        else:
            return web.json_response({"error": "Раздел не найден"}, status=404)
        
    except Exception as e:
        logger.error(f"Ошибка обновления раздела: {e}")
        return web.json_response({"error": "Ошибка обновления раздела"}, status=500)


async def api_delete_section(request: Request) -> Response:
    """API для удаления раздела"""
    try:
        section_id = int(request.match_info['section_id'])
        
        db_api = request.app['db_api']
        success = await db_api.delete_section(section_id)
        
        if success:
            return web.json_response({"success": True})
        else:
            return web.json_response({"error": "Раздел не найден"}, status=404)
        
    except Exception as e:
        logger.error(f"Ошибка удаления раздела: {e}")
        return web.json_response({"error": "Ошибка удаления раздела"}, status=500)


async def api_users(request: Request) -> Response:
    """API для получения пользователей"""
    try:
        limit = int(request.query.get('limit', 10))
        
        db_api = request.app['db_api']
        users = await db_api.get_users(limit)
        
        return web.json_response({"users": users})
        
    except Exception as e:
        logger.error(f"Ошибка получения пользователей: {e}")
        return web.json_response({"error": "Ошибка получения пользователей"}, status=500)


async def create_app() -> web.Application:
    """Создание веб-приложения"""
    app = web.Application()
    
    # Инициализация базы данных
    db_api = DatabaseAPI()
    await db_api.initialize()
    app['db_api'] = db_api
    
    # Маршруты
    app.router.add_get('/', serve_admin_panel)
    app.router.add_get('/admin', serve_admin_panel)
    app.router.add_get('/static/{path:.*}', serve_static)
    app.router.add_get('/api/stats', api_stats)
    app.router.add_get('/api/sections', api_sections)
    app.router.add_post('/api/sections', api_create_section)
    app.router.add_put('/api/sections/{section_id}', api_update_section)
    app.router.add_delete('/api/sections/{section_id}', api_delete_section)
    app.router.add_get('/api/users', api_users)
    
    # Добавляем поддержку CORS
    @web.middleware
    async def cors_middleware(request, handler):
        if request.method == 'OPTIONS':
            response = web.Response()
        else:
            response = await handler(request)
        
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        return response
    
    app.middlewares.append(cors_middleware)
    
    # Обработчик закрытия приложения
    async def cleanup(app):
        await app['db_api'].close()
    
    app.on_cleanup.append(cleanup)
    
    return app


async def main():
    """Основная функция"""
    print("Запуск веб-сервера админ панели")
    print("=" * 50)
    
    # Создание приложения
    app = await create_app()
    
    # Настройка сервера
    host = os.getenv("ADMIN_HOST", "0.0.0.0")
    port = int(os.getenv("ADMIN_PORT", "8084"))
    public_admin_url = os.getenv("PUBLIC_ADMIN_URL", "").strip()
    
    if public_admin_url:
        print(f"Админ панель будет доступна по адресу: {public_admin_url}")
    else:
        print("Админ панель будет доступна по адресу: задайте PUBLIC_ADMIN_URL")
    print("=" * 50)
    print("Для остановки нажмите Ctrl+C")
    
    try:
        # Запуск сервера
        runner = web.AppRunner(app)
        await runner.setup()
        
        site = web.TCPSite(runner, host, port)
        await site.start()
        
        # Ожидание завершения
        await asyncio.Future()  # Бесконечное ожидание
        
    except KeyboardInterrupt:
        print("\n⏹️ Остановка сервера...")
    except Exception as e:
        logger.error(f"Ошибка запуска сервера: {e}")
    finally:
        await runner.cleanup()
        print("✅ Сервер остановлен")


if __name__ == '__main__':
    asyncio.run(main())
