"""
Сервис для работы с приветственными сообщениями в боте
"""

import logging
from typing import Optional, Dict, Any, List
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from ..database.database import DatabaseService
from ..database.models import WelcomeMessage

logger = logging.getLogger(__name__)


class WelcomeService:
    """Сервис для работы с приветственными сообщениями"""
    
    def __init__(self, db_service: DatabaseService):
        self.db_service = db_service
    
    async def get_active_welcome_messages(self) -> List[WelcomeMessage]:
        """Получить все активные приветственные сообщения, отсортированные по order_index"""
        try:
            async with self.db_service.get_session() as session:
                from sqlalchemy import select
                
                query = select(WelcomeMessage).where(
                    WelcomeMessage.is_active == True
                ).order_by(WelcomeMessage.order_index.asc(), WelcomeMessage.id.asc())
                result = await session.execute(query)
                welcome_messages = list(result.scalars().all())
                
                if welcome_messages:
                    logger.info(f"Found {len(welcome_messages)} active welcome message(s)")
                    for msg in welcome_messages:
                        logger.info(f"  - {msg.title} (order: {msg.order_index})")
                else:
                    logger.info("No active welcome messages found")
                
                return welcome_messages
                
        except Exception as e:
            logger.error(f"Error getting active welcome messages: {e}")
            return []
    
    async def send_welcome_message(self, message: Message, first_name: str, main_keyboard=None) -> bool:
        """Отправить приветственные сообщения пользователю (может быть несколько активных)"""
        try:
            # Получаем все активные приветствия
            welcome_messages = await self.get_active_welcome_messages()
            
            if welcome_messages:
                # Отправляем все активные приветствия последовательно
                for i, welcome_msg in enumerate(welcome_messages):
                    # Для последнего сообщения отправляем основную клавиатуру меню
                    # Для остальных - только inline клавиатуру приветствия (если есть)
                    is_last = (i == len(welcome_messages) - 1)
                    await self._send_custom_welcome(
                        message, 
                        welcome_msg, 
                        first_name, 
                        main_keyboard if is_last else None
                    )
                    logger.info(f"Sent custom welcome message {i+1}/{len(welcome_messages)}: {welcome_msg.title}")
                    # Небольшая задержка между приветствиями для читаемости
                    if not is_last:
                        import asyncio
                        await asyncio.sleep(0.3)
                
                return True
            else:
                # Используем дефолтное приветствие
                await self._send_default_welcome(message, first_name, main_keyboard)
                logger.info("Sent default welcome message")
                return True
                
        except Exception as e:
            logger.error(f"Error sending welcome message: {e}")
            # В случае ошибки отправляем дефолтное приветствие
            await self._send_default_welcome(message, first_name, main_keyboard)
            return False
    
    async def _send_custom_welcome(self, message: Message, welcome_msg: WelcomeMessage, first_name: str, main_keyboard=None):
        """Отправить кастомное приветствие из админки"""
        try:
            # Формируем текст приветствия
            welcome_text = welcome_msg.text or ""
            
            # Получаем данные пользователя для подстановки тегов
            user_data = {
                'first_name': first_name,
                'last_name': getattr(message.from_user, 'last_name', '') or '',
                'username': getattr(message.from_user, 'username', '') or '',
                'full_name': f"{first_name} {getattr(message.from_user, 'last_name', '') or ''}".strip(),
                'mention': f"@{getattr(message.from_user, 'username', '')}" if getattr(message.from_user, 'username', '') else first_name
            }
            
            # НЕ добавляем контактную информацию в текст приветствия
            # Контактная информация будет показываться только при нажатии на кнопку
            # Это позволяет сохранить текст приветствия чистым и показывать контакты по запросу
            
            # Заменяем все теги пользователя
            if welcome_text:
                logger.info(f"Original welcome text: {welcome_text[:100]}...")
                logger.info(f"User data for replacement: {user_data}")
                welcome_text = self._replace_user_tags(welcome_text, user_data)
                logger.info(f"Replaced welcome text: {welcome_text[:100]}...")
            else:
                # Если текст пустой, используем дефолтный с именем
                welcome_text = f"🚀 <b>Добро пожаловать, {first_name}!</b>\n\nЯ - ваш персональный информационный помощник."
            
            # Создаем клавиатуру - объединяем основную и кнопку приветствия
            keyboard = main_keyboard  # Используем основную клавиатуру меню
            
            # Создаем клавиатуру для приветствия (если есть кнопки)
            welcome_keyboard = None
            has_button = welcome_msg.button_text and (welcome_msg.button_url or welcome_msg.button_callback)
            has_contact_button = getattr(welcome_msg, 'show_contact_button', False)
            
            if has_button or has_contact_button:
                welcome_keyboard = self._create_welcome_keyboard(welcome_msg)
            
            # Отправляем все медиафайлы по заданному порядку
            import asyncio
            media_sent = False
            
            # Создаем список медиафайлов с их порядком
            media_items = []
            
            if welcome_msg.photo_file_id:
                media_items.append({
                    'type': 'photo',
                    'file_id': welcome_msg.photo_file_id,
                    'order': getattr(welcome_msg, 'photo_order', 1),
                    'supports_caption': True
                })
            
            if welcome_msg.video_file_id:
                media_items.append({
                    'type': 'video',
                    'file_id': welcome_msg.video_file_id,
                    'order': getattr(welcome_msg, 'video_order', 2),
                    'supports_caption': True
                })
            
            if welcome_msg.document_file_id:
                media_items.append({
                    'type': 'document',
                    'file_id': welcome_msg.document_file_id,
                    'order': getattr(welcome_msg, 'document_order', 3),
                    'supports_caption': True
                })
            
            if welcome_msg.audio_file_id:
                media_items.append({
                    'type': 'audio',
                    'file_id': welcome_msg.audio_file_id,
                    'order': getattr(welcome_msg, 'audio_order', 4),
                    'supports_caption': True
                })
            
            if welcome_msg.voice_file_id:
                media_items.append({
                    'type': 'voice',
                    'file_id': welcome_msg.voice_file_id,
                    'order': getattr(welcome_msg, 'voice_order', 5),
                    'supports_caption': True
                })
            
            if welcome_msg.video_note_file_id:
                media_items.append({
                    'type': 'video_note',
                    'file_id': welcome_msg.video_note_file_id,
                    'order': getattr(welcome_msg, 'video_note_order', 6),
                    'supports_caption': False  # Видеосообщения не поддерживают caption
                })
            
            # Сортируем по порядку отображения
            media_items.sort(key=lambda x: x['order'])
            
            # Отправляем медиафайлы в правильном порядке
            for i, media_item in enumerate(media_items):
                media_type = media_item['type']
                file_id = media_item['file_id']
                supports_caption = media_item['supports_caption']
                
                # Определяем, нужно ли отправлять caption и reply_markup
                # Если есть main_keyboard (последнее приветствие) - используем его, иначе inline клавиатуру
                send_caption = welcome_text if (not media_sent and supports_caption) else None
                # Для последнего медиа отправляем reply клавиатуру меню (если есть), иначе inline клавиатуру приветствия
                is_last_media = (i == len(media_items) - 1)
                if is_last_media and main_keyboard:
                    send_reply_markup = main_keyboard
                elif not media_sent and supports_caption:
                    send_reply_markup = welcome_keyboard
                else:
                    send_reply_markup = None
                
                if media_type == 'photo':
                    await message.answer_photo(
                        photo=file_id,
                        caption=send_caption,
                        reply_markup=send_reply_markup,
                        parse_mode=welcome_msg.parse_mode or "HTML",
                        disable_web_page_preview=welcome_msg.disable_web_page_preview
                    )
                elif media_type == 'video':
                    await message.answer_video(
                        video=file_id,
                        caption=send_caption,
                        reply_markup=send_reply_markup,
                        parse_mode=welcome_msg.parse_mode or "HTML",
                        disable_web_page_preview=welcome_msg.disable_web_page_preview
                    )
                elif media_type == 'document':
                    await message.answer_document(
                        document=file_id,
                        caption=send_caption,
                        reply_markup=send_reply_markup,
                        parse_mode=welcome_msg.parse_mode or "HTML",
                        disable_web_page_preview=welcome_msg.disable_web_page_preview
                    )
                elif media_type == 'audio':
                    await message.answer_audio(
                        audio=file_id,
                        caption=send_caption,
                        reply_markup=send_reply_markup,
                        parse_mode=welcome_msg.parse_mode or "HTML",
                        disable_web_page_preview=welcome_msg.disable_web_page_preview
                    )
                elif media_type == 'voice':
                    await message.answer_voice(
                        voice=file_id,
                        caption=send_caption,
                        reply_markup=send_reply_markup,
                        parse_mode=welcome_msg.parse_mode or "HTML",
                        disable_web_page_preview=welcome_msg.disable_web_page_preview
                    )
                elif media_type == 'video_note':
                    await message.answer_video_note(
                        video_note=file_id,
                        reply_markup=send_reply_markup
                    )
                    # Для видеосообщений текст отправляем отдельно, если это первый медиафайл
                    if not media_sent and welcome_text:
                        # Для последнего медиа используем reply клавиатуру меню, иначе inline
                        text_reply_markup = main_keyboard if (is_last_media and main_keyboard) else welcome_keyboard
                        await message.answer(
                            welcome_text,
                            reply_markup=text_reply_markup,
                            parse_mode=welcome_msg.parse_mode or "HTML",
                            disable_web_page_preview=welcome_msg.disable_web_page_preview
                        )
                
                media_sent = True
                await asyncio.sleep(0.5)  # Небольшая задержка между сообщениями
            
            # Если нет медиафайлов, отправляем только текст
            if not media_sent and welcome_text:
                # Объединяем inline клавиатуру приветствия с reply клавиатурой меню (если есть)
                # Для последнего сообщения используем reply клавиатуру меню
                final_reply_markup = main_keyboard if main_keyboard else welcome_keyboard
                await message.answer(
                    welcome_text,
                    reply_markup=final_reply_markup,
                    parse_mode=welcome_msg.parse_mode or "HTML",
                    disable_web_page_preview=welcome_msg.disable_web_page_preview
                )
            elif main_keyboard and media_sent:
                # Если были медиафайлы и есть основная клавиатура, отправляем её отдельным сообщением
                await message.answer(
                    "Выберите раздел из меню ниже 👇",
                    reply_markup=main_keyboard
                )
            
            # Основную клавиатуру меню отправляем только если это последнее приветствие
            # Это обрабатывается в send_welcome_message
                
        except Exception as e:
            logger.error(f"Error sending custom welcome: {e}")
            # В случае ошибки отправляем дефолтное приветствие
            await self._send_default_welcome(message, first_name, main_keyboard)
    
    async def _send_default_welcome(self, message: Message, first_name: str, main_keyboard=None):
        """Отправить дефолтное приветствие"""
        welcome_text = f"""
🚀 <b>Добро пожаловать, {first_name}!</b>

Я - ваш персональный информационный помощник. 
Здесь вы найдете всю необходимую информацию, 
организованную по удобным разделам.

Выберите интересующий вас раздел из меню ниже 👇
        """
        
        await message.answer(
            welcome_text,
            reply_markup=main_keyboard,
            parse_mode="HTML"
        )
    
    def _create_welcome_keyboard(self, welcome_msg: WelcomeMessage) -> Optional[InlineKeyboardMarkup]:
        """Создать клавиатуру для приветствия"""
        buttons = []
        
        # Кнопка действия (если есть)
        if welcome_msg.button_text and (welcome_msg.button_url or welcome_msg.button_callback):
            if welcome_msg.button_url:
                # Валидация и исправление URL
                url = welcome_msg.button_url.strip()
                
                # Исправляем частые опечатки
                if url.startswith('hhtps://'):
                    url = url.replace('hhtps://', 'https://')
                elif url.startswith('htps://'):
                    url = url.replace('htps://', 'https://')
                elif url.startswith('http://'):
                    pass  # OK
                elif url.startswith('https://'):
                    pass  # OK
                else:
                    # Автоматически добавляем https:// если протокол отсутствует
                    url = f"https://{url}"
                
                buttons.append([InlineKeyboardButton(text=welcome_msg.button_text, url=url)])
            elif welcome_msg.button_callback:
                buttons.append([InlineKeyboardButton(text=welcome_msg.button_text, callback_data=welcome_msg.button_callback)])
        
        # Кнопка "Связаться" (если включена) - точно так же как в контенте
        if getattr(welcome_msg, 'show_contact_button', False):
            contact_text = getattr(welcome_msg, 'contact_button_text', None) or "📞 Связаться с нами"
            contact_type = getattr(welcome_msg, 'contact_type', None)
            
            if contact_type == 'request':
                # Кнопка для заявки
                buttons.append([InlineKeyboardButton(
                    text=contact_text,
                    callback_data=f"welcome_contact_request:{welcome_msg.id}"
                )])
            elif contact_type == 'info':
                # Кнопка для информации
                buttons.append([InlineKeyboardButton(
                    text=contact_text,
                    callback_data=f"welcome_contact_info:{welcome_msg.id}"
                )])
            else:
                # Обычная кнопка связи (если contact_type не указан)
                buttons.append([InlineKeyboardButton(
                    text=contact_text,
                    callback_data=f"welcome_contact_info:{welcome_msg.id}"
                )])
        
        if not buttons:
            logger.debug("No buttons to create for welcome message")
            return None
        
        if not buttons:
            return None
        
        return InlineKeyboardMarkup(inline_keyboard=buttons)
    
    def _replace_user_tags(self, text: str, user_data: dict) -> str:
        """Заменить теги пользователя в тексте"""
        replacements = {
            '{first_name}': user_data['first_name'],
            '{last_name}': user_data['last_name'],
            '{username}': user_data['username'],
            '{full_name}': user_data['full_name'],
            '{mention}': user_data['mention'],
            '{@username}': f"@{user_data['username']}" if user_data['username'] else user_data['first_name'],
            '{#username}': f"#{user_data['username']}" if user_data['username'] else f"#{user_data['first_name']}"
        }
        
        for tag, value in replacements.items():
            text = text.replace(tag, value)
        
        return text
