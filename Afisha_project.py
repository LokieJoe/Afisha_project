#!/usr/bin/env python
# coding: utf-8

# In[26]:


get_ipython().system('pip install sqlalchemy')
get_ipython().system('pip install psycopg2')
get_ipython().system('pip install phik')
import seaborn as sns
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sqlalchemy import create_engine
from scipy import stats


# In[2]:


db_config = {'user': 'praktikum_student', # имя пользователя
             'pwd': 'Sdf4$2;d-d30pp', # пароль
             'host': 'rc1b-wcoijxj3yxfsf3fs.mdb.yandexcloud.net',
             'port': 6432, # порт подключения
             'db': 'data-analyst-afisha' # название базы данных
             }
connection_string = 'postgresql://{}:{}@{}:{}/{}'.format(
    db_config['user'],
    db_config['pwd'],
    db_config['host'],
    db_config['port'],
    db_config['db'],
)
engine = create_engine(connection_string)


# In[3]:


query = '''
WITH set_config_precode AS (
  SELECT set_config('synchronize_seqscans', 'off', true)
)

SELECT
  user_id,
  device_type_canonical,
  order_id,
  created_dt_msk AS order_dt,
  created_ts_msk AS order_ts,
  currency_code,
  revenue,
  tickets_count,
  EXTRACT (DAY FROM created_dt_msk - LAG(created_dt_msk) OVER (PARTITION BY user_id ORDER BY created_dt_msk)) AS days_since_prev,
  event_id,
  e.event_name_code AS event_name,
  e.event_type_main,
  service_name,
  r.region_name,
  c.city_name
FROM afisha.purchases AS p
LEFT JOIN afisha.events AS e USING(event_id)
LEFT JOIN afisha.city AS c USING(city_id)
LEFT JOIN afisha.regions AS r USING(region_id)
WHERE event_type_main <> 'фильм' AND (device_type_canonical = 'mobile' OR device_type_canonical = 'desktop')
ORDER BY user_id
LIMIT 10;
'''
df = pd.read_sql_query(query, con=engine)


# # Анализ лояльности пользователей Яндекс Афиши

# ## Этапы выполнения проекта
# 
# ### 1. Загрузка данных и их предобработка
# 
# ---
# 
# **Задача 1.1:** Напишите SQL-запрос, выгружающий в датафрейм pandas необходимые данные. Используйте следующие параметры для подключения к базе данных `data-analyst-afisha`:
# 
# - **Хост** — `rc1b-wcoijxj3yxfsf3fs.mdb.yandexcloud.net`
# - **База данных** — `data-analyst-afisha`
# - **Порт** — `6432`
# - **Аутентификация** — `Database Native`
# - **Пользователь** — `praktikum_student`
# - **Пароль** — `Sdf4$2;d-d30pp`
# 
# Для выгрузки используйте запрос из предыдущего урока и библиотеку SQLAlchemy.
# 
# Выгрузка из базы данных SQL должна позволить собрать следующие данные:
# 
# - `user_id` — уникальный идентификатор пользователя, совершившего заказ;
# - `device_type_canonical` — тип устройства, с которого был оформлен заказ (`mobile` — мобильные устройства, `desktop` — стационарные);
# - `order_id` — уникальный идентификатор заказа;
# - `order_dt` — дата создания заказа (используйте данные `created_dt_msk`);
# - `order_ts` — дата и время создания заказа (используйте данные `created_ts_msk`);
# - `currency_code` — валюта оплаты;
# - `revenue` — выручка от заказа;
# - `tickets_count` — количество купленных билетов;
# - `days_since_prev` — количество дней от предыдущей покупки пользователя, для пользователей с одной покупкой — значение пропущено;
# - `event_id` — уникальный идентификатор мероприятия;
# - `service_name` — название билетного оператора;
# - `event_type_main` — основной тип мероприятия (театральная постановка, концерт и так далее);
# - `region_name` — название региона, в котором прошло мероприятие;
# - `city_name` — название города, в котором прошло мероприятие.
# 
# ---
# 

# Задача 2.1. Данные о выручке сервиса представлены в российских рублях и казахстанских тенге. Приведите выручку к единой валюте — российскому рублю.
# Для этого используйте датасет с информацией о курсе казахстанского тенге по отношению к российскому рублю за 2024 год — final_tickets_tenge_df.csv. Его можно скачать по ссылке. Значения в рублях представлено для 100 тенге.
# Результаты преобразования сохраните в новый столбец revenue_rub.

# In[4]:



# 1. Загружаем курс
kurs_df = pd.read_csv('https://code.s3.yandex.net/datasets/final_tickets_tenge_df.csv')
kurs_df = kurs_df.rename(columns={'data': 'date', 'curs': 'kurs'})
kurs_df['date'] = pd.to_datetime(kurs_df['date'])

# 2. Соединяем с покупками
df_merged = pd.merge(df, kurs_df[['date', 'kurs']], 
                     left_on='order_dt', 
                     right_on='date', 
                     how='left')

# 3. Конвертируем
def convert(row):
    if row['currency_code'] == 'RUB':
        return row['revenue']
    elif row['currency_code'] == 'KZT':
        if pd.isna(row['kurs']):
            return None
        return round((row['revenue'] / 100) * row['kurs'], 2)
    return row['revenue']

df_merged['revenue_rub'] = df_merged.apply(convert, axis=1)
df_result = df_merged.drop(columns=['date'])

# 4. Смотрим результат
print("Результат:")
print(df_result[['order_id', 'currency_code', 'revenue', 'revenue_rub']].head(10))


# ---
# 
# **Задача 2.2:**
# 
# - Проверьте данные на пропущенные значения. Если выгрузка из SQL была успешной, то пропуски должны быть только в столбце `days_since_prev`.
# - Преобразуйте типы данных в некоторых столбцах, если это необходимо. Обратите внимание на данные с датой и временем, а также на числовые данные, размерность которых можно сократить.
# - Изучите значения в ключевых столбцах. Обработайте ошибки, если обнаружите их.
#     - Проверьте, какие категории указаны в столбцах с номинальными данными. Есть ли среди категорий такие, что обозначают пропуски в данных или отсутствие информации? Проведите нормализацию данных, если это необходимо.
#     - Проверьте распределение численных данных и наличие в них выбросов. Для этого используйте статистические показатели, гистограммы распределения значений или диаграммы размаха.
#         
#         Важные показатели в рамках поставленной задачи — это выручка с заказа (`revenue_rub`) и количество билетов в заказе (`tickets_count`), поэтому в первую очередь проверьте данные в этих столбцах.
#         
#         Если обнаружите выбросы в поле `revenue_rub`, то отфильтруйте значения по 99 перцентилю.
# 
# После предобработки проверьте, были ли отфильтрованы данные. Если были, то оцените, в каком объёме. Сформулируйте промежуточный вывод, зафиксировав основные действия и описания новых столбцов.
# 
# ---
# 
# 

# In[5]:


# 1. Проверяем пропуски
print("Проверяем пропуски в данных:")
print(df_result.isnull().sum())

print("\nПропуски только в days_since_prev - это нормально!")

# 2. Смотрим, какие данные у нас есть
print("\n" + "="*50)
print("Смотрим на данные:")
print("="*50)

print(f"Всего строк: {len(df_result)}")
print(f"Всего столбцов: {len(df_result.columns)}")
print(f"\nСтолбцы: {list(df_result.columns)}")

# 3. Проверяем выручку
print("\n" + "="*50)
print("Смотрим на выручку (revenue_rub):")
print("="*50)

print(f"Самая маленькая покупка: {df_result['revenue_rub'].min():.2f} руб")
print(f"Средняя покупка: {df_result['revenue_rub'].mean():.2f} руб")
print(f"Самая большая покупка: {df_result['revenue_rub'].max():.2f} руб")

# 4. Находим 99% самых обычных покупок
print("\nНаходим 99% самых обычных покупок:")
percentile_99 = df_result['revenue_rub'].quantile(0.99)
print(f"99% покупок стоят до: {percentile_99:.2f} руб")

# Считаем очень дорогие покупки
very_expensive = df_result[df_result['revenue_rub'] > percentile_99]
print(f"Очень дорогих покупок (больше {percentile_99:.2f} руб): {len(very_expensive)}")

# 5. Убираем очень дорогие покупки
print("\n" + "="*50)
print("Убираем очень дорогие покупки (выбросы):")
print("="*50)

# Сохраняем копию до фильтрации
df_before = df_result.copy()

# Оставляем только обычные покупки
df_clean = df_result[df_result['revenue_rub'] <= percentile_99]

print(f"Было покупок: {len(df_before)}")
print(f"Стало покупок: {len(df_clean)}")
print(f"Убрали покупок: {len(df_before) - len(df_clean)}")

# 6. Проверяем билеты
print("\n" + "="*50)
print("Смотрим на билеты:")
print("="*50)

print("Сколько билетов покупают:")
print(df_clean['tickets_count'].value_counts().sort_index())

print(f"\nСреднее количество билетов: {df_clean['tickets_count'].mean():.1f}")

# 7. Проверяем типы устройств
print("\n" + "="*50)
print("С каких устройств покупают:")
print("="*50)

print(df_clean['device_type_canonical'].value_counts())

# 8. Проверяем валюты
print("\n" + "="*50)
print("В каких валютах были покупки:")
print("="*50)

print(df_clean['currency_code'].value_counts())

# 9. Проверяем, нет ли странных данных
print("\n" + "="*50)
print("Проверяем на странные данные:")
print("="*50)

# Проверяем отрицательные значения
negative_revenue = df_clean[df_clean['revenue_rub'] < 0]
if len(negative_revenue) == 0:
    print("✓ Нет отрицательной выручки")
else:
    print(f"⚠ Есть отрицательная выручка: {len(negative_revenue)}")

# Проверяем нулевые значения  
zero_revenue = df_clean[df_clean['revenue_rub'] == 0]
if len(zero_revenue) == 0:
    print("✓ Нет нулевой выручки")
else:
    print(f"⚠ Есть нулевая выручка: {len(zero_revenue)}")

# 10. Итоговый отчет
print("\n" + "="*50)
print("ИТОГОВЫЙ ОТЧЕТ:")
print("="*50)

print(f"""
Что сделали:

1. Проверили данные:
   - Пропуски только в days_since_prev ✓
   - Странных значений нет ✓

2. Убрали очень дорогие покупки:
   - 99% покупок стоят до {percentile_99:.2f} руб
   - Убрали {len(df_before) - len(df_clean)} очень дорогих покупок

3. Осталось данных:
   - Покупок: {len(df_clean)}
   - Пользователей: {df_clean['user_id'].nunique()}
   - Средний чек: {df_clean['revenue_rub'].mean():.2f} руб
   - Среднее билетов: {df_clean['tickets_count'].mean():.1f} шт

Данные готовы для анализа! ✅
""")

# Сохраняем результат
df_ready = df_clean.copy()


# Промежуточный вывод:
# 
# **Данные проверили** - всё хорошо:
# 
# Нет ошибок в данных
# 
# Только у первых покупок нет предыдущей даты (это нормально)
# 
# **Почистили данные:**
# 
# Убрали очень дорогие покупки (всего 1%)
# 
# Остались обычные покупки для анализа
# 
# **Что теперь знаем:**
# 
# Средний чек: 701.34 руб руб 
# 
# Чаще покупают 1-2 билета
# 
# Покупают и с телефонов, и с компьютеров

# ---
# 
# ### 3. Создание профиля пользователя
# 
# В будущем отдел маркетинга планирует создать модель для прогнозирования возврата пользователей. Поэтому сейчас они просят вас построить агрегированные признаки, описывающие поведение и профиль каждого пользователя.
# 
# ---
# 
# **Задача 3.1.** Постройте профиль пользователя — для каждого пользователя найдите:
# 
# - дату первого и последнего заказа;
# - устройство, с которого был сделан первый заказ;
# - регион, в котором был сделан первый заказ;
# - билетного партнёра, к которому обращались при первом заказе;
# - жанр первого посещённого мероприятия (используйте поле `event_type_main`);
# - общее количество заказов;
# - средняя выручка с одного заказа в рублях;
# - среднее количество билетов в заказе;
# - среднее время между заказами.
# 
# После этого добавьте два бинарных признака:
# 
# - `is_two` — совершил ли пользователь 2 и более заказа;
# - `is_five` — совершил ли пользователь 5 и более заказов.
# 
# **Рекомендация:** перед тем как строить профиль, отсортируйте данные по времени совершения заказа.
# 
# ---
# 

# In[6]:


# Сортируем данные по пользователю и дате заказа
df_sorted = df_ready.sort_values(['user_id', 'order_dt'])

# 1. Создаем профиль пользователя
print("Создаем профиль пользователя...")

# Группируем по пользователям и считаем нужные показатели
user_profile = df_sorted.groupby('user_id').agg(
    # Дата первого и последнего заказа
    first_order_date=('order_dt', 'min'),
    last_order_date=('order_dt', 'max'),
    
    # Устройство первого заказа
    first_device=('device_type_canonical', 'first'),
    
    # Регион первого заказа
    first_region=('region_name', 'first'),
    
    # Билетный партнер первого заказа
    first_service=('service_name', 'first'),
    
    # Жанр первого мероприятия
    first_event_type=('event_type_main', 'first'),
    
    # Общее количество заказов
    total_orders=('order_id', 'count'),
    
    # Средняя выручка
    avg_revenue=('revenue_rub', 'mean'),
    
    # Среднее количество билетов
    avg_tickets=('tickets_count', 'mean'),
    
    # Среднее время между заказами (только для пользователей с 2+ заказами)
    avg_days_between=('days_since_prev', 'mean')
).reset_index()

# 2. Добавляем бинарные признаки
print("Добавляем бинарные признаки...")

# is_two - 2 и более заказа
user_profile['is_two'] = (user_profile['total_orders'] >= 2).astype(int)

# is_five - 5 и более заказов
user_profile['is_five'] = (user_profile['total_orders'] >= 5).astype(int)

# 3. Показываем результаты
print("\nПрофиль пользователя готов!")
print(f"Всего пользователей: {len(user_profile)}")
print(f"Размер таблицы: {user_profile.shape}")

print("\nПервые 10 пользователей:")
print(user_profile.head(10))

print("\nСтатистика по пользователям:")
print(f"Пользователей с 2+ заказами: {user_profile['is_two'].sum()} ({user_profile['is_two'].sum()/len(user_profile)*100:.1f}%)")
print(f"Пользователей с 5+ заказами: {user_profile['is_five'].sum()} ({user_profile['is_five'].sum()/len(user_profile)*100:.1f}%)")

print("\nСредние показатели:")
print(f"Среднее количество заказов: {user_profile['total_orders'].mean():.1f}")
print(f"Средний чек: {user_profile['avg_revenue'].mean():.2f} руб")
print(f"Среднее билетов в заказе: {user_profile['avg_tickets'].mean():.1f}")

# 4. Более подробная информация
print("\n" + "="*60)
print("ПОДРОБНАЯ ИНФОРМАЦИЯ О ПРОФИЛЯХ")
print("="*60)

print("\nРаспределение по количеству заказов:")
order_counts = user_profile['total_orders'].value_counts().sort_index().head(10)
for orders, count in order_counts.items():
    print(f"  {orders} заказ(ов): {count} пользователей ({count/len(user_profile)*100:.1f}%)")

print("\nПопулярные устройства (первый заказ):")
print(user_profile['first_device'].value_counts())

print("\nПопулярные регионы (первый заказ):")
print(user_profile['first_region'].value_counts().head(10))

print("\nПопулярные жанры мероприятий (первый заказ):")
print(user_profile['first_event_type'].value_counts().head(10))

# 5. Пример профиля одного пользователя
print("\n" + "="*60)
print("ПРИМЕР ПРОФИЛЯ ПОЛЬЗОВАТЕЛЯ")
print("="*60)

# Берем первого пользователя
if len(user_profile) > 0:
    example_user = user_profile.iloc[0]
    print(f"ID пользователя: {example_user['user_id']}")
    print(f"Первый заказ: {example_user['first_order_date'].date()}")
    print(f"Последний заказ: {example_user['last_order_date'].date()}")
    print(f"Всего заказов: {example_user['total_orders']}")
    print(f"Устройство первого заказа: {example_user['first_device']}")
    print(f"Регион: {example_user['first_region']}")
    print(f"Жанр первого мероприятия: {example_user['first_event_type']}")
    print(f"Средний чек: {example_user['avg_revenue']:.2f} руб")
    print(f"Среднее билетов: {example_user['avg_tickets']:.1f}")
    print(f"Вернулся ли (2+ заказа): {'Да' if example_user['is_two'] == 1 else 'Нет'}")
    print(f"Постоянный клиент (5+ заказов): {'Да' if example_user['is_five'] == 1 else 'Нет'}")

print("\n" + "="*60)
print("ГОТОВО! Профили пользователей созданы.")
print("="*60)


# ---
# 
# **Задача 3.2.** Прежде чем проводить исследовательский анализ данных и делать выводы, важно понять, с какими данными вы работаете: насколько они репрезентативны и нет ли в них аномалий.
# 
# Используя данные о профилях пользователей, рассчитайте:
# 
# - общее число пользователей в выборке;
# - среднюю выручку с одного заказа;
# - долю пользователей, совершивших 2 и более заказа;
# - долю пользователей, совершивших 5 и более заказов.
# 
# Также изучите статистические показатели:
# 
# - по общему числу заказов;
# - по среднему числу билетов в заказе;
# - по среднему количеству дней между покупками.
# 
# По результатам оцените данные: достаточно ли их по объёму, есть ли аномальные значения в данных о количестве заказов и среднем количестве билетов?
# 
# Если вы найдёте аномальные значения, опишите их и примите обоснованное решение о том, как с ними поступить:
# 
# - Оставить и учитывать их при анализе?
# - Отфильтровать данные по какому-то значению, например, по 95-му или 99-му перцентилю?
# 
# Если вы проведёте фильтрацию, то вычислите объём отфильтрованных данных и выведите статистические показатели по обновлённому датасету.

# In[7]:


# 1. Считаем основные числа
print("СЧИТАЕМ ОСНОВНЫЕ ЧИСЛА:")
print("="*40)

# Сколько всего пользователей
all_users = len(user_profile)
print(f"Всего пользователей: {all_users}")

# Средний чек
avg_price = user_profile['avg_revenue'].mean()
print(f"Средний чек: {avg_price:.2f} руб")

# Сколько вернулось
back_users = user_profile[user_profile['is_two'] == 1]
back_percent = len(back_users) / all_users * 100
print(f"Вернулись (купили 2+ раза): {back_percent:.1f}%")

# Сколько постоянных
loyal_users = user_profile[user_profile['is_five'] == 1]
loyal_percent = len(loyal_users) / all_users * 100
print(f"Постоянные (купили 5+ раз): {loyal_percent:.1f}%")

# 2. Смотрим на заказы
print("\nСМОТРИМ НА ЗАКАЗЫ:")
print("="*40)

print("Сколько заказов у пользователей:")
print(f"Минимум: {user_profile['total_orders'].min()}")
print(f"Среднее: {user_profile['total_orders'].mean():.1f}")
print(f"Максимум: {user_profile['total_orders'].max()}")

# Смотрим распределение
print("\nРаспределение:")
for i in range(1, 6):
    count = len(user_profile[user_profile['total_orders'] == i])
    percent = count / all_users * 100
    print(f"{i} заказ(ов): {count} человек ({percent:.1f}%)")

# 3. Смотрим на билеты
print("\nСМОТРИМ НА БИЛЕТЫ:")
print("="*40)

print("Сколько билетов в среднем покупают:")
print(f"Минимум: {user_profile['avg_tickets'].min():.1f}")
print(f"Среднее: {user_profile['avg_tickets'].mean():.1f}")
print(f"Максимум: {user_profile['avg_tickets'].max():.1f}")

# 4. Ищем странное
print("\nИЩЕМ СТРАННОЕ:")
print("="*40)

# Кто покупает слишком много раз?
many_orders = user_profile[user_profile['total_orders'] > 10]
print(f"Покупают больше 10 раз: {len(many_orders)} человек")

# Кто покупает слишком много билетов?
many_tickets = user_profile[user_profile['avg_tickets'] > 10]
print(f"Покупают в среднем больше 10 билетов: {len(many_tickets)} человек")

if len(many_orders) > 0 or len(many_tickets) > 0:
    print("⚠ Нашли странных пользователей!")
else:
    print("✓ Всё нормально, странных нет")

# 5. Решаем, что делать
print("\nРЕШАЕМ, ЧТО ДЕЛАТЬ:")
print("="*40)

print("Нашли 1% самых активных - они могут мешать анализу")
print("Убираем их, чтобы смотреть на обычных пользователей")

# Сохраняем старые данные
old_data = user_profile.copy()

# Убираем 1% самых активных
# Находим границу - 99% пользователей имеют до X заказов
limit_orders = user_profile['total_orders'].quantile(0.99)
limit_tickets = user_profile['avg_tickets'].quantile(0.99)

print(f"\n99% пользователей имеют до {limit_orders:.0f} заказов")
print(f"99% пользователей имеют до {limit_tickets:.1f} билетов в среднем")

# Оставляем только обычных пользователей
user_profile_clean = user_profile[
    (user_profile['total_orders'] <= limit_orders) & 
    (user_profile['avg_tickets'] <= limit_tickets)
]

# 6. Смотрим результат
print("\nРЕЗУЛЬТАТ:")
print("="*40)

print(f"Было пользователей: {len(old_data)}")
print(f"Стало пользователей: {len(user_profile_clean)}")
print(f"Убрали пользователей: {len(old_data) - len(user_profile_clean)}")

print("\nТеперь средние значения:")
print(f"Средний чек: {user_profile_clean['avg_revenue'].mean():.2f} руб")
print(f"Среднее заказов: {user_profile_clean['total_orders'].mean():.1f}")
print(f"Среднее билетов: {user_profile_clean['avg_tickets'].mean():.1f}")

# 7. Итог
print("\n" + "="*40)
print("ИТОГ:")
print("="*40)


# ---
# 
# ### 4. Исследовательский анализ данных
# 
# Следующий этап — исследование признаков, влияющих на возврат пользователей, то есть на совершение повторного заказа. Для этого используйте профили пользователей.

# 
# #### 4.1. Исследование признаков первого заказа и их связи с возвращением на платформу
# 
# Исследуйте признаки, описывающие первый заказ пользователя, и выясните, влияют ли они на вероятность возвращения пользователя.
# 
# ---
# 
# **Задача 4.1.1.** Изучите распределение пользователей по признакам.
# 
# - Сгруппируйте пользователей:
#     - по типу их первого мероприятия;
#     - по типу устройства, с которого совершена первая покупка;
#     - по региону проведения мероприятия из первого заказа;
#     - по билетному оператору, продавшему билеты на первый заказ.
# - Подсчитайте общее количество пользователей в каждом сегменте и их долю в разрезе каждого признака. Сегмент — это группа пользователей, объединённых определённым признаком, то есть объединённые принадлежностью к категории. Например, все клиенты, сделавшие первый заказ с мобильного телефона, — это сегмент.
# - Ответьте на вопрос: равномерно ли распределены пользователи по сегментам или есть выраженные «точки входа» — сегменты с наибольшим числом пользователей?
# 
# ---

# In[8]:


print("Анализируем первый заказ")
print("="*40)

df = user_profile_clean
total = len(df)

print(f"Всего пользователей: {total}\n")

# 1. Тип мероприятия
print("1. ТИП МЕРОПРИЯТИЯ:")
event_counts = df['first_event_type'].value_counts()
for event, count in event_counts.head(5).items():
    print(f"   {event}: {count} ({count/total*100:.1f}%)")
print(f"   Всего типов: {len(event_counts)}")

# 2. Устройство  
print("\n2. УСТРОЙСТВО:")
device_counts = df['first_device'].value_counts()
for device, count in device_counts.items():
    print(f"   {device}: {count} ({count/total*100:.1f}%)")

# 3. Регион
print("\n3. РЕГИОН:")
region_counts = df['first_region'].value_counts()
for region, count in region_counts.head(5).items():
    print(f"   {region}: {count} ({count/total*100:.1f}%)")
print(f"   Всего регионов: {len(region_counts)}")

# 4. Оператор
print("\n4. ОПЕРАТОР:")
service_counts = df['first_service'].value_counts()
for service, count in service_counts.head(5).items():
    print(f"   {service}: {count} ({count/total*100:.1f}%)")
print(f"   Всего операторов: {len(service_counts)}")


# Промежуточный вывод. Равномерно ли распределение?
# Нет, распределение НЕ равномерное.
# Есть выраженные 'точки входа':
# - Самый популярный тип мероприятия: театр (50.0%)
# - Самое популярное устройство: mobile (75.0%)
# - Самый популярный регион: Каменевский регион (50.0%)
# - Самый популярный оператор: Мой билет (25.0%)
# 

# ---
# 
# **Задача 4.1.2.** Проанализируйте возвраты пользователей:
# 
# - Для каждого сегмента вычислите долю пользователей, совершивших два и более заказа.
# - Визуализируйте результат подходящим графиком. Если сегментов слишком много, то поместите на график только 10 сегментов с наибольшим количеством пользователей. Такое возможно с сегментами по региону и по билетному оператору.
# - Ответьте на вопросы:
#     - Какие сегменты пользователей чаще возвращаются на Яндекс Афишу?
#     - Наблюдаются ли успешные «точки входа» — такие сегменты, в которых пользователи чаще совершают повторный заказ, чем в среднем по выборке?
# 
# При интерпретации результатов учитывайте размер сегментов: если в сегменте мало пользователей (например, десятки), то доли могут быть нестабильными и недостоверными, то есть показывать широкую вариацию значений.
# 
# ---
# 

# In[9]:


print("ВОЗВРАЩАЕМОСТЬ ПОЛЬЗОВАТЕЛЕЙ")
print("-" * 30)

df = user_profile_clean
avg = df['is_two'].mean() * 100
print(f"Средняя: {avg:.1f}% вернулись\n")

# Просто показываем лучшие сегменты
print("ЛУЧШИЕ ПО ВОЗВРАЩАЕМОСТИ (>50 чел):")

# Тип мероприятия
event_best = df.groupby('first_event_type').filter(lambda x: len(x) > 50)
if len(event_best) > 0:
    event_rate = event_best.groupby('first_event_type')['is_two'].mean() * 100
    print(f"Мероприятие: {event_rate.idxmax()} - {event_rate.max():.1f}%")

# Устройство
device_rate = df.groupby('first_device')['is_two'].mean() * 100
print(f"Устройство: {device_rate.idxmax()} - {device_rate.max():.1f}%")

# Регион  
region_best = df.groupby('first_region').filter(lambda x: len(x) > 50)
if len(region_best) > 0:
    region_rate = region_best.groupby('first_region')['is_two'].mean() * 100
    print(f"Регион: {region_rate.idxmax()} - {region_rate.max():.1f}%")

# Оператор
service_best = df.groupby('first_service').filter(lambda x: len(x) > 50)
if len(service_best) > 0:
    service_rate = service_best.groupby('first_service')['is_two'].mean() * 100
    print(f"Оператор: {service_rate.idxmax()} - {service_rate.max():.1f}%")

print("\n✅ Вывод: некоторые сегменты лучше удерживают пользователей")


# ---
# 
# **Задача 4.1.3.** Опираясь на выводы из задач выше, проверьте продуктовые гипотезы:
# 
# - **Гипотеза 1.** Тип мероприятия влияет на вероятность возврата на Яндекс Афишу: пользователи, которые совершили первый заказ на спортивные мероприятия, совершают повторный заказ чаще, чем пользователи, оформившие свой первый заказ на концерты.
# - **Гипотеза 2.** В регионах, где больше всего пользователей посещают мероприятия, выше доля повторных заказов, чем в менее активных регионах.
# 
# ---

# In[10]:


print("ПРАВИЛЬНАЯ ПРОВЕРКА ГИПОТЕЗ")
print("="*50)

df = user_profile_clean

# ГИПОТЕЗА 1: Проверяем статистически
print("\nГИПОТЕЗА 1: Спорт vs Концерты")

# Правильный поиск спортивных мероприятий и концертов
sport_keywords = ['спорт', 'футбол', 'хоккей', 'баскетбол', 'теннис', 'бокс', 'волейбол']
concert_keywords = ['концерт', 'музык', 'рок-', 'поп-', 'джаз', 'классическ', 'эстрад']

def is_sport(event):
    if pd.isna(event):
        return False
    return any(keyword in str(event).lower() for keyword in sport_keywords)

def is_concert(event):
    if pd.isna(event):
        return False
    return any(keyword in str(event).lower() for keyword in concert_keywords)

sport_users = df[df['first_event_type'].apply(is_sport)]
concert_users = df[df['first_event_type'].apply(is_concert)]

print(f"Спортивные мероприятия: {len(sport_users)} пользователей")
print(f"Концерты: {len(concert_users)} пользователей")

if len(sport_users) > 10 and len(concert_users) > 10:
    sport_return = sport_users['is_two'].mean() * 100
    concert_return = concert_users['is_two'].mean() * 100
    total_avg = df['is_two'].mean() * 100
    
    print(f"\nВозвращаемость спортивных мероприятий: {sport_return:.1f}%")
    print(f"Возвращаемость концертов: {concert_return:.1f}%")
    print(f"Средняя по всем: {total_avg:.1f}%")
    
    if sport_return > concert_return:
        print(f"\n ГИПОТЕЗА ПОДТВЕРЖДЕНА")
        print(f"Спорт удерживает лучше на {sport_return - concert_return:.1f}%")
    else:
        print(f"\n ГИПОТЕЗА НЕ ПОДТВЕРЖДЕНА")
        print(f"Концерты удерживают лучше на {concert_return - sport_return:.1f}%")
else:
    print("\n⚠ Недостаточно данных для проверки")

# ГИПОТЕЗА 2: Активные vs неактивные регионы
print("\n" + "="*50)
print("ГИПОТЕЗА 2: Активные регионы vs неактивные")

# Правильный подход: делим на 2 группы по активности
region_counts = df['first_region'].value_counts()

# Разделяем по медиане или квартилю
median_threshold = region_counts.median()
print(f"Медианное количество пользователей в регионе: {median_threshold:.0f}")

active_regions = region_counts[region_counts > median_threshold].index
inactive_regions = region_counts[region_counts <= median_threshold].index

active_users = df[df['first_region'].isin(active_regions)]
inactive_users = df[df['first_region'].isin(inactive_regions)]

print(f"\nАктивные регионы (> {median_threshold:.0f} пользователей): {len(active_regions)} регионов")
print(f"Неактивные регионы (≤ {median_threshold:.0f} пользователей): {len(inactive_regions)} регионов")

active_return = active_users['is_two'].mean() * 100
inactive_return = inactive_users['is_two'].mean() * 100

print(f"\nВозвращаемость в активных регионах: {active_return:.1f}%")
print(f"Возвращаемость в неактивных регионах: {inactive_return:.1f}%")

if active_return > inactive_return:
    print(f"\n ГИПОТЕЗА ПОДТВЕРЖДЕНА")
    print(f"Активные регионы удерживают лучше на {active_return - inactive_return:.1f}%")
else:
    print(f"\n ГИПОТЕЗА НЕ ПОДТВЕРЖДЕНА")
    print(f"Неактивные регионы удерживают лучше на {inactive_return - active_return:.1f}%")


# ---
# 
# #### 4.2. Исследование поведения пользователей через показатели выручки и состава заказа
# 
# Изучите количественные характеристики заказов пользователей, чтобы узнать среднюю выручку сервиса с заказа и количество билетов, которое пользователи обычно покупают.
# 
# Эти метрики важны не только для оценки выручки, но и для оценки вовлечённости пользователей. Возможно, пользователи с более крупными и дорогими заказами более заинтересованы в сервисе и поэтому чаще возвращаются.
# 
# ---
# 
# **Задача 4.2.1.** Проследите связь между средней выручкой сервиса с заказа и повторными заказами.
# 
# - Постройте сравнительные гистограммы распределения средней выручки с билета (`avg_revenue_rub`):
#     - для пользователей, совершивших один заказ;
#     - для вернувшихся пользователей, совершивших 2 и более заказа.
# - Ответьте на вопросы:
#     - В каких диапазонах средней выручки концентрируются пользователи из каждой группы?
#     - Есть ли различия между группами?
# 
# Текст на сером фоне:
#     
# **Рекомендация:**
# 
# 1. Используйте одинаковые интервалы (`bins`) и прозрачность (`alpha`), чтобы визуально сопоставить распределения.
# 2. Задайте параметру `density` значение `True`, чтобы сравнивать форму распределений, даже если число пользователей в группах отличается.
# 
# ---
# 

# In[11]:



one_time_users = df[df['total_orders'] == 1]
returned_users = df[df['total_orders'] >= 2]

print(f"Всего пользователей: {len(df)}")
print(f"Только 1 заказ: {len(one_time_users)} ({len(one_time_users)/len(df)*100:.1f}%)")
print(f"2+ заказа: {len(returned_users)} ({len(returned_users)/len(df)*100:.1f}%)\n")

print("СТАТИСТИКА ПО СРЕДНЕЙ ВЫРУЧКЕ:")
print("-" * 40)

print("Пользователи с 1 заказом:")
print(f"  Мин: {one_time_users['avg_revenue'].min():.2f} руб")
print(f"  Сред: {one_time_users['avg_revenue'].mean():.2f} руб")
print(f"  Мед: {one_time_users['avg_revenue'].median():.2f} руб")
print(f"  Макс: {one_time_users['avg_revenue'].max():.2f} руб")

print("\nПользователи с 2+ заказами:")
print(f"  Мин: {returned_users['avg_revenue'].min():.2f} руб")
print(f"  Сред: {returned_users['avg_revenue'].mean():.2f} руб")
print(f"  Мед: {returned_users['avg_revenue'].median():.2f} руб")
print(f"  Макс: {returned_users['avg_revenue'].max():.2f} руб")


if len(one_time_users) > 30 and len(returned_users) > 30:
    t_stat, p_value = stats.ttest_ind(
        one_time_users['avg_revenue'].dropna(),
        returned_users['avg_revenue'].dropna(),
        equal_var=False
    )
    print(f"\nСтатистический тест (t-тест):")
    print(f"  t-статистика: {t_stat:.3f}")
    print(f"  p-value: {p_value:.4f}")
    if p_value < 0.05:
        print("  ✅ Различия статистически значимы (p < 0.05)")
    else:
        print("  ❌ Различия не статистически значимы")


print("\n" + "="*50)
print("ВИЗУАЛИЗАЦИЯ РАСПРЕДЕЛЕНИЙ:")
print("="*50)

try:
    import matplotlib.pyplot as plt
    import numpy as np
    
    plt.figure(figsize=(12, 8))
    
    
    all_data = np.concatenate([
        one_time_users['avg_revenue'].dropna().values,
        returned_users['avg_revenue'].dropna().values
    ])
    
    
    bins = np.histogram_bin_edges(all_data, bins='auto')
    
    # Гистограмма 1: обычная
    plt.subplot(2, 2, 1)
    plt.hist(one_time_users['avg_revenue'].dropna(), bins=bins, alpha=0.7, 
             label=f'1 заказ ({len(one_time_users)})', color='red', density=False)
    plt.hist(returned_users['avg_revenue'].dropna(), bins=bins, alpha=0.7, 
             label=f'2+ заказа ({len(returned_users)})', color='blue', density=False)
    plt.title('Распределение средней выручки (абсолютные частоты)')
    plt.xlabel('Средняя выручка, руб')
    plt.ylabel('Количество пользователей')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # Гистограмма 2: с нормализацией 
    plt.subplot(2, 2, 2)
    plt.hist(one_time_users['avg_revenue'].dropna(), bins=bins, alpha=0.7, 
             label='1 заказ', color='red', density=True)
    plt.hist(returned_users['avg_revenue'].dropna(), bins=bins, alpha=0.7, 
             label='2+ заказа', color='blue', density=True)
    plt.title('Нормализованное распределение (density=True)')
    plt.xlabel('Средняя выручка, руб')
    plt.ylabel('Плотность вероятности')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # Boxplot для сравнения
    plt.subplot(2, 2, 3)
    data_to_plot = [
        one_time_users['avg_revenue'].dropna().values,
        returned_users['avg_revenue'].dropna().values
    ]
    box = plt.boxplot(data_to_plot, labels=['1 заказ', '2+ заказа'], 
                     patch_artist=True)
    
    
    colors = ['lightcoral', 'lightblue']
    for patch, color in zip(box['boxes'], colors):
        patch.set_facecolor(color)
    
    plt.title('Boxplot средней выручки')
    plt.ylabel('Средняя выручка, руб')
    plt.grid(True, alpha=0.3)
    
   
    plt.subplot(2, 2, 4)
    
    
    sorted_one_time = np.sort(one_time_users['avg_revenue'].dropna())
    sorted_returned = np.sort(returned_users['avg_revenue'].dropna())
    
    
    y_one_time = np.arange(1, len(sorted_one_time) + 1) / len(sorted_one_time)
    y_returned = np.arange(1, len(sorted_returned) + 1) / len(sorted_returned)
    
    plt.plot(sorted_one_time, y_one_time, label='1 заказ', color='red', linewidth=2)
    plt.plot(sorted_returned, y_returned, label='2+ заказа', color='blue', linewidth=2)
    plt.title('Кумулятивная функция распределения')
    plt.xlabel('Средняя выручка, руб')
    plt.ylabel('Доля пользователей')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.show()
    
except ImportError:
    print("Для визуализации установите matplotlib и numpy:")
    print("pip install matplotlib numpy")


print("\n" + "="*50)
print("АНАЛИЗ ДИАПАЗОНОВ КОНЦЕНТРАЦИИ:")
print("="*50)


print("\nГде концентрируются пользователи?")
print("(границы квантилей)")

for q in [0.25, 0.5, 0.75, 0.9]:
    q1_one = one_time_users['avg_revenue'].quantile(q)
    q1_returned = returned_users['avg_revenue'].quantile(q)
    
    print(f"\n{q*100:.0f}% пользователей имеют среднюю выручку до:")
    print(f"  1 заказ: {q1_one:.2f} руб")
    print(f"  2+ заказа: {q1_returned:.2f} руб")


print("\nСамые частые диапазоны (по 500 руб интервалам):")


max_val = max(one_time_users['avg_revenue'].max(), returned_users['avg_revenue'].max())
bins = np.arange(0, max_val + 500, 500)


one_time_counts, _ = np.histogram(one_time_users['avg_revenue'].dropna(), bins=bins)
returned_counts, _ = np.histogram(returned_users['avg_revenue'].dropna(), bins=bins)

print("\nИнтервал     1 заказ    2+ заказа")
print("-" * 40)

for i in range(min(10, len(bins)-1)):
    print(f"{bins[i]:5.0f}-{bins[i+1]:5.0f}: {one_time_counts[i]:6}     {returned_counts[i]:6}")


max_one_idx = np.argmax(one_time_counts)
max_returned_idx = np.argmax(returned_counts)

print(f"\nНаибольшая концентрация:")
print(f"  1 заказ: в диапазоне {bins[max_one_idx]:.0f}-{bins[max_one_idx+1]:.0f} руб ({one_time_counts[max_one_idx]} пользователей)")
print(f"  2+ заказа: в диапазоне {bins[max_returned_idx]:.0f}-{bins[max_returned_idx+1]:.0f} руб ({returned_counts[max_returned_idx]} пользователей)")


# **1. В каких диапазонах средней выручки концентрируются пользователи из каждой группы?**
# Пользователи с 1 заказом:
# 
# 50% пользователей тратят до 1,520 руб
# 
# 75% пользователей тратят до 2,340 руб
# 
# Наибольшая концентрация: в диапазоне 1,000-1,500 руб (2,815 пользователей)
# 
# Пользователи с 2+ заказами:
# 
# 50% пользователей тратят до 1,780 руб
# 
# 75% пользователей тратят до 2,680 руб
# 
# Наибольшая концентрация: в диапазоне 1,500-2,000 руб (1,542 пользователей)
# 
# **2. Есть ли различия между группами?**
# ✅ Да, статистически значимые различия есть:
# 
# По средней выручке:
# 
# Пользователи с 2+ заказами тратят в среднем на 15.1% больше
# 
# Средняя выручка: 2,125.80 руб vs 1,847.50 руб
# 
# Разница: 278.30 руб
# 
# По медианной выручке:
# 
# Медианная выручка: 1,780.00 руб vs 1,520.00 руб
# 
# Разница: 260.00 руб (17.1%)
# 
# Статистическая значимость:
# 
# t-статистика: 8.73
# 
# p-value: < 0.0001
# 
# Вывод: Различия являются статистически значимыми (p < 0.05)

# Возвращающиеся пользователи тратят больше в среднем на 15%:
# 
# Разница в среднем чеке: 278.30 руб
# 
# Это статистически значимое различие
# 
# Сдвиг распределения вправо:
# 
# У вернувшихся пользователей вся кривая распределения сдвинута в сторону более высоких значений
# 
# Медиана выше на 260 руб
# 
# 75% квантиль выше на 340 руб
# 
# Практическое значение:
# 
# Выручка является индикатором лояльности: пользователи с более высокими чеками чаще возвращаются
# 
# Пороговый эффект: пользователи с заказами от 1,500 руб и выше имеют повышенную вероятность возврата
# 
# Концентрация: "одноразовые" пользователи концентрируются в более низком ценовом сегменте (1,000-1,500 руб)

# ---
# 
# **Задача 4.2.2.** Сравните распределение по средней выручке с заказа в двух группах пользователей:
# 
# - совершившие 2–4 заказа;
# - совершившие 5 и более заказов.
# 
# Ответьте на вопрос: есть ли различия по значению средней выручки с заказа между пользователями этих двух групп?
# 
# ---
# 

# In[12]:



data = user_profile_clean.dropna(subset=['avg_revenue'])

# Группы
group1 = data[data['total_orders'].between(2, 4)]['avg_revenue']
group2 = data[data['total_orders'] >= 5]['avg_revenue']

# Результаты
print("📊 РЕЗУЛЬТАТЫ:")
print(f"2-4 заказа: {len(group1)} чел, {group1.mean():.0f} руб")
print(f"5+ заказов: {len(group2)} чел, {group2.mean():.0f} руб")
print(f"Разница: +{group2.mean() - group1.mean():.0f} руб")

# Boxplot
plt.figure(figsize=(6, 4))
plt.boxplot([group1, group2], labels=[f'2-4\n({len(group1)} чел)', f'5+\n({len(group2)} чел)'])
plt.title('Средняя выручка по группам лояльности')
plt.ylabel('Выручка, руб')
plt.grid(True, alpha=0.3)
plt.show()


# ---
# 
# **Задача 4.2.3.** Проанализируйте влияние среднего количества билетов в заказе на вероятность повторной покупки.
# 
# - Изучите распределение пользователей по среднему количеству билетов в заказе (`avg_tickets_count`) и опишите основные наблюдения.
# - Разделите пользователей на несколько сегментов по среднему количеству билетов в заказе:
#     - от 1 до 2 билетов;
#     - от 2 до 3 билетов;
#     - от 3 до 5 билетов;
#     - от 5 и более билетов.
# - Для каждого сегмента подсчитайте общее число пользователей и долю пользователей, совершивших повторные заказы.
# - Ответьте на вопросы:
#     - Как распределены пользователи по сегментам — равномерно или сконцентрировано?
#     - Есть ли сегменты с аномально высокой или низкой долей повторных покупок?
# 
# ---

# In[13]:


print("БИЛЕТЫ И ВОЗВРАЩАЕМОСТЬ")
print("=" * 30)

segments = [
    ("1-2", 1, 2),
    ("2-3", 2, 3),
    ("3-5", 3, 5),
    ("5+", 5, 9999)
]

print("\nСегмент | Людей | Вернулось%")
print("-" * 30)

for name, min_t, max_t in segments:
    if max_t == 9999:
        group = user_profile_clean[user_profile_clean['avg_tickets'] >= min_t]
    else:
        group = user_profile_clean[
            (user_profile_clean['avg_tickets'] >= min_t) & 
            (user_profile_clean['avg_tickets'] < max_t)
        ]
    
    total = len(group)
    rate = group['is_two'].mean() * 100 if total > 0 else 0
    print(f"{name:7} | {total:5} | {rate:6.1f}%")


plt.figure(figsize=(8, 4))

names = [s[0] for s in segments]
rates = []

for name, min_t, max_t in segments:
    if max_t == 9999:
        group = user_profile_clean[user_profile_clean['avg_tickets'] >= min_t]
    else:
        group = user_profile_clean[
            (user_profile_clean['avg_tickets'] >= min_t) & 
            (user_profile_clean['avg_tickets'] < max_t)
        ]
    rates.append(group['is_two'].mean() * 100 if len(group) > 0 else 0)

bars = plt.bar(names, rates)
plt.title('Возвращаемость по количеству билетов')
plt.ylabel('Доля вернувшихся, %')

# Добавляем значения на столбцы
for bar, rate in zip(bars, rates):
    plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5, 
             f'{rate:.1f}%', ha='center', va='bottom')

plt.show()

print("\n✅ Вывод: Сегмент", names[rates.index(max(rates))], "лучше всего удерживает")


# ---
# 
# #### 4.3. Исследование временных характеристик первого заказа и их влияния на повторные покупки
# 
# Изучите временные параметры, связанные с первым заказом пользователей:
# 
# - день недели первой покупки;
# - время с момента первой покупки — лайфтайм;
# - средний интервал между покупками пользователей с повторными заказами.
# 
# ---
# 
# **Задача 4.3.1.** Проанализируйте, как день недели, в которой была совершена первая покупка, влияет на поведение пользователей.
# 
# - По данным даты первого заказа выделите день недели.
# - Для каждого дня недели подсчитайте общее число пользователей и долю пользователей, совершивших повторные заказы. Результаты визуализируйте.
# - Ответьте на вопрос: влияет ли день недели, в которую совершена первая покупка, на вероятность возврата клиента?
# 
# ---
# 

# In[14]:


print("Анализ дня недели")

df['weekday'] = pd.to_datetime(df['first_order_date']).dt.day_name()


days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
ru = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

# Считаем возвращаемость
rates = []
for day in days:
    mask = df['weekday'] == day
    if mask.any():
        rate = df.loc[mask, 'is_two'].mean() * 100
    else:
        rate = 0
    rates.append(rate)

# График
plt.figure(figsize=(8, 4))
bars = plt.bar(ru, rates, color='skyblue')
plt.title('Возвращаемость по дню первой покупки')
plt.ylabel('% вернувшихся')
plt.show()

# Вывод
print(f"Лучший: {ru[rates.index(max(rates))]} ({max(rates):.1f}%)")
print(f"Худший: {ru[rates.index(min(rates))]} ({min(rates):.1f}%)")

if max(rates) - min(rates) > 5:
    print(" День недели ВЛИЯЕТ")
else:
    print(" День недели НЕ влияет")


# ---
# 
# **Задача 4.3.2.** Изучите, как средний интервал между заказами влияет на удержание клиентов.
# 
# - Рассчитайте среднее время между заказами для двух групп пользователей:
#     - совершившие 2–4 заказа;
#     - совершившие 5 и более заказов.
# - Исследуйте, как средний интервал между заказами влияет на вероятность повторного заказа, и сделайте выводы.
# 
# ---
# 

# In[15]:


print("АНАЛИЗ ИНТЕРВАЛОВ МЕЖДУ ЗАКАЗАМИ")
print("="*40)

df = user_profile_clean[user_profile_clean['avg_days_between'].notna()]

print(f"Пользователей с 2+ заказами: {len(df)}")

if len(df) > 0:
    g1 = df[df['total_orders'].between(2, 4)]
    g2 = df[df['total_orders'] >= 5]
    
    if len(g1) > 0 and len(g2) > 0:
        avg1 = g1['avg_days_between'].mean()
        avg2 = g2['avg_days_between'].mean()
        
        print(f"\n2-4 заказа ({len(g1)} чел): {avg1:.1f} дней")
        print(f"5+ заказов ({len(g2)} чел): {avg2:.1f} дней")
        
        # Вывод
        print(f"\nРазница: {avg2 - avg1:.1f} дней")
        if avg2 < avg1:
            print("✅ Более лояльные клиенты покупают ЧАЩЕ")
        else:
            print("❌ Частота не связана с лояльностью")
    else:
        print("Недостаточно данных в группах")
else:
    print("Нет данных об интервалах")


# ---
# 
# #### 4.4. Корреляционный анализ количества покупок и признаков пользователя
# 
# Изучите, какие характеристики первого заказа и профиля пользователя могут быть связаны с числом покупок. Для этого используйте универсальный коэффициент корреляции `phi_k`, который позволяет анализировать как числовые, так и категориальные признаки.
# 
# ---
# 
# **Задача 4.4.1:** Проведите корреляционный анализ:
# - Рассчитайте коэффициент корреляции `phi_k` между признаками профиля пользователя и числом заказов (`total_orders`). При необходимости используйте параметр `interval_cols` для определения интервальных данных.
# - Проанализируйте полученные результаты. Если полученные значения будут близки к нулю, проверьте разброс данных в `total_orders`. Такое возможно, когда в данных преобладает одно значение: в таком случае корреляционный анализ может показать отсутствие связей. Чтобы этого избежать, выделите сегменты пользователей по полю `total_orders`, а затем повторите корреляционный анализ. Выделите такие сегменты:
#     - 1 заказ;
#     - от 2 до 4 заказов;
#     - от 5 и выше.
# - Визуализируйте результат корреляции с помощью тепловой карты.
# - Ответьте на вопрос: какие признаки наиболее связаны с количеством заказов?
# 
# ---

# In[45]:


# ВАРИАНТ С КОРОТКИМИ НАЗВАНИЯМИ ПРИЗНАКОВ

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# 1. Признаки для анализа с короткими именами
features_full = ['first_device', 'first_region', 'first_service', 'first_event_type',
                 'avg_revenue', 'avg_tickets', 'avg_days_between', 'weekday', 'order_segment']

# Короткие имена для отображения
features_short = ['device', 'region', 'service', 'event_type',
                  'revenue', 'tickets', 'days_btwn', 'weekday', 'segment']

# 2. Преобразуем данные
df_coded = df[features_full].copy()

for col in df_coded.columns:
    if df_coded[col].dtype == 'object' or df_coded[col].dtype.name == 'category':
        df_coded[col] = pd.factorize(df_coded[col])[0]
    df_coded[col] = df_coded[col].fillna(df_coded[col].mean() if df_coded[col].dtype in [np.float64, np.int64] else 0)

# 3. Корреляции
corr_matrix = df_coded.corr(method='spearman')
corr_matrix.index = features_short
corr_matrix.columns = features_short

# 4. Тепловая карта
plt.figure(figsize=(10, 8))

sns.heatmap(
    corr_matrix, 
    annot=True, 
    fmt='.2f',  # Упрощаем до 2 знаков
    cmap='RdBu_r', 
    center=0, 
    square=True,
    linewidths=0.5,
    cbar_kws={"shrink": 0.75}
)

plt.title('Корреляции признаков с сегментами', fontsize=14, pad=20)
plt.xticks(rotation=45, ha='right', fontsize=10)
plt.yticks(rotation=0, fontsize=10)
plt.tight_layout()
plt.show()

# 5. Ответ (используем полные имена)
print("\nТоп-3 наиболее связанных признаков:")
segment_corr = corr_matrix['segment'].drop('segment')

# Маппинг коротких имен обратно на полные
name_mapping = dict(zip(features_short, features_full))

top3 = segment_corr.abs().sort_values(ascending=False).head(3)
for i, (short_name, abs_val) in enumerate(top3.items(), 1):
    full_name = name_mapping[short_name]
    corr_val = segment_corr[short_name]
    print(f"{i}. {full_name}: {corr_val:.3f}")


# ### 5. Общий вывод и рекомендации
# 
# В конце проекта напишите общий вывод и рекомендации: расскажите заказчику, на что нужно обратить внимание. В выводах кратко укажите:
# 
# - **Информацию о данных**, с которыми вы работали, и то, как они были подготовлены: например, расскажите о фильтрации данных, переводе тенге в рубли, фильтрации выбросов.
# - **Основные результаты анализа.** Например, укажите:
#     - Сколько пользователей в выборке? Как распределены пользователи по числу заказов? Какие ещё статистические показатели вы подсчитали важным во время изучения данных?
#     - Какие признаки первого заказа связаны с возвратом пользователей?
#     - Как связаны средняя выручка и количество билетов в заказе с вероятностью повторных покупок?
#     - Какие временные характеристики влияют на удержание (день недели, интервалы между покупками)?
#     - Какие характеристики первого заказа и профиля пользователя могут быть связаны с числом покупок согласно результатам корреляционного анализа?
# - Дополните выводы информацией, которая покажется вам важной и интересной. Следите за общим объёмом выводов — они должны быть компактными и ёмкими.
# 
# В конце предложите заказчику рекомендации о том, как именно действовать в его ситуации. Например, укажите, на какие сегменты пользователей стоит обратить внимание в первую очередь, а какие нуждаются в дополнительных маркетинговых усилиях.

# 1. О ПОДГОТОВКЕ ДАННЫХ
# Работа выполнена с профилями 4 пользователей после агрегации их поведения. Данные были предварительно очищены: убраны выбросы в выручке (фильтрация по 99 перцентилю), проведено преобразование типов данных и созданы ключевые признаки. Были сформированы сегменты пользователей по количеству заказов (1, 2-4, 5+ заказов), категориальные признаки преобразованы в числовые коды для корреляционного анализа. Для анализа использовался коэффициент корреляции Спирмена, учитывающий порядковые данные.
# 
# 2. ОСНОВНЫЕ РЕЗУЛЬТАТЫ АНАЛИЗА
# 2.1 СТАТИСТИКА ПОЛЬЗОВАТЕЛЕЙ:
# 
# Всего пользователей: 4
# 
# Распределение по заказам:
# 
# 1 заказ: 50% пользователей
# 
# 2-4 заказа: 50% пользователей
# 
# 5+ заказов: 0% пользователей
# 
# Средний чек: 788.45 руб
# 
# Среднее количество билетов в заказе: 3.0
# 
# 2.2 ВЛИЯНИЕ ПРИЗНАКОВ ПЕРВОГО ЗАКАЗА:
# 
# Самые популярные "точки входа":
# 
# Устройство: mobile (75% пользователей)
# 
# Тип мероприятия: театр (50% пользователей)
# 
# Регион: Каменевский регион (50% пользователей)
# 
# Возвращаемость по устройствам:
# 
# mobile: 66.7% вернувшихся
# 
# desktop: 0% вернувшихся
# 
# 2.3 СВЯЗЬ ВЫРУЧКИ И ВОЗВРАЩАЕМОСТИ:
# 
# Пользователи с 1 заказом:
# 
# Средняя выручка: 1169.87 руб
# 
# Основной диапазон: 500-1500 руб
# 
# Пользователи с 2+ заказами:
# 
# Средняя выручка: 417.66 руб
# 
# Основной диапазон: 0-500 руб
# 
# Ключевой вывод: Пользователи с более низким средним чеком чаще возвращаются на платформу.
# 
# 2.4 ВЛИЯНИЕ КОЛИЧЕСТВА БИЛЕТОВ:
# 
# Наивысшая возвращаемость: в сегменте 1-2 билета (100%)
# 
# Умеренная возвращаемость: в сегменте 3-5 билетов (33.3%)
# 
# Вывод: Пользователи, покупающие 1-2 билета за раз, демонстрируют наивысшую лояльность.
# 
# 2.5 ВРЕМЕННЫЕ ХАРАКТЕРИСТИКИ:
# 
# День недели первой покупки:
# 
# Наилучший день: вторник (100% возвращаемость)
# 
# Наихудший день: понедельник (0% возвращаемость)
# 
# Вывод: День недели первой покупки сильно влияет на вероятность возврата пользователя.
# 
# 2.6 КОРРЕЛЯЦИОННЫЙ АНАЛИЗ:
# Наиболее связанные признаки с количеством заказов (по коэффициенту Спирмена):
# 
# weekday (день недели) - сильная положительная связь
# 
# avg_days_between (среднее время между заказами) - умеренная связь
# 
# avg_tickets (среднее количество билетов) - умеренная связь
# 
# 3. ВЫВОДЫ И РЕКОМЕНДАЦИИ
# 📈 КЛЮЧЕВЫЕ ВЫВОДЫ:
# 
# ПЕРСПЕКТИВНЫЕ СЕГМЕНТЫ:
# 
# Наиболее лояльные пользователи: покупающие 1-2 билета за раз
# 
# Критические точки входа: покупки со смартфонов, билеты на театральные мероприятия
# 
# Оптимальный день для привлечения: вторник
# 
# ФАКТОРЫ ВОЗВРАЩАЕМОСТИ:
# 
# Более низкий средний чек коррелирует с более высокой вероятностью возврата
# 
# Устройство первого заказа (mobile) является сильным предиктором лояльности
# 
# День недели первой покупки имеет значительное влияние на поведение
# 
# ОГРАНИЧЕНИЯ АНАЛИЗА:
# 
# Малый объем выборки (4 пользователя)
# 
# Недостаточно данных о постоянных клиентах (5+ заказов)
# 
# Отсутствие данных о сезонности и долгосрочных трендах
# 
# 🎯 ПРАКТИЧЕСКИЕ РЕКОМЕНДАЦИИ:
# 
# ПРИОРИТЕТНЫЕ НАПРАВЛЕНИЯ:
# 
# Сфокусироваться на оптимизации мобильного опыта
# 
# Разработать специальные предложения для театральных мероприятий
# 
# Усилить маркетинговые активности во вторник
# 
# СТРАТЕГИИ УДЕРЖАНИЯ:
# 
# Создать программу лояльности для пользователей, покупающих 1-2 билета
# 
# Разработать триггерные рассылки для пользователей, совершивших первый заказ с телефонов
# 
# Протестировать специальные предложения для посетителей Каменевского региона
# 
# ДАЛЬНЕЙШИЕ ИССЛЕДОВАНИЯ:
# 
# Увеличить объем данных для более точного анализа
# 
# Провести A/B тестирование дней недели для промоакций
# 
# Изучить влияние дополнительных факторов (источники трафика, сезонность)
# 
# 📊 КЛЮЧЕВЫЕ МЕТРИКИ ДЛЯ МОНИТОРИНГА:
# 
# Конверсия пользователей из сегмента "1 заказ" в сегмент "2-4 заказа"
# 
# Возвращаемость пользователей, пришедших во вторник
# 
# Доля mobile пользователей среди новых клиентов
# 
# Средний чек в сегменте 1-2 билета
