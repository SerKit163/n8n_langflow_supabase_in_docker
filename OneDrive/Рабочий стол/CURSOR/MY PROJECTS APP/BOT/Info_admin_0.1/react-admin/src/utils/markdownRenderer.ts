/**
 * Утилита для рендеринга Markdown и MarkdownV2 в HTML для предпросмотра
 */

/**
 * Рендерит Markdown текст в HTML
 */
export const renderMarkdown = (text: string): string => {
  if (!text) return '';
  
  let html = text;
  
  // Экранируем HTML теги для безопасности (кроме тех, что мы создадим)
  // Сначала защищаем уже существующие HTML теги
  const htmlTagRegex = /<[^>]+>/g;
  const htmlTags: string[] = [];
  html = html.replace(htmlTagRegex, (match) => {
    htmlTags.push(match);
    return `__HTML_TAG_${htmlTags.length - 1}__`;
  });
  
  // Экранируем специальные символы
  html = html
    .replace(/&(?!amp;|lt;|gt;|quot;|#)/g, '&amp;');
  
  // Код: `код` (обрабатываем первым, чтобы не форматировать внутри кода)
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
  
  // Жирный текст: **текст** (обрабатываем перед курсивом)
  html = html.replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
  
  // Жирный текст: __текст__ (обрабатываем перед курсивом)
  html = html.replace(/__([^_]+)__/g, '<b>$1</b>');
  
  // Зачеркнутый: ~~текст~~
  html = html.replace(/~~([^~]+)~~/g, '<s>$1</s>');
  
  // Курсив: *текст* (но не если это часть **текст**)
  html = html.replace(/(?<!\*)\*([^*\n]+?)\*(?!\*)/g, '<i>$1</i>');
  
  // Курсив: _текст_ (но не если это часть __текст__)
  html = html.replace(/(?<!_)_([^_\n]+?)_(?!_)/g, '<i>$1</i>');
  
  // Ссылки: [текст](url)
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  
  // Восстанавливаем HTML теги
  htmlTags.forEach((tag, index) => {
    html = html.replace(`__HTML_TAG_${index}__`, tag);
  });
  
  // Переносы строк
  html = html.replace(/\n/g, '<br />');
  
  return html;
};

/**
 * Рендерит MarkdownV2 текст в HTML
 */
export const renderMarkdownV2 = (text: string): string => {
  if (!text) return '';
  
  let html = text;
  
  // Экранируем HTML теги для безопасности
  const htmlTagRegex = /<[^>]+>/g;
  const htmlTags: string[] = [];
  html = html.replace(htmlTagRegex, (match) => {
    htmlTags.push(match);
    return `__HTML_TAG_${htmlTags.length - 1}__`;
  });
  
  // Экранируем специальные символы
  html = html
    .replace(/&(?!amp;|lt;|gt;|quot;|#)/g, '&amp;');
  
  // Код: `код` (обрабатываем первым)
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
  
  // Подчеркнутый: __текст__ (обрабатываем перед жирным и курсивом)
  html = html.replace(/__([^_]+)__/g, '<u>$1</u>');
  
  // Жирный текст: *текст*
  html = html.replace(/\*([^*]+)\*/g, '<b>$1</b>');
  
  // Курсив: _текст_ (но не если это часть __текст__)
  html = html.replace(/(?<!_)_([^_\n]+?)_(?!_)/g, '<i>$1</i>');
  
  // Зачеркнутый: ~текст~
  html = html.replace(/~([^~]+)~/g, '<s>$1</s>');
  
  // Ссылки: [текст](url)
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  
  // Восстанавливаем HTML теги
  htmlTags.forEach((tag, index) => {
    html = html.replace(`__HTML_TAG_${index}__`, tag);
  });
  
  // Переносы строк
  html = html.replace(/\n/g, '<br />');
  
  return html;
};

/**
 * Рендерит текст в зависимости от parse_mode
 */
export const renderTextPreview = (text: string, parseMode: string = 'HTML'): string => {
  if (!text) return '';
  
  switch (parseMode) {
    case 'HTML':
      return text; // HTML уже готов к использованию
    case 'Markdown':
      return renderMarkdown(text);
    case 'MarkdownV2':
      return renderMarkdownV2(text);
    default:
      return text;
  }
};

