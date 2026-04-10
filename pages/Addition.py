import streamlit as st
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import pandas as pd
from datetime import datetime

# Настройка подключения к Google Sheets
def connect_to_gsheet():
    scope = ['https://spreadsheets.google.com/feeds',
             'https://www.googleapis.com/auth/drive']

    creds = ServiceAccountCredentials.from_json_keyfile_dict(
        st.secrets["gcp_service_account"], scope
    )
    client = gspread.authorize(creds)
    return client


# Функция для загрузки данных из Google Sheets
@st.cache_data(ttl=60)
def load_data_from_gsheet():
    try:
        client = connect_to_gsheet()
        sheet = client.open("Посещаемость").sheet1

        # Получаем все записи
        records = sheet.get_all_records()
        df = pd.DataFrame(records)

        # Явно указываем типы столбцов
        if not df.empty:
            # Переименовываем столбцы (если нужно)
            if len(df.columns) > 4:
                df.columns = ['Дата', 'Взрослые', 'Дети', 'Комментарий', 'Время_добавления'][:len(df.columns)]

            # Приводим типы
            df['Взрослые'] = pd.to_numeric(df['Взрослые'], errors='coerce').fillna(0).astype(int)
            df['Дети'] = pd.to_numeric(df['Дети'], errors='coerce').fillna(0).astype(int)
            df['Комментарий'] = df['Комментарий'].fillna('').astype(str)

            # Заменяем пустые строки на '—'
            df['Комментарий'] = df['Комментарий'].replace('', '—')

        return df

    except Exception as e:
        st.error(f"Ошибка при загрузке данных: {e}")
        return pd.DataFrame()


# Форма для добавления данных
def add_attendance_form():
    st.subheader("📝 Добавить запись о посещении")

    with st.form("attendance_form"):
        col1, col2 = st.columns(2)

        with col1:
            date = st.date_input("📅 Дата", datetime.now())
            hall_people = st.number_input("👥 Количество взрослых",
                                          min_value=0,
                                          step=1,
                                          value=0)

        with col2:
            children = st.number_input("🧒 Количество детей",
                                       min_value=0,
                                       step=1,
                                       value=0)
            comment = st.text_input("💬 Комментарий",
                                    placeholder="Например: Пасхальное служение")

        submitted = st.form_submit_button("💾 Сохранить запись")

        if submitted:
            # Проверка: если и взрослые, и дети равны 0
            if hall_people == 0 and children == 0:
                st.warning("⚠️ Запись не сохранена! Хотя бы один человек должен присутствовать (взрослые или дети).")
            else:
                save_to_gsheet(date, hall_people, children, comment)
                st.success("✅ Запись успешно добавлена!")
                st.balloons()
                st.cache_data.clear()
                st.rerun()


def save_to_gsheet(date, hall_people, children, comment):
    try:
        client = connect_to_gsheet()
        sheet = client.open("Посещаемость").sheet1

        # Если комментарий пустой, сохраняем пустую строку
        comment = comment if comment else ""

        row = [str(date.strftime("%d.%m.%Y")), hall_people, children, comment,
               datetime.now().strftime("%d.%m.%Y %H:%M:%S")]
        sheet.append_row(row)

    except Exception as e:
        st.error(f"Ошибка при сохранении: {e}")

if __name__ == "__main__":

    # Основная страница
    st.title("⛪ Церковная статистика")

    # Форма для ввода
    add_attendance_form()

    st.markdown("---")

    # Показываем последние записи
    st.subheader("📊 Последние 10 добавленных записей")

    # Загружаем данные
    df = load_data_from_gsheet()

    if not df.empty:
        # Получаем последние 5 записей
        last_records = df.tail(10).iloc[::-1]

        # Показываем как таблицу
        st.dataframe(last_records, width='stretch')  # заменили use_container_width
    else:
        st.info("📭 Нет записей. Добавьте первую запись!")