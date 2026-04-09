import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pages.Addition import load_data_from_gsheet

@st.cache_data
def load_data():
    df = load_data_from_gsheet()
    df.columns = ['date', 'hall_people', 'children', 'comment','time_of_addition']

    df.columns = [c.strip().lower() for c in df.columns]
    df['date'] = pd.to_datetime(df['date'], errors="coerce", format='%d.%m.%Y')
    df['hall_people'] = pd.to_numeric(df['hall_people'], errors='coerce')
    df['children'] = pd.to_numeric(df['children'], errors='coerce')
    df['year'] = df['date'].dt.year
    df['month'] = df['date'].dt.month_name()
    month_ru = {
        'January': 'Январь', 'February': 'Февраль', 'March': 'Март',
        'April': 'Апрель', 'May': 'Май', 'June': 'Июнь',
        'July': 'Июль', 'August': 'Август', 'September': 'Сентябрь',
        'October': 'Октябрь', 'November': 'Ноябрь', 'December': 'Декабрь'
    }

    df['month_ru'] = df['date'].dt.month_name().map(month_ru)
    df['day_of_week'] = df['date'].dt.day_name()
    df['dow_ru'] = df['day_of_week'].map({
        'Monday':'Пн', 'Tuesday':'Вт', 'Wednesday':'Ср',
        'Thursday':'Чт', 'Friday':'Пт', 'Saturday':'Сб', 'Sunday':'Вс'
    })
    return df

def prepare_data(df):
    # Способ 1: Замена нулей на среднее по каждому столбцу
    df[df['day_of_week'] == 'Sunday'].replace(0, np.nan)  # сначала заменяем 0 на NaN

    for year in df['year'].unique():
        mask = (df['year'] == year) & (df['day_of_week'] == 'Sunday')
        df[mask] = df[mask].fillna(round(df[mask].mean(numeric_only=True)))  # заполняем средними

    df['total'] = df['hall_people'].fillna(0) + df['children'].fillna(0)
    df_filled = df.sort_values(by='date')
    df_filled = df_filled.drop_duplicates(subset=['date', 'hall_people', 'children'])

    return df_filled

if __name__ == "__main__":

    st.set_page_config(page_title="Статистика Слово жизни Ростов-на-Дону", layout="wide")

    df = load_data()
    df = prepare_data(df)

    st.title("📊 Статистика Слово жизни Ростов-на-Дону")
    st.markdown("Интерактивная веб-дашборд")

    col1, col2 = st.columns(2)
    with col1:
        df_sunday = df[df['dow_ru'] == 'Вс']
        print(len(df), len(df_sunday))
        st.metric("Всего воскресных записей", len(df_sunday))
        st.metric("Среднее всех", f"{df_sunday['total'].mean():.0f}")
    with col2:
        st.metric("Среднее взрослых", f"{df_sunday['hall_people'].mean():.0f}")
        st.metric("Среднее детей", f"{df_sunday['children'].mean():.0f}")

    # Фильтры
    col_f1, col_f2, col_f3 = st.columns(3)
    year = col_f1.multiselect("Год", options=sorted(df['year'].dropna().unique()), default=sorted(df['year'].dropna().unique()))
    month = col_f1.multiselect("Месяц", options=sorted(df['month_ru'].dropna().unique()), default=sorted(df['month_ru'].dropna().unique()))
    dow = col_f2.multiselect("День недели", options=df['dow_ru'].unique(), default=['Вс'])

    df_f = df[df['year'].isin(year) & df['month_ru'].isin(month) & df['dow_ru'].isin(dow)]

    # Графики
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📊 Столбчатая диаграмма по годам", "📊 Столбчатая диаграмма по месяцам и годам", "📈 Линеные графики по дням", "📈 Линеные графики по месяцам", "📦 Ящик с усами", "🥧 Круговые диаграммы"])

    h, w = 500, 800
    with tab1:
        # Группировка по годам
        stats_by_year = df_f.groupby('year', as_index=False).agg({
            'total': 'mean',
            'children': 'mean'
        }).sort_values('year')

        stats_by_year['total'] = stats_by_year['total'].round(1)
        stats_by_year['children'] = stats_by_year['children'].round(1)

        # График
        fig = go.Figure()
        # Добавляем столбцы для total (посетители)
        fig.add_trace(go.Bar(
            x=stats_by_year['year'],
            y=stats_by_year['total'],
            name='Посетители',  # имя для легенды
            marker_color='skyblue'
        ))

        # Добавляем столбцы для children (дети)
        fig.add_trace(go.Bar(
            x=stats_by_year['year'],
            y=stats_by_year['children'],
            name='Дети',
            marker_color='salmon'
        ))

        # Переименуем для красоты
        fig.update_traces(name='Посетители', selector=dict(name='total'))
        fig.update_traces(name='Дети', selector=dict(name='children'))

        # Настройка внешнего вида
        fig.update_layout(
            xaxis_title='Год',
            yaxis_title='Среднее количество посетителей',
            height=h,
            width=w
        )

        st.plotly_chart(fig, width='stretch')

    with tab2:
        # Группируем данные по месяцам и годам, вычисляем среднее
        visitors_by_month = df_f.groupby(['year', 'month_ru']).agg({'total': 'mean'}).reset_index()

        # Задаем порядок месяцев (если нужно)
        month_order = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
                       'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']
        visitors_by_month['month_ru'] = pd.Categorical(visitors_by_month['month_ru'], categories=month_order, ordered=True)
        visitors_by_month = visitors_by_month.sort_values(['year', 'month_ru'])

        # Этот код должен показывать 4 столбца для каждого месяца (по одному на год)
        fig = go.Figure()

        for year in df['year'].dropna().unique():

            visitors_by_month_of_year = visitors_by_month[visitors_by_month['year'] == year].round(1)
            fig.add_trace(go.Bar(
                x=visitors_by_month_of_year['month_ru'],
                y=visitors_by_month_of_year['total'],
                name=str(year) # имя для легенды
            ))

        # Настройка внешнего вида
        fig.update_layout(
            xaxis_title='Месяц',
            yaxis_title='Среднее количество посетителей',
            legend_title='Год',
            xaxis={'categoryorder': 'array', 'categoryarray': month_order},  # порядок месяцев
            height=h,
            width=w
        )

        # Поворачиваем подписи на 45 градусов
        fig.update_xaxes(tickangle=45)

        # Добавляем сетку
        fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='lightgray')

        st.plotly_chart(fig, width='stretch')

    with tab3:
        df_f['date_without_year'] = pd.to_datetime(df_f['date'], format='%d.%m').apply(lambda x: x.replace(year=2000))

        fig = go.Figure()

        for year in df['year'].unique():


            df_of_year = df_f[df_f['year'] == year]
            fig.add_trace(go.Scatter(
                x=df_of_year['date_without_year'],
                y=df_of_year['total'],
                mode='lines',
                name=str(year) # имя для легенды
            ))
        # Настройка внешнего вида
        fig.update_layout(
            xaxis_title='День',
            yaxis_title='Количество посетителей',
            legend_title='Год',
            height=h,
            width=w
        )

        unique_months = df_f.drop_duplicates(subset='month')
        month_positions = unique_months['date_without_year'].values
        month_labels = unique_months['month_ru'].values

        # Поворачиваем подписи на 45 градусов
        fig.update_xaxes(tickangle=45, tickvals=month_positions, ticktext=month_labels)

        # Добавляем сетку
        fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='lightgray')

        st.plotly_chart(fig, width='stretch')

    with tab4:
        # Подготовка данных
        month_order = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
                       'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']

        # Группируем по годам и месяцам
        monthly_by_year = df_f.groupby(['year', 'month_ru']).agg({
            'total': 'mean'
        }).reset_index()

        monthly_by_year['total'] = monthly_by_year['total'].round(1)

        # Сортируем месяцы
        monthly_by_year['month_ru'] = pd.Categorical(monthly_by_year['month_ru'],
                                                  categories=month_order,
                                                  ordered=True)
        monthly_by_year = monthly_by_year.sort_values(['year', 'month_ru'])

        # График
        fig = px.line(monthly_by_year,
                      x='month_ru',
                      y='total',
                      color='year',
                      title='Динамика посещаемости по месяцам в разрезе годов',
                      labels={'month': 'Месяц', 'total': 'Среднее количество посетителей', 'year': 'Год'},
                      markers=True)  # добавляет точки на линии

        # Настройка осей
        fig.update_xaxes(categoryorder='array', categoryarray=month_order, tickangle=45)
        fig.update_layout(height=h, width=w)

        st.plotly_chart(fig, width='stretch')

    with tab5:
        # Создаем два подграфика
        fig = make_subplots(rows=1, cols=2,
                            subplot_titles=('Посетители', 'Дети'),
                            shared_yaxes=False)

        # Добавляем boxplot для посетителей
        fig.add_trace(
            go.Box(x=df_f['year'], y=df_f['total'], name='Посетители',
                   marker_color='skyblue', boxmean='sd'),  # показывает среднее и отклонение
            row=1, col=1
        )

        # Добавляем boxplot для детей
        fig.add_trace(
            go.Box(x=df_f['year'], y=df_f['children'], name='Дети',
                   marker_color='salmon', boxmean='sd'),
            row=1, col=2
        )

        fig.update_layout(title='📊 Распределение посещаемости по годам',
                          height=h, width=w,
                          showlegend=False)

        # Поворачиваем подписи на 45 градусов
        fig.update_xaxes(tickangle=45)

        # Добавляем сетку
        fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='lightgray')

        st.plotly_chart(fig, width='stretch')

    with tab6:
        from plotly.subplots import make_subplots
        import plotly.graph_objects as go

        # Подготовка данных (среднее по месяцам для каждого года)
        monthly_by_year = df_f.groupby(['year', 'month_ru']).agg({
            'total': 'mean'
        }).reset_index()

        # Задаем порядок месяцев
        month_order = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
                       'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь'][::-1]

        # Получаем все годы
        years = sorted(df_f['year'].unique())

        # Определяем расположение подграфиков (2x2 для 4 годов)
        if len(years) == 4:
            rows, cols = 2, 2
        elif len(years) <= 3:
            rows, cols = 1, len(years)
        else:
            rows, cols = (len(years) + 1) // 2, 2

        # Создаем подграфики
        fig = make_subplots(
            rows=rows, cols=cols,
            subplot_titles=[f'{year} год' for year in years],
            specs=[[{'type': 'pie'} for _ in range(cols)] for _ in range(rows)]
        )

        # Добавляем диаграмму для каждого года
        for i, year in enumerate(years):
            row = i // cols + 1
            col = i % cols + 1

            data_year = monthly_by_year[monthly_by_year['year'] == year].copy()
            data_year['month_ru'] = pd.Categorical(data_year['month_ru'],
                                                   categories=month_order,
                                                   ordered=True)
            data_year = data_year.sort_values('month_ru')

            fig.add_trace(
                go.Pie(
                    labels=data_year['month_ru'],
                    values=data_year['total'],
                    textinfo='percent',
                    textposition='inside',
                    showlegend=False,
                    marker=dict(line=dict(color='white', width=2)),
                    hole=0.3,
                    sort=False
                ),
                row=row, col=col
            )

        fig.update_layout(
            title='🥧 Распределение посещаемости по месяцам в разрезе годов',
            height=row*h,
            width=w,
            showlegend=False
        )

        st.plotly_chart(fig, width='stretch')
    # Сырые данные
    if st.checkbox("Показать сырые данные"):
        st.dataframe(df_f)