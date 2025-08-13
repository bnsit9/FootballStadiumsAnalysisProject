import sys
import os
from airflow import DAG
from datetime import datetime
from airflow.operators.python import PythonOperator

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipelines import wikipedia_pipeline



dag = DAG(dag_id='wikipedia_flow', default_args={
    "owner": "Bns IT",
    "start_date": datetime(2025, 6, 8)},
    schedule_interval=None,
    catchup=False
)

#Extraction
extract_wikipedia_data = PythonOperator(
    task_id='extract_wikipedia_data',
    python_callable=wikipedia_pipeline.get_page_data,
    provide_context=True,
    op_kwargs={"url":"https://en.wikipedia.org/wiki/List_of_stadiums_by_capacity"},
    dag=dag
)
#Preprocessing
transform_wikipedia_data = PythonOperator(
    task_id='transform_wikipedia_data',
    provide_context=True,
    python_callable=wikipedia_pipeline.transform_wikipedia_data,
    dag=dag
)
#write
write_wikipedia_data = PythonOperator(
    task_id='write_wikipedia_data',
    provide_context=True,
    python_callable=wikipedia_pipeline.write_wikipedia_data,
    dag=dag
)

extract_wikipedia_data >> transform_wikipedia_data >> write_wikipedia_data