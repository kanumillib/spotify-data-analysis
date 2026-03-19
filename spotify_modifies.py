import re
import pandas as pd
from spotipy.oauth2 import SpotifyClientCredentials
import spotipy
import mysql.connector
from pymongo import MongoClient
import schedule
import time

# Set up Spotify API credentials
sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(
    client_id='7ae955693f224b679fc0abaad6996b13',
    client_secret='a4b9348c27754ccb92abe396752c15c4'
))

# MySQL Database Configuration
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',
    'database': 'spotify_db'
}

# MongoDB Configuration
mongo_client = MongoClient("mongodb://localhost:27017/")
mongo_db = mongo_client["spotify_db"]
mongo_collection = mongo_db["tracks"]

# Validation Function
def is_valid_track(data):
    return (
        data['Track Name'] and
        data['Artist'] and
        isinstance(data['Popularity'], int) and
        0 <= data['Popularity'] <= 100
    )

# Cleaning Function
def clean_track_data(track):
    return {
        'Track Name': re.sub(r'[^\x00-\x7F]+', '', track['name']).strip(),
        'Artist': track['artists'][0]['name'].strip(),
        'Album': track['album']['name'].strip(),
        'Popularity': track['popularity'],
        'Duration (minutes)': round(track['duration_ms'] / 60000, 2)
    }

# Insert into MySQL
def insert_into_mysql(data):
    try:
        connection = mysql.connector.connect(**db_config)
        cursor = connection.cursor()
        insert_query = """
            INSERT INTO spotify_tracks (track_name, artist, album, popularity, duration_minutes)
            VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(insert_query, (
            data['Track Name'], data['Artist'], data['Album'], data['Popularity'], data['Duration (minutes)']
        ))
        connection.commit()
        cursor.close()
        connection.close()
        print(f"Inserted into MySQL: {data['Track Name']} by {data['Artist']}")
    except Exception as e:
        print(f"MySQL Error: {e}")

# Insert into MongoDB
def insert_into_mongodb(data):
    try:
        mongo_collection.insert_one(data)
        print(f"Inserted into MongoDB: {data['Track Name']}")
    except Exception as e:
        print(f"MongoDB Error: {e}")

# Main ETL Pipeline
def run_etl():
    try:
        with open("track_urls.txt", 'r') as file:
            track_urls = file.readlines()
        for url in track_urls:
            url = url.strip()
            try:
                track_id = re.search(r'track/([a-zA-Z0-9]+)', url).group(1)
                track = sp.track(track_id)
                track_data = clean_track_data(track)

                if is_valid_track(track_data):
                    insert_into_mysql(track_data)
                    insert_into_mongodb(track_data)
                else:
                    print(f"Invalid track data: {track_data}")
            except Exception as e:
                print(f"Failed to process {url}: {e}")
    except FileNotFoundError:
        print("track_urls.txt file not found.")

# Simulate Scheduling with schedule module
schedule.every().day.at("10:00").do(run_etl)

print("ETL pipeline scheduled. Waiting for execution time...")
while True:
    schedule.run_pending()
    time.sleep(60)
