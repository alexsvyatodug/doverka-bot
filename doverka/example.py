import os
import logging
import io
from datetime import datetime, timedelta
from telegram import Update, ReplyKeyboardRemove
from telegram.ext import (
    Application, CommandHandler, MessageHandler, filters, 
    ContextTypes, ConversationHandler
)
from dotenv import load_dotenv
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import Color, purple

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Состояния разговора
FIO, BIRTH_DATE, PASSPORT, ADDRESS, DATE = range(5) # Изменил BIRTH_YEAR на BIRTH_DATE

#
# --- ИСПРАВЛЕННАЯ ФУНКЦИЯ ---
#
def register_russian_fonts():
    """Регистрируем шрифты Times New Roman из папки fonts"""
    fonts_dir = "fonts"
    
    # Имена файлов из вашего скриншота
    reg_font_file = "times.ttf"
    bold_font_file = "timesbd.ttf"
    
    # Имена, под которыми мы их регистрируем в PDF
    reg_font_name = "Times-Regular"
    bold_font_name = "Times-Bold"

    reg_font_path = os.path.join(fonts_dir, reg_font_file)
    bold_font_path = os.path.join(fonts_dir, bold_font_file)

    try:
        # Проверяем, что ОБА файла существуют
        if os.path.exists(reg_font_path) and os.path.exists(bold_font_path):
            pdfmetrics.registerFont(TTFont(reg_font_name, reg_font_path))
            pdfmetrics.registerFont(TTFont(bold_font_name, bold_font_path))
            print(f"✅ Зарегистрированы шрифты: {reg_font_name} (обычный) и {bold_font_name} (жирный)")
            return reg_font_name, bold_font_name
        else:
            # Сообщаем, каких файлов не хватает
            if not os.path.exists(reg_font_path):
                print(f"❌ Не найден файл обычного шрифта: {reg_font_path}")
            if not os.path.exists(bold_font_path):
                print(f"❌ Не найден файл жирного шрифта: {bold_font_path}")
            print("❌ Используются стандарты.")
            return 'Helvetica', 'Helvetica-Bold'
            
    except Exception as e:
        print(f"❌ Ошибка регистрации шрифтов: {e}")
        return 'Helvetica', 'Helvetica-Bold'
#
# --- КОНЕЦ ИСПРАВЛЕНИЙ ---
#

def draw_rounded_rect(pdf, x, y, width, height, radius=5):
    """Рисует прямоугольник с закругленными углами"""
    pdf.roundRect(x, y, width, height, radius)


def generate_pdf(data):
    """Генерация PDF документа в точном соответствии с оригиналом"""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    
    ordinary_font, bold_font = register_russian_fonts()
    pdf.setTitle("Доверенность")
    
    # === 1. ВЕРХНЯЯ ПЕЧАТЬ (Герб) ===
    try:
        top_seal_path = os.path.join('img', 'top_seal.png') 
        top_seal_img = ImageReader(top_seal_path)
        top_seal_width, top_seal_height = 90, 90 
        x_top_seal = (A4[0] - top_seal_width) / 2
        y_top_seal = 740
        pdf.drawImage(top_seal_img, x_top_seal, y_top_seal, width=top_seal_width, height=top_seal_height, mask='auto')
    except Exception as e:
        print(f"Ошибка загрузки ВЕРХНЕЙ печати (img/top_seal.png): {e}")
        pdf.drawString(50, 780, "[ВЕРХНЯЯ ПЕЧАТЬ НЕ НАЙДЕНА]")

    y_position = 700
    
    # === 2. ЗАГОЛОВКИ ===
    pdf.setFont(bold_font, 16) # <-- ЖИРНЫЙ
    pdf.drawCentredString(A4[0] / 2, y_position, "ДОВЕРЕННОСТЬ")
    y_position -= 30
    
    pdf.setFont(bold_font, 12) # <-- ЖИРНЫЙ
    pdf.drawCentredString(A4[0] / 2, y_position, "Место составления: Портал Госуслуги")
    y_position -= 40
    
    pdf.setFont(ordinary_font, 10) # <-- ОБЫЧНЫЙ
    
    # === 3. ОСНОВНОЙ ТЕКСТ (ПРЕАМБУЛА) ===
    intro_lines = [
        f"Я, {data['fio']} (Доверитель), доверяю Тимофееву Артему Игоревичу",
        "(Поверенному) совершать от моего имени и в моих интересах следующие операции по корспондентскому",
        "счету:",
    ]
    for line in intro_lines:
        pdf.drawString(50, y_position, line)
        y_position -= 12
    
    y_position -= 8
    
    # === 4. СПИСОК ОПЕРАЦИЙ (с дефисами) ===
    operations = [
        "Выполнять все предусмотренные законом операции по счетам.",
        "Снимать со счетов и вносить на счета любые денежные суммы по своему усмотрению.",
        "Проводить переговоры, сдавать, получать, блокировать и активировать банковские карты.",
        "Подписывать дополнительные соглашения, проводить безналичные операции.",
        "Получать чековые книжки и информацию о выполнении банками и иными кредитными",
        "организациями моих поручений.",
        "Подавать от моего имени заявления (в том числе на выпуск дополнительных банковских карт и",
        "кредитных продуктов, на изменение основной валюты по банковской карте).",
        "Заполнять и подписывать платежные поручения и другие банковские документы, при",
        "необходимости с правом закрытия счетов.",
        "Подписывать документы за меня и совершать все действия, связанные с выполнением данного",
        "поручения.",
    ]
    
    for operation in operations:
        if y_position < 100:
            pdf.showPage()
            pdf.setFont(ordinary_font, 10)
            y_position = 750
            
        pdf.drawString(70, y_position, f"- {operation}")
        y_position -= 12
    
    # === 5. СРОК ДЕЙСТВИЯ ===
    validity_lines = [
        "",
        f"Доверенность выдана сроком на 12 месяцев (с {data['doc_date']} по {data['end_date']}) без права",
        "передоверия. Аннулировать доверенность можно только при замене корреспондентского счета",
        "специалистом Федеральной службы по финансовому мониторингу",
    ]
    for line in validity_lines:
        if y_position < 100:
            pdf.showPage()
            pdf.setFont(ordinary_font, 10)
            y_position = 750
        
        pdf.drawString(50, y_position, line)
        y_position -= 12
    
    y_position -= 15
    
    # === 6. ДАННЫЕ СТОРОН ===
    pdf.setFont(bold_font, 10) # <-- ЖИРНЫЙ
    pdf.drawString(50, y_position, "Доверитель:")
    pdf.drawString(300, y_position, "Поверенный:")
    y_position -= 15
    
    pdf.setFont(ordinary_font, 10) # <-- ОБЫЧНЫЙ
    trustee_lines = [
        f"{data['fio']}.",
        f"Дата рождения: {data['birth_date']}.",
        "Гражданство: Российская Федерация.",
        f"Паспортные данные: {data['passport']}.",
        f"Адрес регистрации: {data['address']}."
    ]
    
    attorney_lines = [
        "Тимофеев Артем Игоревич.",
        "Дата рождения: 08.12.1987.",
        "Гражданство: Российская Федерация.",
        "Паспортные данные: 6019820205.",
        "Адрес регистрации: Ростовская обл.,",
        "р-н. Аксайский, п.",
        "Верхнетемерницкий, ул. Венеры, д.",
        "6/7, кв. 39."
    ]

    # --- НАЧАЛО БЛОКА ИЗМЕНЕНИЙ (НОВЫЙ МАКЕТ) ---

    # 1. Рисуем данные Доверителя и Поверенного и сохраняем их Y-координаты
    
    y_start_columns = y_position
    y_after_trustee = y_start_columns - (len(trustee_lines) * 12)
    y_after_attorney = y_start_columns - (len(attorney_lines) * 12)

    for i in range(len(trustee_lines)):
        pdf.drawString(50, y_start_columns - (i * 12), trustee_lines[i])
        
    for i in range(len(attorney_lines)):
        pdf.drawString(300, y_start_columns - (i * 12), attorney_lines[i])

    
    # 2. НИЖНЯЯ ПЕЧАТЬ (СЛЕВА)
    # (Просьба: "опустилась до нижнего блока доверителя")
    seal_height = 110
    seal_width = 110
    seal_x = 50
    seal_bottom_y = y_after_trustee - 5 - seal_height # 5px отступ от текста Доверителя
    
    try:
        seal_path = os.path.join('img', 'seal.png')
        seal_img = ImageReader(seal_path)
        pdf.drawImage(seal_img, seal_x, seal_bottom_y, width=seal_width, height=seal_height, mask='auto')
    except Exception as e:
        print(f"Ошибка загрузки НИЖНЕЙ печати (img/seal.png): {e}")
        pdf.rect(seal_x, seal_bottom_y, seal_width, seal_height)
        pdf.drawCentredString(seal_x + 60, seal_bottom_y + 55, "[ПЕЧАТЬ]")

    
    # 3. БЛОК ЭП (СЛЕВА)
    # (Просьба: "под печатью")
    frame_height = 80 # Высота 80
    frame_x = 50 
    frame_y = seal_bottom_y - -8 - frame_height # 10px отступ от печати
    
    dark_blue_color = Color(0.1, 0.2, 0.4)
    pdf.setStrokeColor(dark_blue_color)
    pdf.setLineWidth(1)
    
    # 4. Рассчитываем ширину рамки
    pdf.setFont(ordinary_font, 8) # <-- ОБЫЧНЫЙ
    
    key_width = 30
    header_line_2 = "ЭЛЕКТРОННОЙ ПОДПИСЬЮ"
    # Для расчета ширины рамки используется BOLD_FONT
    header_width = pdf.stringWidth(header_line_2, bold_font, 8) 
    total_top_width = 50 + header_width 
    
    cert_string = "Сертификат: 2500ffs873hew0993fg877593lg88530000kjjg5570"
    cert_width = pdf.stringWidth(cert_string, ordinary_font, 8)
    kem_string = "Кем подтвержден: ГОСКЛЮЧ"
    kem_width = pdf.stringWidth(kem_string, ordinary_font, 8)
    total_bottom_width = 20 + max(cert_width, kem_width)
    
    frame_width = max(total_top_width, total_bottom_width)
    
    # Рисуем левую рамку
    draw_rounded_rect(pdf, frame_x, frame_y, frame_width, frame_height, radius=5)
    
    # 5. ВТОРАЯ ЭП (СПРАВА) - (img/seal2.png)
    # (Просьба: "на одном уровне" с левой рамкой)
    seal2_x = 300
    seal2_width = 220
    seal2_height = 105
    
    # Выравниваем НИЗ seal2 по НИЗУ левой рамки
    seal2_y = frame_y 
    
    try:
        seal2_path = os.path.join('img', 'seal2.png')
        seal2_img = ImageReader(seal2_path)
        pdf.drawImage(seal2_img, seal2_x, seal2_y, width=seal2_width, height=seal2_height, mask='auto')
    except Exception as e:
        print(f"Ошибка загрузки ВТОРОЙ ЭП (img/seal2.png): {e}")
        pdf.rect(seal2_x, seal2_y, seal2_width, seal2_height)
        pdf.drawCentredString(seal2_x + seal2_width / 2, seal2_y + seal2_height / 2, "[seal2.png]")

    # 6. ТЕКСТ И КЛЮЧ ВНУТРИ ЛЕВОЙ РАМКИ
    pdf.setFillColor(dark_blue_color)
    padding = 5
    line_height = 10
    
    # 6a. Рисуем key.png
    key_height = 30
    key_x = frame_x + padding
    key_y_top = frame_y + frame_height - padding
    key_y_bottom = key_y_top - key_height
    
    try:
        key_path = os.path.join('img', 'key.png')
        key_img = ImageReader(key_path)
        pdf.drawImage(key_img, key_x, key_y_bottom, width=key_width, height=key_height, mask='auto')
    except Exception as e:
        print(f"Ошибка загрузки КЛЮЧА (img/key.png): {e}")
        pdf.rect(key_x, key_y_bottom, key_width, key_height)

    # 6b. Заголовок ЭП
    header_x_start = key_x + key_width + 15
    key_center_y = key_y_bottom + (key_height / 2)
    header_y_start = key_center_y + (line_height / 2)
    
    # Используем BOLD_FONT для заголовка в рамке
    pdf.setFont(bold_font, 8)
    pdf.drawString(header_x_start, header_y_start, "ДОКУМЕНТ ПОДПИСАН")
    pdf.drawString(header_x_start, header_y_start - line_height, "ЭЛЕКТРОННОЙ ПОДПИСЬЮ")
    
    # 6c. Данные ЭП (4 строки)
    # Возвращаем обычный шрифт
    pdf.setFont(ordinary_font, 8) 
    text_x_start = frame_x + padding
    
    text_y_bottom_padding = 8
    y_line_4 = frame_y + text_y_bottom_padding
    y_line_3 = y_line_4 + line_height
    y_line_2 = y_line_3 + line_height
    y_line_1 = y_line_2 + line_height
    
    pdf.drawString(text_x_start, y_line_1, cert_string)
    pdf.drawString(text_x_start, y_line_2, f"Владелец: {data['fio']}")
    pdf.drawString(text_x_start, y_line_3, "Кем подтвержден: ГОСКЛЮЧ")
    pdf.drawString(text_x_start, y_line_4, "Действителен: от 23.08.2025 до 23.08.2026")
    
    # --- КОНЕЦ БЛОКА ИЗМЕНЕНИЙ ---
    
    pdf.save()
    buffer.seek(0)
    return buffer

#
# --- Логика Бота (без изменений) ---
#
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начало диалога"""
    await update.message.reply_text(
        "Добро пожаловать! Я помогу сформировать доверенность.\n\n"
        "Для начала введите ваше ФИО (например: Иванов Иван Иванович):"
    )
    return FIO

async def get_fio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получаем ФИО"""
    context.user_data['fio'] = update.message.text
    await update.message.reply_text(
        "Отлично! Теперь введите вашу дату рождения (в формате ДД.ММ.ГГГГ):"
    )
    return BIRTH_DATE # Переход на новый шаг

async def get_birth_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получаем дату рождения"""
    try:
        # Проверяем формат даты
        datetime.strptime(update.message.text, "%d.%m.%Y")
        context.user_data['birth_date'] = update.message.text
        await update.message.reply_text(
            "Теперь введите ваши паспортные данные (серия и номер, например: 1234 567890):"
        )
        return PASSPORT
    except ValueError:
        await update.message.reply_text(
            "❌ Неверный формат! Введите дату рождения в формате ДД.ММ.ГГГГ (например: 12.03.1985):"
        )
        return BIRTH_DATE # Остаемся на этом же шаге

async def get_passport(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получаем паспортные данные"""
    context.user_data['passport'] = update.message.text
    await update.message.reply_text(
        "Теперь введите ваш адрес регистрации (полный адрес):"
    )
    return ADDRESS

async def get_address(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получаем адрес"""
    context.user_data['address'] = update.message.text
    await update.message.reply_text(
        "И последнее - введите дату составления доверенности в формате ДД.ММ.ГГГГ (например: 13.10.2025):"
    )
    return DATE

async def get_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получаем дату и формируем документ"""
    try:
        date_str = update.message.text
        doc_date = datetime.strptime(date_str, "%d.%m.%Y")
        # Срок 12 месяцев (добавляем 1 год и отнимаем 1 день для корректности)
        end_date = (doc_date + timedelta(days=365))
        
        context.user_data['doc_date'] = doc_date.strftime("%d.%m.%Y")
        context.user_data['end_date'] = end_date.strftime("%d.%m.%Y") # + 1 год
        
        await update.message.reply_text("📄 Формирую доверенность...")
        pdf_buffer = generate_pdf(context.user_data)
        
        await update.message.reply_document(
            document=pdf_buffer,
            filename=f"доверенность_{context.user_data['fio'].split()[0]}.pdf",
            caption="✅ Ваша доверенность готова!"
        )
        
        return ConversationHandler.END
        
    except ValueError:
        await update.message.reply_text(
            "❌ Неверный формат даты! Пожалуйста, введите дату в формате ДД.ММ.ГГГГ (например: 13.10.2025):"
        )
        return DATE

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отмена диалога"""
    await update.message.reply_text(
        "Диалог отменен. Если нужно создать доверенность, начните заново командой /start",
        reply_markup=ReplyKeyboardRemove()
    )
    return ConversationHandler.END

async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Главное меню"""
    await update.message.reply_text(
        "Для создания доверенности введите команду /start\n"
        "Или просто напишите 'доверенность'"
    )

def main():
    """Основная функция"""
    TOKEN = os.getenv('BOT_TOKEN')
    if not TOKEN:
        print("❌ Ошибка: BOT_TOKEN не найден в переменных окружения")
        print("Убедитесь, что файл .env существует и содержит BOT_TOKEN=ваш_токен")
        return
    
    try:
        application = Application.builder().token(TOKEN).build()
        
        conv_handler = ConversationHandler(
            entry_points=[
                CommandHandler('start', start),
                # СТАЛО (Правильно):
                MessageHandler(filters.Regex('(?i)^(доверенность|document)$'), start)
            ],
            states={
                FIO: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_fio)],
                BIRTH_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_birth_date)], # Новый шаг
                PASSPORT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_passport)],
                ADDRESS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_address)],
                DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_date)],
            },
            fallbacks=[CommandHandler('cancel', cancel)]
        )
        
        application.add_handler(conv_handler)
        # Обработчик для любых других текстовых сообщений вне диалога
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, main_menu))
        
        print("✅ Бот запускается...")
        application.run_polling()
        
    except Exception as e:
        print(f"❌ Ошибка при запуске бота: {e}")

if __name__ == "__main__":
    main()