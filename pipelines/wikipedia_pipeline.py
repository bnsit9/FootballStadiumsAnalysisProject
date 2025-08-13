import json
import pandas as pd

# Getting the page
def wikipedia_page(url):
    import requests

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        return response.content.decode('utf-8')
    except requests.exceptions.RequestException as e:
        print(f"Page non récupérée {e}")

#Str to int capacity with cleaning
def capacity_clean(text):
    if "(total)" and "(seated)" in text.lower():
        posTot = text.find("(total)")
        posSeat = text.find("(seated)") + len("(seated)")
        capacity = text[posSeat:posTot]

        return int(capacity.strip())
    return int(text)

def cleaning_data(text):
    if text.find("[") != -1:
        text = text[:text.find("[")]
    if text.find("\n") != -1:
        text = text.replace("\n", "")
    if text.find("*") != -1:
        text = text.replace("*", "")
    if text.find("\u00A0") != -1:
        text = text.replace("\u00A0", "")
    return text

# Getting the rows
def get_page_data(**kwargs):
    from bs4 import BeautifulSoup

    url = kwargs["url"]
    html = wikipedia_page(url)
    soup = BeautifulSoup(html, "html.parser")

    tables = soup.find_all("table", class_="sortable wikitable static-row-numbers")  # Stadiums data tables

    data = []
    rank = 0

    for i in range(len(tables)):
        table = tables[i]
        rows = table.find_all("tr")

        for j in range(1, len(rows)):
            tds = rows[j].find_all("td")  # Stadiums raw infos
            values = {
                'rank': rank + j,
                'Stadium': cleaning_data(tds[0].text),
                'Capacity': capacity_clean(cleaning_data(tds[1].text).replace(",", "")),
                'City': cleaning_data(tds[2].text),
                'Country': cleaning_data(tds[3].text),
                'Region': cleaning_data(tds[4].text),
                'Tenants': cleaning_data(tds[5].text),
                'Sports': cleaning_data(tds[6].text),
            }

            data.append(values)
        rank = rank + len(rows) - 1

    json_rows = json.dumps(data)
    kwargs['ti'].xcom_push(key='rows', value=json_rows)

    return "OK"


def get_location(country, stadium, city):
    from geopy.geocoders import Nominatim

    geolocator = Nominatim(user_agent="getSatdiumlatlong")
    location = geolocator.geocode(f"{stadium}, {city}, {country}", timeout=5)

    if location:
        return location.latitude, location.longitude
    else:
        location = geolocator.geocode(f"{city}, {country}", timeout=5)
        return location.latitude, location.longitude
    return None

def transform_wikipedia_data(**kwargs):

    data = kwargs['ti'].xcom_pull(key='rows', task_ids='extract_wikipedia_data')
    data = json.loads(data)

    #(Enrichment) Get stadium's Latitude and Longitude
    stadiums_df = pd.DataFrame(data)
    stadiums_df[['latitude', 'longitude']] = stadiums_df.apply(lambda x: pd.Series(get_location(x["Country"], x["Stadium"], x["City"])),axis=1)

    #Push enrichment
    kwargs['ti'].xcom_push(key='rows', value=stadiums_df.to_json())

    return "OK"

def write_wikipedia_data(**kwargs):
    import datetime
    AZURE_KEY = "BNSITKEYFORGITHUB"
    data = kwargs['ti'].xcom_pull(key='rows', task_ids='transform_wikipedia_data')

    data = json.loads(data)
    data = pd.DataFrame(data)

    file_name = ("cleaned_stadium_" + str(datetime.datetime.now().date()) + "_" + str(datetime.datetime.now().time()).replace(":", "_") +".csv")

    #data.to_csv(f"data/{file_name}", index=False)
    data.to_csv("abfs://footballdataeng@footballdataengsa.dfs.core.windows.net/data/"+file_name,
                storage_options= {'account_key': AZURE_KEY},
                index=False)