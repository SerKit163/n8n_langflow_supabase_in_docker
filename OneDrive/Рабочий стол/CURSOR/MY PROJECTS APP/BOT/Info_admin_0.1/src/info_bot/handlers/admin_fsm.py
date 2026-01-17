"""
FSM обработчики для админ панели
"""

import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import Command

from ..keyboards.inline import create_admin_content_keyboard
from ..services import UserService, ContentService, SectionService, CategoryService
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)


class AdminStates(StatesGroup):
    """Состояния админ панели"""
    MAIN_MENU = State()
    MANAGE_SECTIONS = State()
    MANAGE_CATEGORIES = State()
    MANAGE_CONTENT = State()
    ADD_SECTION = State()
    EDIT_SECTION = State()
    ADD_CATEGORY = State()
    EDIT_CATEGORY = State()
    ADD_CONTENT = State()
    EDIT_CONTENT = State()
    WAITING_SECTION_TITLE = State()
    WAITING_SECTION_DESCRIPTION = State()
    WAITING_SECTION_EMOJI = State()
    WAITING_CATEGORY_TITLE = State()
    WAITING_CATEGORY_DESCRIPTION = State()
    WAITING_CATEGORY_EMOJI = State()
    WAITING_CONTENT_TITLE = State()
    WAITING_CONTENT_TEXT = State()
    WAITING_CONTENT_SECTION = State()


def register_admin_fsm_handlers(
    router: Router,
    user_service: UserService,
    content_service: ContentService,
    section_service: SectionService,
    category_service: CategoryService,
    config: InfoBotConfig
):
    """Регистрация FSM обработчиков админ панели"""
    
    @router.message(Command("admin_panel"))
    async def admin_panel_command(message: Message, state: FSMContext):
        """Команда для открытия админ панели"""
        try:
            user_id = message.from_user.id
            
            # Проверка прав администратора
            if not await user_service.is_admin(user_id):
                await message.answer("❌ У вас нет прав администратора.")
                return
            
            await state.set_state(AdminStates.MAIN_MENU)
            await show_admin_main_menu(message, state)
            
        except Exception as e:
            logger.error(f"Error in admin panel command: {e}")
            await message.answer("❌ Ошибка открытия админ панели.")
    
    @router.callback_query(F.data == "admin_main_menu")
    async def admin_main_menu_callback(callback: CallbackQuery, state: FSMContext):
        """Возврат в главное меню админки"""
        try:
            await callback.answer()
            await state.set_state(AdminStates.MAIN_MENU)
            await show_admin_main_menu(callback.message, state)
        except Exception as e:
            logger.error(f"Error in admin main menu callback: {e}")
    
    @router.callback_query(F.data == "admin_manage_sections")
    async def admin_manage_sections_callback(callback: CallbackQuery, state: FSMContext):
        """Управление разделами"""
        try:
            await callback.answer()
            await state.set_state(AdminStates.MANAGE_SECTIONS)
            await show_sections_management(callback.message, state, config)
        except Exception as e:
            logger.error(f"Error in manage sections callback: {e}")
    
    @router.callback_query(F.data == "admin_manage_content")
    async def admin_manage_content_callback(callback: CallbackQuery, state: FSMContext):
        """Управление контентом"""
        try:
            await callback.answer()
            await state.set_state(AdminStates.MANAGE_CONTENT)
            await show_content_management(callback.message, state)
        except Exception as e:
            logger.error(f"Error in manage content callback: {e}")
    
    @router.callback_query(F.data == "admin_add_section")
    async def admin_add_section_callback(callback: CallbackQuery, state: FSMContext):
        """Добавление нового раздела"""
        try:
            await callback.answer()
            await state.set_state(AdminStates.WAITING_SECTION_TITLE)
            await callback.message.edit_text(
                "📝 <b>Добавление нового раздела</b>\n\n"
                "Введите название раздела:",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"Error in add section callback: {e}")
    
    @router.message(AdminStates.WAITING_SECTION_TITLE)
    async def process_section_title(message: Message, state: FSMContext):
        """Обработка названия раздела"""
        try:
            await state.update_data(section_title=message.text)
            await state.set_state(AdminStates.WAITING_SECTION_DESCRIPTION)
            
            await message.answer(
                "📝 Введите описание раздела (или отправьте '-' для пропуска):",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"Error processing section title: {e}")
    
    @router.message(AdminStates.WAITING_SECTION_DESCRIPTION)
    async def process_section_description(message: Message, state: FSMContext):
        """Обработка описания раздела"""
        try:
            description = message.text if message.text != "-" else None
            await state.update_data(section_description=description)
            await state.set_state(AdminStates.WAITING_SECTION_EMOJI)
            
            await message.answer(
                "😊 Введите эмодзи для раздела (или отправьте '-' для пропуска):",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"Error processing section description: {e}")
    
    @router.message(AdminStates.WAITING_SECTION_EMOJI)
    async def process_section_emoji(message: Message, state: FSMContext):
        """Обработка эмодзи раздела и создание раздела"""
        try:
            emoji = message.text if message.text != "-" else None
            
            # Получение данных из состояния
            data = await state.get_data()
            title = data.get("section_title")
            description = data.get("section_description")
            
            # Создание раздела
            section = await section_service.create_section(
                title=title,
                description=description,
                emoji=emoji,
                button_text=title,
                button_emoji=emoji
            )
            
            if section:
                await message.answer(
                    f"✅ <b>Раздел создан успешно!</b>\n\n"
                    f"📂 Название: {section.title}\n"
                    f"📝 Описание: {section.description or 'Не указано'}\n"
                    f"😊 Эмодзи: {section.emoji or 'Не указано'}",
                    parse_mode="HTML"
                )
            else:
                await message.answer("❌ Ошибка создания раздела.")
            
            # Возврат в меню управления разделами
            await state.set_state(AdminStates.MANAGE_SECTIONS)
            await show_sections_management(message, state, config)
            
        except Exception as e:
            logger.error(f"Error processing section emoji: {e}")
            await message.answer("❌ Ошибка создания раздела.")
    
    @router.callback_query(F.data.startswith("admin_edit_section:"))
    async def admin_edit_section_callback(callback: CallbackQuery, state: FSMContext):
        """Редактирование раздела"""
        try:
            await callback.answer()
            section_id = int(callback.data.split(":")[1])
            
            # Получение раздела
            section = await section_service.get_section_by_id(section_id)
            if not section:
                await callback.message.edit_text("❌ Раздел не найден.")
                return
            
            # Показ информации о разделе
            section_info = f"""
📂 <b>Информация о разделе</b>

<b>Название:</b> {section.title}
<b>Описание:</b> {section.description or 'Не указано'}
<b>Эмодзи:</b> {section.emoji or 'Не указано'}
<b>Статус:</b> {'✅ Активен' if section.is_active else '❌ Неактивен'}
<b>В меню:</b> {'✅ Да' if section.show_in_menu else '❌ Нет'}
<b>Порядок:</b> {section.order_index}
<b>Создан:</b> {section.created_at.strftime('%d.%m.%Y %H:%M')}
            """
            
            # Создание клавиатуры для редактирования
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            
            builder.button(
                text="✏️ Редактировать название",
                callback_data=f"edit_section_title:{section_id}"
            )
            builder.button(
                text="📝 Редактировать описание",
                callback_data=f"edit_section_desc:{section_id}"
            )
            builder.button(
                text="😊 Редактировать эмодзи",
                callback_data=f"edit_section_emoji:{section_id}"
            )
            builder.button(
                text="🔄 Переключить статус",
                callback_data=f"toggle_section_status:{section_id}"
            )
            builder.button(
                text="🗑️ Удалить раздел",
                callback_data=f"delete_section:{section_id}"
            )
            builder.button(
                text="⬅️ Назад",
                callback_data="admin_manage_sections"
            )
            
            builder.adjust(1)
            
            await callback.message.edit_text(
                section_info,
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Error in edit section callback: {e}")
    
    @router.callback_query(F.data.startswith("toggle_section_status:"))
    async def toggle_section_status_callback(callback: CallbackQuery, state: FSMContext):
        """Переключение статуса раздела"""
        try:
            await callback.answer()
            section_id = int(callback.data.split(":")[1])
            
            # Получение раздела
            section = await section_service.get_section_by_id(section_id)
            if not section:
                await callback.message.edit_text("❌ Раздел не найден.")
                return
            
            # Переключение статуса
            new_status = not section.is_active
            updated_section = await section_service.update_section(
                section_id=section_id,
                is_active=new_status
            )
            
            if updated_section:
                status_text = "активирован" if new_status else "деактивирован"
                await callback.message.edit_text(
                    f"✅ Раздел '{section.title}' {status_text}!"
                )
            else:
                await callback.message.edit_text("❌ Ошибка изменения статуса.")
            
        except Exception as e:
            logger.error(f"Error toggling section status: {e}")
    
    @router.callback_query(F.data.startswith("delete_section:"))
    async def delete_section_callback(callback: CallbackQuery, state: FSMContext):
        """Удаление раздела"""
        try:
            await callback.answer()
            section_id = int(callback.data.split(":")[1])
            
            # Получение раздела
            section = await section_service.get_section_by_id(section_id)
            if not section:
                await callback.message.edit_text("❌ Раздел не найден.")
                return
            
            # Подтверждение удаления
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            
            builder.button(
                text="✅ Да, удалить",
                callback_data=f"confirm_delete_section:{section_id}"
            )
            builder.button(
                text="❌ Отмена",
                callback_data=f"admin_edit_section:{section_id}"
            )
            
            builder.adjust(1)
            
            await callback.message.edit_text(
                f"⚠️ <b>Подтверждение удаления</b>\n\n"
                f"Вы уверены, что хотите удалить раздел '{section.title}'?\n\n"
                f"<b>Внимание:</b> Это действие нельзя отменить!",
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Error in delete section callback: {e}")
    
    @router.callback_query(F.data.startswith("confirm_delete_section:"))
    async def confirm_delete_section_callback(callback: CallbackQuery, state: FSMContext):
        """Подтверждение удаления раздела"""
        try:
            await callback.answer()
            section_id = int(callback.data.split(":")[1])
            
            # Удаление раздела
            success = await section_service.delete_section(section_id)
            
            if success:
                await callback.message.edit_text("✅ Раздел удален успешно!")
            else:
                await callback.message.edit_text("❌ Ошибка удаления раздела.")
            
            # Возврат к управлению разделами
            await show_sections_management(callback.message, state, config)
            
        except Exception as e:
            logger.error(f"Error confirming section deletion: {e}")


async def show_admin_main_menu(message: Message, state: FSMContext):
    """Показ главного меню админки"""
    try:
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        
        builder.button(
            text="📂 Управление разделами",
            callback_data="admin_manage_sections"
        )
        builder.button(
            text="🏷️ Управление категориями",
            callback_data="admin_manage_categories"
        )
        builder.button(
            text="📝 Управление контентом",
            callback_data="admin_manage_content"
        )
        builder.button(
            text="📊 Статистика",
            callback_data="admin_stats"
        )
        builder.button(
            text="⚙️ Настройки",
            callback_data="admin_settings"
        )
        
        builder.adjust(1)
        
        admin_text = """
⚙️ <b>Админ панель</b>

Добро пожаловать в панель управления ботом!

<b>Доступные функции:</b>
📂 Управление разделами - создание, редактирование, удаление разделов
🏷️ Управление категориями - создание, редактирование, удаление категорий
📝 Управление контентом - добавление и редактирование контента
📊 Статистика - просмотр аналитики бота
⚙️ Настройки - настройки бота

Выберите действие из меню ниже 👇
        """
        
        await message.answer(
            admin_text,
            reply_markup=builder.as_markup(),
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Error showing admin main menu: {e}")


async def show_sections_management(message: Message, state: FSMContext, config: InfoBotConfig = None):
    """Показ управления разделами"""
    try:
        from ..services import SectionService
        from ..database.database import DatabaseService
        from ..core.config import InfoBotConfig
        
        # Создание сервиса разделов
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        
        # Используем переданную конфигурацию или создаем временную
        if config is None:
            config = InfoBotConfig(bot_token="test", admin_telegram_ids=[123])
        
        section_service = SectionService(db_service, config)
        
        # Получение всех разделов
        sections = await section_service.get_active_sections()
        
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        
        # Кнопки разделов
        for section in sections:
            status_emoji = "✅" if section.is_active else "❌"
            builder.button(
                text=f"{status_emoji} {section.emoji or '📂'} {section.title}",
                callback_data=f"admin_edit_section:{section.id}"
            )
        
        # Кнопки управления
        builder.button(
            text="➕ Добавить раздел",
            callback_data="admin_add_section"
        )
        builder.button(
            text="⬅️ Главное меню",
            callback_data="admin_main_menu"
        )
        
        builder.adjust(1)
        
        sections_text = f"""
📂 <b>Управление разделами</b>

<b>Всего разделов:</b> {len(sections)}

<b>Активные разделы:</b>
"""
        
        if sections:
            for section in sections:
                status = "✅" if section.is_active else "❌"
                sections_text += f"{status} {section.emoji or '📂'} {section.title}\n"
        else:
            sections_text += "Пока нет разделов"
        
        sections_text += "\n\nВыберите раздел для редактирования или добавьте новый:"
        
        await message.answer(
            sections_text,
            reply_markup=builder.as_markup(),
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Error showing sections management: {e}")


async def show_categories_management(message: Message, state: FSMContext, config: InfoBotConfig = None):
    """Показ управления категориями"""
    try:
        from ..services import SectionService, CategoryService
        from ..database.database import DatabaseService
        from ..core.config import InfoBotConfig
        
        # Создание сервисов
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        
        # Используем переданную конфигурацию или создаем временную
        if config is None:
            config = InfoBotConfig(bot_token="test", admin_telegram_ids=[123])
        
        section_service = SectionService(db_service, config)
        category_service = CategoryService(db_service, config)
        
        # Получение всех разделов
        sections = await section_service.get_active_sections()
        
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        
        # Кнопки разделов с категориями
        for section in sections:
            categories = await category_service.get_categories_by_section(section.id)
            categories_count = len(categories)
            builder.button(
                text=f"{section.emoji or '📂'} {section.title} ({categories_count})",
                callback_data=f"admin_manage_section_categories:{section.id}"
            )
        
        # Кнопки управления
        builder.button(
            text="➕ Добавить категорию",
            callback_data="admin_add_category"
        )
        builder.button(
            text="⬅️ Главное меню",
            callback_data="admin_main_menu"
        )
        
        builder.adjust(1)
        
        categories_text = f"""
🏷️ <b>Управление категориями</b>

<b>Разделы с категориями:</b>
"""
        
        if sections:
            for section in sections:
                categories = await category_service.get_categories_by_section(section.id)
                categories_count = len(categories)
                categories_text += f"{section.emoji or '📂'} {section.title} - {categories_count} категорий\n"
        else:
            categories_text += "Пока нет разделов"
        
        categories_text += """
        
Выберите раздел для управления категориями или добавьте новую 👇
        """
        
        await message.answer(
            categories_text,
            reply_markup=builder.as_markup(),
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Error showing categories management: {e}")


    # Обработчики для управления категориями
    @router.callback_query(F.data == "admin_manage_categories")
    async def admin_manage_categories_callback(callback: CallbackQuery, state: FSMContext):
        """Обработчик управления категориями"""
        try:
            await callback.answer()
            await show_categories_management(callback.message, state, config)
        except Exception as e:
            logger.error(f"Error in admin manage categories callback: {e}")

    @router.callback_query(F.data.startswith("admin_manage_section_categories:"))
    async def admin_manage_section_categories_callback(callback: CallbackQuery, state: FSMContext):
        """Обработчик управления категориями раздела"""
        try:
            await callback.answer()
            section_id = int(callback.data.split(":")[1])
            
            # Получение раздела и его категорий
            section = await section_service.get_section_by_id(section_id)
            categories = await category_service.get_categories_by_section(section_id)
            
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            
            # Кнопки категорий
            for category in categories:
                status_emoji = "✅" if category.is_active else "❌"
                builder.button(
                    text=f"{status_emoji} {category.emoji or '🏷️'} {category.title}",
                    callback_data=f"admin_edit_category:{category.id}"
                )
            
            # Кнопки управления
            builder.button(
                text=f"➕ Добавить категорию в {section.title}",
                callback_data=f"admin_add_category_to_section:{section_id}"
            )
            builder.button(
                text="⬅️ Назад к категориям",
                callback_data="admin_manage_categories"
            )
            
            builder.adjust(1)
            
            categories_text = f"""
🏷️ <b>Категории раздела "{section.title}"</b>

<b>Всего категорий:</b> {len(categories)}

<b>Категории:</b>
"""
            
            if categories:
                for category in categories:
                    status = "✅" if category.is_active else "❌"
                    categories_text += f"{status} {category.emoji or '🏷️'} {category.title}\n"
            else:
                categories_text += "Пока нет категорий в этом разделе"
            
            categories_text += """
            
Выберите категорию для редактирования или добавьте новую 👇
            """
            
            await callback.message.edit_text(
                categories_text,
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Error in admin manage section categories callback: {e}")

    @router.callback_query(F.data.startswith("admin_add_category_to_section:"))
    async def admin_add_category_to_section_callback(callback: CallbackQuery, state: FSMContext):
        """Обработчик добавления категории в раздел"""
        try:
            await callback.answer()
            section_id = int(callback.data.split(":")[1])
            
            await state.update_data(section_id=section_id)
            await state.set_state(AdminStates.WAITING_CATEGORY_TITLE)
            
            await callback.message.edit_text(
                "🏷️ <b>Добавление категории</b>\n\n"
                "Введите название новой категории:",
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Error in admin add category to section callback: {e}")

    @router.message(AdminStates.WAITING_CATEGORY_TITLE)
    async def process_category_title(message: Message, state: FSMContext):
        """Обработка названия категории"""
        try:
            title = message.text.strip()
            if not title:
                await message.answer("❌ Название категории не может быть пустым. Попробуйте еще раз:")
                return
            
            await state.update_data(category_title=title)
            await state.set_state(AdminStates.WAITING_CATEGORY_DESCRIPTION)
            
            await message.answer(
                "📝 <b>Описание категории</b>\n\n"
                "Введите описание категории (или отправьте '-' для пропуска):",
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Error processing category title: {e}")

    @router.message(AdminStates.WAITING_CATEGORY_DESCRIPTION)
    async def process_category_description(message: Message, state: FSMContext):
        """Обработка описания категории"""
        try:
            description = message.text.strip() if message.text.strip() != "-" else None
            await state.update_data(category_description=description)
            await state.set_state(AdminStates.WAITING_CATEGORY_EMOJI)
            
            await message.answer(
                "😊 <b>Эмодзи категории</b>\n\n"
                "Введите эмодзи для категории (или отправьте '-' для пропуска):",
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Error processing category description: {e}")

    @router.message(AdminStates.WAITING_CATEGORY_EMOJI)
    async def process_category_emoji(message: Message, state: FSMContext):
        """Обработка эмодзи категории"""
        try:
            emoji = message.text.strip() if message.text.strip() != "-" else None
            data = await state.get_data()
            
            category = await category_service.create_category(
                section_id=data['section_id'],
                title=data['category_title'],
                description=data.get('category_description'),
                emoji=emoji
            )
            
            await state.clear()
            
            await message.answer(
                f"✅ <b>Категория создана!</b>\n\n"
                f"🏷️ <b>Название:</b> {category.title}\n"
                f"📝 <b>Описание:</b> {category.description or 'Не указано'}\n"
                f"😊 <b>Эмодзи:</b> {category.emoji or 'Не указано'}\n\n"
                f"Категория успешно добавлена в раздел!",
                parse_mode="HTML"
            )
            
            # Возврат к управлению категориями
            await show_categories_management(message, state, config)
            
        except Exception as e:
            logger.error(f"Error processing category emoji: {e}")
            await message.answer("❌ Ошибка при создании категории. Попробуйте еще раз.")


async def show_content_management(message: Message, state: FSMContext):
    """Показ управления контентом"""
    try:
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        
        builder.button(
            text="➕ Добавить контент",
            callback_data="admin_add_content"
        )
        builder.button(
            text="📊 Статистика контента",
            callback_data="admin_content_stats"
        )
        builder.button(
            text="⬅️ Главное меню",
            callback_data="admin_main_menu"
        )
        
        builder.adjust(1)
        
        content_text = """
📝 <b>Управление контентом</b>

Здесь вы можете управлять контентом бота:

• Добавлять новый контент
• Редактировать существующий контент
• Просматривать статистику
• Управлять порядком отображения

Выберите действие из меню ниже 👇
        """
        
        await message.answer(
            content_text,
            reply_markup=builder.as_markup(),
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Error showing content management: {e}")
