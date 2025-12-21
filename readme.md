## text-freq-analyzer

Сервис на FastAPI для построения облака слов и с частотным анализатором комментариев из файлов Excel

### Стек
- Python 3.11
- FastAPI, Jinja2, Uvicorn
- Dramatiq + Redis
- scikit-learn, pandas, pillow, stop-words, wordcloud
- Тесты: `unittest`, `fastapi.testclient`

### Установка и настройка
```bash
# Windows: py -m venv .venv
python3 -m venv .venv 

# Windows: .venv\Scripts\activate
source .venv/bin/activate 
pip install -r requirements.txt
```

### Запуск (3 терминала)
1) Поднять Redis  
```bash
# Windows: winget install Redis.Redis-OSS (или скачать с https://github.com/microsoftarchive/redis/releases)
brew install redis  

# Windows: redis-server.exe --port 6379
redis-server --port 6379  
```
2) Терминал с приложением  
```bash
export REDIS_URL=redis://localhost:6379/0
uvicorn app.main:app --reload
```
3) Терминал с Dramatiq worker  
```bash
export REDIS_URL=redis://localhost:6379/0
dramatiq app.tasks --processes 1
```

### Как пользоваться
Открыть http://127.0.0.1:8000 и загрузить Excel файл

### Тесты
- Все тесты из корня: `python -m unittest discover -s tests -p "test_*.py"`
- Отдельно API: `python -m unittest tests.test_app`
- Отдельно approval: `python -m unittest tests.test_approvals`
- Отдельно частотный анализ: `python -m unittest tests.test_analyzer`
