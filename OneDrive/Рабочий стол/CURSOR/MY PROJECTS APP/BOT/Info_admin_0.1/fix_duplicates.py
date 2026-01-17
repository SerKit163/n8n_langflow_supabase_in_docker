# Исправление дублирования вкладок базы данных
import re

print(" Исправление дублирования вкладок базы данных...")

with open("admin_panel_improved.html", "r", encoding="utf-8") as f:
    content = f.read()

# Удаляем все дублированные вкладки базы данных, оставляем только одну
database_tabs = re.findall(r"<!-- База данных -->.*?</div>\s*</div>", content, re.DOTALL)

if len(database_tabs) > 1:
    # Удаляем все вкладки базы данных
    content = re.sub(r"<!-- База данных -->.*?</div>\s*</div>", "", content, flags=re.DOTALL)
    
    # Добавляем одну правильную вкладку базы данных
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
    
    # Добавляем вкладку перед закрывающим тегом settings-section
    content = content.replace("                </div>\n            </div>", database_html + "\n                </div>\n            </div>")
    
    print(f" Удалено {len(database_tabs)} дублированных вкладок, добавлена одна правильная!")
else:
    print(" Дублирования не найдено!")

with open("admin_panel_improved.html", "w", encoding="utf-8") as f:
    f.write(content)

print(" Файл исправлен!")

