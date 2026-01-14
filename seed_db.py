import pandas as pd
import pymongo
import os
import urllib.parse

# --- 1. MONGODB CLOUD CONNECTION ---
username = urllib.parse.quote_plus("mongo")
password = urllib.parse.quote_plus("mongomongo")
cluster_url = "mongodb.nwpamri.mongodb.net"

uri = f"mongodb+srv://{username}:{password}@{cluster_url}/?retryWrites=true&w=majority&appName=mongodb"

try:
    client = pymongo.MongoClient(uri)
    client.admin.command('ping')
    print("✅ Success! Connected to MongoDB Cloud (Atlas).")
except Exception as e:
    print(f"❌ Cloud Connection Error: {e}")
    exit()

db = client["ghuri_db"]

# --- 2. CLEAN OLD DATA ---
print("🧹 Cleaning old data...")
# আগের কালেকশন মুছে নতুন করে বানাচ্ছি
db.routes.drop()
db.hotels.drop()
db.places.drop()
# পুরানো নাম থাকলে সেগুলোও মুছে দিচ্ছি
db.transports.drop()

# --- 3. CONFIGURATION ---
# ফাইলের নামগুলো ডিফাইন করা
files = {
    'routes': 'dataset_routes.csv',
    'hotels': 'dataset_hotels.csv',
    'places': 'dataset_places.csv'
}

# --- 4. PROCESS & INSERT ROUTES ---
if os.path.exists(files['routes']):
    print(f"🔄 Processing {files['routes']}...")
    df_routes = pd.read_csv(files['routes'])
    routes_list = []

    for _, row in df_routes.iterrows():
        routes_list.append({
            "origin": str(row['Origin']).strip(),
            "destination": str(row['Destination']).strip(),
            "transport_type": str(row['Transport_Type']).strip(),
            "transport_name": str(row['Transport_Name']).strip(),
            "cost": int(row['Cost']),
            "duration": str(row['Duration']).strip(),
            "description": str(row['Route_Description']).strip()
        })

    if routes_list:
        db.routes.insert_many(routes_list)
        # 🔥 Performance Boosting: Index তৈরি করা
        db.routes.create_index([("origin", 1), ("destination", 1)])
        print(f"✅ Inserted {len(routes_list)} Routes.")
else:
    print(f"⚠️ Warning: {files['routes']} not found!")

# --- 5. PROCESS & INSERT HOTELS ---
if os.path.exists(files['hotels']):
    print(f"🔄 Processing {files['hotels']}...")
    df_hotels = pd.read_csv(files['hotels'])
    hotels_list = []

    for _, row in df_hotels.iterrows():
        hotels_list.append({
            "destination": str(row['Destination']).strip(),
            "name": str(row['Hotel_Name']).strip(),
            "type": str(row['Type']).strip(),
            "price_per_night": int(row['Price_Per_Night']),
            "rating": float(row['Rating']),
            "area": str(row['Location_Area']).strip(),
            "image": "https://via.placeholder.com/300" # ডিফল্ট ইমেজ
        })

    if hotels_list:
        db.hotels.insert_many(hotels_list)
        # 🔥 Indexing
        db.hotels.create_index([("destination", 1), ("price_per_night", 1)])
        print(f"✅ Inserted {len(hotels_list)} Hotels.")
else:
    print(f"⚠️ Warning: {files['hotels']} not found!")

# --- 6. PROCESS & INSERT PLACES ---
if os.path.exists(files['places']):
    print(f"🔄 Processing {files['places']}...")
    df_places = pd.read_csv(files['places'])
    places_list = []

    for _, row in df_places.iterrows():
        places_list.append({
            "destination": str(row['Destination']).strip(),
            "name": str(row['Place_Name']).strip(),
            "entry_fee": int(row['Entry_Fee']),
            "local_transport_avg": int(row['Transport_Cost_Local']),
            "best_time": str(row['Best_Time_To_Visit']).strip()
        })

    if places_list:
        db.places.insert_many(places_list)
        # 🔥 Indexing
        db.places.create_index("destination")
        print(f"✅ Inserted {len(places_list)} Places.")
else:
    print(f"⚠️ Warning: {files['places']} not found!")

print("\n🎉 GREAT SUCCESS! Database is ready with Unified Structure.")