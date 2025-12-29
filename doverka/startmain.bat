@echo off
echo Запуск бота доверенностей...
echo.

REM Активация виртуального окружения (.venv)
REM Явно указываем .bat файл, чтобы исправить ошибку синтаксиса CMD
if exist ".venv\Scripts\activate.bat" (
    echo Активация виртуального окружения...
    call .venv\Scripts\activate.bat
) else (
    echo Файл .venv\Scripts\activate.bat не найден!
    echo Убедитесь, что окружение .venv создано.
    pause
    exit /b 1
)

REM Проверка зависимостей
echo Проверка зависимостей...
pip install -r requirements.txt

REM Запуск бота
echo Запуск бота...
python main.py

pause