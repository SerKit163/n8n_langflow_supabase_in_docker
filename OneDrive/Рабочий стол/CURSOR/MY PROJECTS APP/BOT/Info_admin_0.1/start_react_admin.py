#!/usr/bin/env python3
"""
🚀 Запуск FastAPI сервера с React UI
"""

import argparse
import asyncio
import logging
import os
import uvicorn
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from src.info_bot.mini_app.web_api import WebAPI

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def create_react_app(ui_mode: str = "react") -> FastAPI:
    """Создание FastAPI приложения с React UI"""
    try:
        # Создание API
        web_api = WebAPI(ui_mode=ui_mode)
        await web_api.initialize()
        
        # Получение основного приложения
        app = web_api.app
        
        # Добавление CORS middleware
        allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "").strip()
        allowed_origins = [origin.strip() for origin in allowed_origins_env.split(",") if origin.strip()]
        if not allowed_origins:
            allowed_origins = ["*"]
        app.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # Путь к React build
        react_build_path = Path("react-admin/build")
        
        if react_build_path.exists():
            logger.info("✅ React build найден, подключаем статические файлы")
            
            # Serve React build files
            app.mount("/static", StaticFiles(directory=str(react_build_path / "static")), name="static")
            
            # Переопределяем главную страницу для React UI
            @app.get("/", response_class=FileResponse, include_in_schema=False)
            async def serve_react():
                """Serve React app"""
                return FileResponse(str(react_build_path / "index.html"))
            
            # Переопределяем статические файлы для React
            @app.get("/{path:path}", response_class=FileResponse, include_in_schema=False)
            async def serve_react_static(path: str):
                """Serve React static files"""
                # Проверяем, что это не API запрос
                if not path.startswith('api/') and not path.startswith('docs'):
                    file_path = react_build_path / path
                    if file_path.exists():
                        return FileResponse(str(file_path))
                    # Fallback to index.html for React Router
                    return FileResponse(str(react_build_path / "index.html"))
                # API requests should be handled by existing routes
                return {"error": "Not found"}
        else:
            logger.warning("⚠️ React build не найден, запускаем только API")
            
            @app.get("/", response_class=FileResponse)
            async def serve_api_info():
                """API info page"""
                return {
                    "message": "Info Bot API Server",
                    "version": "1.0.0",
                    "docs": "/docs",
                    "api": "/api",
                    "note": "React UI build не найден. Запустите 'npm run build' в папке react-admin"
                }
        
        logger.info("✅ FastAPI приложение создано успешно")
        return app
        
    except Exception as e:
        logger.error(f"❌ Ошибка создания приложения: {e}")
        raise

async def main():
    """Основная функция запуска"""
    try:
        parser = argparse.ArgumentParser(description="Запуск React UI + API")
        parser.add_argument(
            "--ui-mode",
            choices=["auto", "react", "legacy"],
            default=os.getenv("ADMIN_UI_MODE", "react"),
            help="Какой фронтенд отдавать: auto/react/legacy (по умолчанию react)",
        )
        args = parser.parse_args()

        # Создание приложения
        app = await create_react_app(ui_mode=args.ui_mode)
        
        logger.info("🚀 Запуск React Admin Panel...")
        logger.info(f"Режим UI: {args.ui_mode}")
        public_admin_url = os.getenv("PUBLIC_ADMIN_URL", "").strip()
        if public_admin_url:
            logger.info(f"📍 UI: {public_admin_url}")
            logger.info(f"🔧 API: {public_admin_url.rstrip('/')}/api/")
            logger.info(f"📚 Docs: {public_admin_url.rstrip('/')}/docs")
        else:
            logger.info("📍 UI: задайте PUBLIC_ADMIN_URL")
        
        # Запуск сервера
        config = uvicorn.Config(
            app=app,
            host="0.0.0.0",
            port=8084,
            log_level="info",
            access_log=True,
            reload=True  # Автоперезагрузка для разработки
        )
        
        server = uvicorn.Server(config)
        await server.serve()
        
    except KeyboardInterrupt:
        logger.info("⏹️ Остановка сервера...")
    except Exception as e:
        logger.error(f"❌ Ошибка запуска сервера: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
