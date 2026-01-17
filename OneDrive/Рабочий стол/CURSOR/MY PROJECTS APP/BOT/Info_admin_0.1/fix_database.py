# Исправления для вкладки базы данных
import re

print(" Добавление вкладки База данных в админку...")

# Читаем файл
with open("admin_panel_improved.html", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Добавляем кнопку "База данных" в навигацию
old_nav = """                    <button class="btn btn-secondary" onclick="showSettingsTab(\"system\")"> Система</button>
                </div>"""

new_nav = """                    <button class="btn btn-secondary" onclick="showSettingsTab(\"system\")"> Система</button>
                    <button class="btn btn-secondary" onclick="showSettingsTab(\"database\")"> База данных</button>
                </div>"""

content = content.replace(old_nav, new_nav)

# 2. Добавляем CSS стили для базы данных
database_css = """
        /* Стили для вкладки базы данных */
        .database-overview {
            background: white;
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        }

        .overview-stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }

        .stat-card {
            background: white;
            border: 1px solid #e0e0e0;
            border-radius: 12px;
            padding: 20px;
            text-align: center;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        }

        .stat-number {
            font-size: 2rem;
            font-weight: bold;
            color: #333;
            margin-bottom: 5px;
        }

        .stat-label {
            color: #666;
            font-size: 0.9rem;
        }

        .tables-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
        }

        .table-card {
            background: white;
            border: 1px solid #e0e0e0;
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
            cursor: pointer;
            transition: transform 0.2s ease;
        }

        .table-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
        }

        .table-header {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 15px;
        }

        .table-icon {
            font-size: 24px;
        }

        .table-name {
            font-weight: bold;
            color: #333;
        }

        .table-count {
            color: #666;
            font-size: 0.9rem;
        }

        .data-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }

        .data-table th,
        .data-table td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #e0e0e0;
        }

        .data-table th {
            background-color: #f8f9fa;
            font-weight: bold;
            color: #333;
        }

        .data-table tr:hover {
            background-color: #f8f9fa;
        }
"""

# Добавляем CSS перед закрывающим тегом </style>
content = content.replace("</style>", database_css + "\n</style>")

print(" CSS стили добавлены!")

# 3. Добавляем HTML для вкладки базы данных
database_html = """
                <!-- База данных -->
                <div class="settings-tab" id="settings-database" style="display: none;">
                    <div class="settings-section-header">
                        <h3> База данных</h3>
                        <p>Просмотр и анализ данных в базе данных</p>
                    </div>
                    
                    <div class="database-controls">
                        <button class="btn btn-primary" onclick="refreshDatabaseOverview()"> Обновить данные</button>
                    </div>
                    
                    <div class="database-overview">
                        <div class="overview-stats">
                            <div class="stat-card">
                                <div class="stat-number" id="totalRecords">0</div>
                                <div class="stat-label">Всего записей</div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-number" id="totalTables">0</div>
                                <div class="stat-label">Таблиц</div>
                            </div>
                        </div>
                        
                        <div class="tables-grid" id="tablesGrid">
                            <!-- Таблицы будут загружены динамически -->
                        </div>
                    </div>
                </div>
"""

# Добавляем HTML перед закрывающим тегом </div> для settings-section
content = content.replace("                </div>\n            </div>", database_html + "\n                </div>\n            </div>")

print(" HTML структура добавлена!")

# 4. Добавляем JavaScript функции для работы с базой данных
database_js = """
        // Функции для работы с базой данных
        async function refreshDatabaseOverview() {
            try {
                showMessage("Загрузка обзора базы данных...", "info");
                
                const response = await fetch(`${API_BASE}/database/overview`);
                const result = await response.json();
                
                if (result.success) {
                    displayDatabaseOverview(result.data);
                    showMessage("Обзор базы данных загружен", "success");
                } else {
                    showMessage("Ошибка загрузки обзора базы данных", "error");
                }
            } catch (error) {
                console.error("Ошибка загрузки обзора базы данных:", error);
                showMessage("Ошибка загрузки обзора базы данных: " + error.message, "error");
            }
        }

        function displayDatabaseOverview(data) {
            // Обновляем общую статистику
            document.getElementById("totalRecords").textContent = data.total_records || 0;
            document.getElementById("totalTables").textContent = data.tables ? data.tables.length : 0;
            
            // Отображаем таблицы
            const tablesGrid = document.getElementById("tablesGrid");
            tablesGrid.innerHTML = "";
            
            if (data.tables && data.tables.length > 0) {
                data.tables.forEach(table => {
                    const tableCard = document.createElement("div");
                    tableCard.className = "table-card";
                    tableCard.onclick = () => loadTableData(table.name);
                    
                    tableCard.innerHTML = `
                        <div class="table-header">
                            <div class="table-icon">${getTableIcon(table.name)}</div>
                            <div>
                                <div class="table-name">${getTableDisplayName(table.name)}</div>
                                <div class="table-count">${table.count} записей</div>
                            </div>
                        </div>
                    `;
                    
                    tablesGrid.appendChild(tableCard);
                });
            } else {
                tablesGrid.innerHTML = "<p>Таблицы не найдены</p>";
            }
        }

        function getTableIcon(tableName) {
            const icons = {
                "users": "",
                "sections": "",
                "categories": "",
                "contents": "",
                "favorites": "",
                "bot_settings": "",
                "admins": "",
                "editors": ""
            };
            return icons[tableName] || "";
        }

        function getTableDisplayName(tableName) {
            const names = {
                "users": "Пользователи",
                "sections": "Разделы",
                "categories": "Категории",
                "contents": "Посты",
                "favorites": "Избранное",
                "bot_settings": "Настройки бота",
                "admins": "Администраторы",
                "editors": "Редакторы"
            };
            return names[tableName] || tableName;
        }

        async function loadTableData(tableName) {
            try {
                showMessage(`Загрузка данных таблицы ${getTableDisplayName(tableName)}...`, "info");
                
                const response = await fetch(`${API_BASE}/database/table/${tableName}?limit=50`);
                const result = await response.json();
                
                if (result.success) {
                    displayTableData(result.data, tableName);
                    showMessage(`Данные таблицы ${getTableDisplayName(tableName)} загружены`, "success");
                } else {
                    showMessage("Ошибка загрузки данных таблицы", "error");
                }
            } catch (error) {
                console.error("Ошибка загрузки данных таблицы:", error);
                showMessage("Ошибка загрузки данных таблицы: " + error.message, "error");
            }
        }

        function displayTableData(data, tableName) {
            // Создаем модальное окно для отображения данных таблицы
            const modal = document.createElement("div");
            modal.className = "modal";
            modal.style.display = "block";
            
            modal.innerHTML = `
                <div class="modal-content" style="max-width: 90%; max-height: 80%; overflow: auto;">
                    <span class="close" onclick="this.parentElement.parentElement.remove()">&times;</span>
                    <h2>${getTableIcon(tableName)} ${getTableDisplayName(tableName)}</h2>
                    <p>Всего записей: ${data.total_count || 0}</p>
                    <table class="data-table">
                        <thead>
                            <tr>
                                ${data.columns ? data.columns.map(col => `<th>${getColumnDisplayName(col)}</th>`).join("") : ""}
                            </tr>
                        </thead>
                        <tbody>
                            ${data.rows ? data.rows.map(row => `
                                <tr>
                                    ${data.columns.map(col => `<td>${formatCellValue(row[col], col)}</td>`).join("")}
                                </tr>
                            `).join("") : ""}
                        </tbody>
                    </table>
                </div>
            `;
            
            document.body.appendChild(modal);
        }

        function getColumnDisplayName(columnName) {
            const names = {
                "id": "ID",
                "name": "Название",
                "description": "Описание",
                "is_active": "Активен",
                "created_at": "Создан",
                "updated_at": "Обновлен",
                "user_id": "ID пользователя",
                "content_id": "ID поста",
                "section_id": "ID раздела",
                "category_id": "ID категории",
                "telegram_id": "Telegram ID",
                "username": "Имя пользователя",
                "first_name": "Имя",
                "last_name": "Фамилия",
                "role": "Роль",
                "key": "Ключ",
                "value": "Значение"
            };
            return names[columnName] || columnName;
        }

        function formatCellValue(value, columnName) {
            if (value === null || value === undefined) return "-";
            
            if (columnName === "is_active") {
                return value ? " Да" : " Нет";
            }
            
            if (columnName.includes("_at") && value) {
                try {
                    return new Date(value).toLocaleString("ru-RU");
                } catch {
                    return value;
                }
            }
            
            if (typeof value === "string" && value.length > 50) {
                return value.substring(0, 50) + "...";
            }
            
            return value;
        }
"""

# Добавляем JavaScript перед закрывающим тегом </script>
content = content.replace("</script>", database_js + "\n</script>")

print(" JavaScript функции добавлены!")

# 5. Обновляем функцию loadSettingsTab для поддержки database
old_loadSettingsTab = """        async function loadSettingsTab(tabName) {
            try {
                switch(tabName) {
                    case "admins":
                        await loadAdmins();
                        break;
                    case "editors":
                        await loadEditors();
                        break;
                    case "bot":
                        await loadBotSettings();
                        break;
                    case "security":
                        // Загрузка настроек безопасности
                        break;
                    case "system":
                        // Загрузка системных настроек
                        break;
                }
            } catch (error) {
                console.error("Ошибка загрузки вкладки настроек:", error);
                showMessage("Ошибка загрузки настроек", "error");
            }
        }"""

new_loadSettingsTab = """        async function loadSettingsTab(tabName) {
            try {
                switch(tabName) {
                    case "admins":
                        await loadAdmins();
                        break;
                    case "editors":
                        await loadEditors();
                        break;
                    case "bot":
                        await loadBotSettings();
                        break;
                    case "security":
                        // Загрузка настроек безопасности
                        break;
                    case "system":
                        // Загрузка системных настроек
                        break;
                    case "database":
                        await refreshDatabaseOverview();
                        break;
                }
            } catch (error) {
                console.error("Ошибка загрузки вкладки настроек:", error);
                showMessage("Ошибка загрузки настроек", "error");
            }
        }"""

content = content.replace(old_loadSettingsTab, new_loadSettingsTab)

print(" Функция loadSettingsTab обновлена!")

# Записываем обновленный файл
with open("admin_panel_improved.html", "w", encoding="utf-8") as f:
    f.write(content)

print(" Вкладка База данных добавлена в админку!")
print(" Добавлено:")
print("  - Кнопка \" База данных\" в навигацию")
print("  - CSS стили для отображения данных")
print("  - HTML структура вкладки")
print("  - JavaScript функции для работы с БД")
print("  - Поддержка в loadSettingsTab")
print(" Перезапустите веб-админку для применения изменений")

