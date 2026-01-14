from flask import Flask, request, jsonify
from pymongo import MongoClient
import urllib.parse
from bson import ObjectId

app = Flask(__name__)

# --- MONGODB CLOUD CONNECTION ---
username = urllib.parse.quote_plus("mongo")
password = urllib.parse.quote_plus("mongomongo")
cluster_url = "mongodb.nwpamri.mongodb.net"

uri = f"mongodb+srv://{username}:{password}@{cluster_url}/?retryWrites=true&w=majority&appName=mongodb"

try:
    client = MongoClient(uri)
    client.admin.command('ping')
    print("✅ API Server connected to Cloud Database.")
except Exception as e:
    print(f"❌ API Connection Error: {e}")
    exit()

db = client["ghuri_db"]

# JSON এনকোডিং ফিক্স (ObjectId এরর যাতে না দেয়)
def json_serializer(obj):
    if isinstance(obj, ObjectId):
        return str(obj)
    raise TypeError(f"Type {type(obj)} not serializable")

@app.route('/api/generate-plan', methods=['POST'])
def generate_plan():
    data = request.json

    # ১. ইনপুট নেওয়া (এখন Origin এবং Destination দুটোই লাগবে)
    origin = data.get('origin')           # যেমন: Dhaka
    destination = data.get('destination') # যেমন: Cox's Bazar
    budget = int(data.get('budget'))
    days = int(data.get('days'))

    # --- AI LOGIC START ---
    plan = {
        "trip_name": f"Trip from {origin} to {destination}",
        "duration": f"{days} Days",
        "user_budget": budget,
        "details": {}
    }

    remaining_money = budget

    # ---------------------------
    # STEP 1: TRANSPORT SELECTION (Route based)
    # ---------------------------
    # ট্রান্সপোর্টের জন্য সর্বোচ্চ ৩৫% বাজেট বরাদ্দ
    max_transport_budget = budget * 0.35

    # এখন আমরা 'routes' কালেকশন খুঁজবো যেখানে origin এবং destination মিলবে
    transport = db.routes.find_one(
        {
            "origin": origin,
            "destination": destination,
            "cost": {"$lte": max_transport_budget}
        },
        sort=[("cost", -1)] # বাজেটের মধ্যে সবচেয়ে ভালোটা
    )

    # যদি বাজেটে না কুলায়, তবে সবচেয়ে সস্তা অপশনটি নাও (Fallback)
    if not transport:
        transport = db.routes.find_one(
            {"origin": origin, "destination": destination},
            sort=[("cost", 1)]
        )
        plan['note_transport'] = "Budget tight, chose cheapest transport."

    if transport:
        plan['details']['transport'] = {
            "type": transport['transport_type'],
            "name": transport['transport_name'],
            "cost": transport['cost'],
            "duration": transport['duration'],
            "description": transport['description']
        }
        remaining_money -= transport['cost']
    else:
        # যদি কোনো রুটই না পাওয়া যায়
        return jsonify({"error": f"No route found from {origin} to {destination}!"})

    # ---------------------------
    # STEP 2: FOOD ESTIMATION
    # ---------------------------
    daily_food_cost = 600
    total_food_cost = daily_food_cost * days

    plan['details']['food'] = {
        "cost": total_food_cost,
        "info": "Breakfast, Lunch & Dinner"
    }
    remaining_money -= total_food_cost

    # ---------------------------
    # STEP 3: HOTEL SELECTION
    # ---------------------------
    if remaining_money > 0:
        budget_per_night = remaining_money / days

        # গন্তব্যের (Destination) হোটেল খোঁজা
        hotel = db.hotels.find_one(
            {
                "destination": destination,
                "price_per_night": {"$lte": budget_per_night}
            },
            sort=[("rating", -1)] # ভালো রেটিং আগে
        )
    else:
        hotel = None

    # Fallback Hotel
    if not hotel:
        hotel = db.hotels.find_one({"destination": destination}, sort=[("price_per_night", 1)])
        plan['note_hotel'] = "Budget exceeded, selected budget hotel."

    if hotel:
        plan['details']['hotel'] = {
            "name": hotel['name'],
            "type": hotel['type'],
            "rating": hotel['rating'],
            "cost_per_night": hotel['price_per_night'],
            "area": hotel['area'],
            "image": hotel.get('image', '')
        }
        remaining_money -= (hotel['price_per_night'] * days)

    # ---------------------------
    # STEP 4: PLACES TO VISIT
    # ---------------------------
    places_cursor = db.places.find({"destination": destination}).limit(5)
    places_list = []

    for p in places_cursor:
        places_list.append({
            "name": p['name'],
            "entry_fee": p['entry_fee'],
            "local_transport": p['local_transport_avg'],
            "best_time": p.get('best_time', 'Anytime')
        })

    plan['details']['places'] = places_list

    # ---------------------------
    # FINAL CALCULATION
    # ---------------------------
    estimated_total = budget - remaining_money
    plan['estimated_total_cost'] = estimated_total

    if estimated_total > budget:
        plan['status'] = "Over Budget"
    else:
        plan['status'] = "Within Budget"

    return jsonify(plan)

if __name__ == '__main__':
    app.run(port=5000, debug=True)