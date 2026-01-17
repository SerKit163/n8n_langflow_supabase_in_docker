import { Category } from '../types';

/**
 * Строит плоский список категорий с иерархией для отображения в выпадающих списках
 * @param categories - массив всех категорий
 * @param sectionId - ID раздела для фильтрации (опционально)
 * @param excludeId - ID категории для исключения (например, при выборе родителя нельзя выбрать саму категорию)
 * @returns плоский массив категорий с информацией об уровне вложенности
 */
export interface CategoryTreeItem {
  category: Category;
  level: number;
  path: string; // Путь для отображения (например, "Родитель → Подкатегория")
}

export function buildCategoryTreeList(
  categories: Category[],
  sectionId?: number | null,
  excludeId?: number
): CategoryTreeItem[] {
  // Фильтруем категории по разделу и исключаем нужную категорию
  let filtered = categories.filter((cat) => {
    const catSectionId = (cat as any).section_id;
    const matchesSection = !sectionId || catSectionId === sectionId;
    const notExcluded = !excludeId || cat.id !== excludeId;
    return matchesSection && notExcluded;
  });

  // Строим дерево категорий
  const buildTree = (parentId: number | null | undefined, level: number = 0, path: string = ''): CategoryTreeItem[] => {
    const children = filtered.filter((cat) => {
      const catParentId = (cat as any).parent_id;
      if (parentId === null || parentId === undefined) {
        return !catParentId || catParentId === 0;
      }
      return catParentId === parentId;
    });

    const result: CategoryTreeItem[] = [];

    children.forEach((category) => {
      const categoryPath = path ? `${path} → ${category.title}` : category.title;
      result.push({
        category,
        level,
        path: categoryPath,
      });

      // Рекурсивно добавляем детей
      const subCategories = buildTree(category.id, level + 1, categoryPath);
      result.push(...subCategories);
    });

    return result;
  };

  // Сортируем по order_index перед построением дерева
  filtered = filtered.sort((a, b) => a.order_index - b.order_index);

  return buildTree(null, 0, '');
}

/**
 * Получает префикс для отображения уровня вложенности
 * @param level - уровень вложенности (0 - корневая категория)
 * @returns строка с отступом и символом связи
 */
export function getCategoryPrefix(level: number): string {
  if (level === 0) return '';
  return '  '.repeat(level) + '└─ ';
}

