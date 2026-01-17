"""
Обработчики интеграции с ботом
"""

import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from ..integration import AccessControlService, WelcomeScreenService, BotIntegrationService
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)


def register_integration_handlers(
    router: Router,
    access_control_service: AccessControlService,
    welcome_screen_service: WelcomeScreenService,
    bot_integration_service: BotIntegrationService,
    config: InfoBotConfig
):
    """Регистрация обработчиков интеграции"""
    
    @router.message(Command("admin"))
    async def admin_command(message: Message, state: FSMContext):
        """Обработка команды /admin"""
        try:
            await bot_integration_service.handle_admin_command(message, state)
        except Exception as e:
            logger.error(f"Error in admin command: {e}")
            await message.answer("❌ Ошибка доступа к админ-панели.")
    
    @router.callback_query(F.data == "welcome_start_setup")
    async def welcome_start_setup_callback(callback: CallbackQuery, state: FSMContext):
        """Обработка начала настройки"""
        try:
            await welcome_screen_service.handle_welcome_callback(callback, state)
        except Exception as e:
            logger.error(f"Error in welcome start setup callback: {e}")
            await callback.answer("❌ Ошибка начала настройки")
    
    @router.callback_query(F.data == "welcome_help")
    async def welcome_help_callback(callback: CallbackQuery, state: FSMContext):
        """Обработка помощи в приветствии"""
        try:
            await welcome_screen_service.handle_welcome_callback(callback, state)
        except Exception as e:
            logger.error(f"Error in welcome help callback: {e}")
            await callback.answer("❌ Ошибка загрузки помощи")
    
    @router.callback_query(F.data == "welcome_cancel")
    async def welcome_cancel_callback(callback: CallbackQuery, state: FSMContext):
        """Обработка отмены настройки"""
        try:
            await welcome_screen_service.handle_welcome_callback(callback, state)
        except Exception as e:
            logger.error(f"Error in welcome cancel callback: {e}")
            await callback.answer("❌ Ошибка отмены настройки")
    
    @router.message()
    async def handle_token_input(message: Message, state: FSMContext):
        """Обработка ввода токена"""
        try:
            current_state = await state.get_state()
            if current_state == "WelcomeStates:WAITING_TOKEN":
                token = message.text.strip()
                
                # Валидация токена
                if await welcome_screen_service.validate_bot_token(token):
                    # Сохранение токена
                    if await welcome_screen_service.save_bot_token(token):
                        await state.set_state("WelcomeStates:WAITING_ADMIN_ID")
                        await welcome_screen_service.show_admin_input(message.bot, message.chat.id)
                    else:
                        await message.answer("❌ Ошибка сохранения токена. Попробуйте еще раз.")
                else:
                    await message.answer("❌ Неверный токен бота. Проверьте правильность ввода.")
                    
        except Exception as e:
            logger.error(f"Error handling token input: {e}")
            await message.answer("❌ Ошибка обработки токена.")
    
    @router.message()
    async def handle_admin_id_input(message: Message, state: FSMContext):
        """Обработка ввода ID администратора"""
        try:
            current_state = await state.get_state()
            if current_state == "WelcomeStates:WAITING_ADMIN_ID":
                try:
                    admin_id = int(message.text.strip())
                    
                    # Создание первого администратора
                    if await welcome_screen_service.create_first_admin(
                        telegram_id=admin_id,
                        username=message.from_user.username or "",
                        first_name=message.from_user.first_name or "",
                        last_name=message.from_user.last_name or ""
                    ):
                        await state.set_state("WelcomeStates:CONFIGURATION_COMPLETE")
                        await welcome_screen_service.show_completion_message(message.bot, message.chat.id)
                    else:
                        await message.answer("❌ Ошибка создания администратора. Попробуйте еще раз.")
                        
                except ValueError:
                    await message.answer("❌ Неверный формат ID. Введите числовой ID.")
                    
        except Exception as e:
            logger.error(f"Error handling admin ID input: {e}")
            await message.answer("❌ Ошибка обработки ID администратора.")
    
    @router.callback_query(lambda c: c.data.startswith("section_") and 
                           not c.data.startswith("section_no_category:") and
                           not c.data.startswith("section_categories:") and
                           not c.data.startswith("section_content:"))
    async def section_callback(callback: CallbackQuery):
        """Обработка выбора раздела"""
        try:
            # Проверяем, что это действительно формат section_{number}
            parts = callback.data.split("_")
            if len(parts) == 2 and parts[1].isdigit():
                section_id = int(parts[1])
                await bot_integration_service.handle_section_callback(callback, section_id)
            else:
                # Если формат не соответствует, пропускаем обработку
                return
        except Exception as e:
            logger.error(f"Error in section callback: {e}")
            await callback.answer("❌ Ошибка загрузки раздела")
    
    @router.callback_query(F.data.startswith("category_"))
    async def category_callback(callback: CallbackQuery):
        """Обработка выбора категории"""
        try:
            category_id = int(callback.data.split("_")[1])
            # Здесь можно добавить логику для категорий
            await callback.answer("Функция категорий в разработке")
        except Exception as e:
            logger.error(f"Error in category callback: {e}")
            await callback.answer("❌ Ошибка загрузки категории")
    
    @router.callback_query(F.data.startswith("content_"))
    async def content_callback(callback: CallbackQuery):
        """Обработка выбора контента"""
        try:
            content_id = int(callback.data.split("_")[1])
            await bot_integration_service.handle_content_callback(callback, content_id)
        except Exception as e:
            logger.error(f"Error in content callback: {e}")
            await callback.answer("❌ Ошибка загрузки контента")
    
    @router.callback_query(F.data == "back_to_menu")
    async def back_to_menu_callback(callback: CallbackQuery, state: FSMContext):
        """Возврат в главное меню"""
        try:
            await callback.answer()
            # Здесь можно добавить логику возврата в меню
            await callback.message.edit_text(
                "📋 <b>Главное меню</b>\n\nВыберите действие:",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"Error in back to menu callback: {e}")
            await callback.answer("❌ Ошибка возврата в меню")
    
    @router.callback_query(F.data.startswith("favorite_"))
    async def favorite_callback(callback: CallbackQuery):
        """Обработка добавления в избранное"""
        try:
            content_id = int(callback.data.split("_")[1])
            # Здесь можно добавить логику избранного
            await callback.answer("❤️ Добавлено в избранное!")
        except Exception as e:
            logger.error(f"Error in favorite callback: {e}")
            await callback.answer("❌ Ошибка добавления в избранное")
