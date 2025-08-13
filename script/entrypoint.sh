#!/bin/bash
echo "Entrypoint script running"
# Installer les dépendances Python
if [ -f /opt/airflow/requirements.txt ]; then
    pip install --no-cache-dir -r /opt/airflow/requirements.txt
fi

# Initialisation ou migration de la base de données
airflow db migrate
airflow users create \
    --username admin \
    --firstname admin \
    --lastname admin \
    --role Admin \
    --email admin@bnsitfakeemail.com \
    --password admin

# Lancement du serveur WEB
echo "Starting airflow webserver..."
exec airflow webserver