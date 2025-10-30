# orders_demo.py
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from pprint import pprint

# -------------------------
# Cấu hình: chỉnh URI nếu dùng Atlas
# -------------------------
MONGO_URI = "mongodb://localhost:27017/"  # hoặc thay bằng URI của bạn
DB_NAME = "eShop"
COLLECTION_NAME = "OrderCollection"

# -------------------------
# Kết nối DB
# -------------------------
def connect_db(uri=MONGO_URI):
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)  # timeout 5s
        # kiểm tra kết nối
        client.admin.command('ping')
        db = client[DB_NAME]
        collection = db[COLLECTION_NAME]
        print("✅ Connected to MongoDB:", uri)
        return client, db, collection
    except (ConnectionFailure, ServerSelectionTimeoutError) as e:
        print("❌ Cannot connect to MongoDB. Lỗi:", e)
        raise

# -------------------------
# 2. Insert many orders
# -------------------------
def insert_sample_orders(collection):
    # ví dụ nhiều đơn hàng
    orders = [
        {
            "orderid": 1,
            "products": [
                {"product_id": "quannau", "product_name": "quan au", "size": "XL", "price": 10, "quantity": 1},
                {"product_id": "somi", "product_name": "ao so mi", "size": "XL", "price": 10.5, "quantity": 2}
            ],
            "total_amount": 31,
            "delivery_address": "Hanoi"
        },
        {
            "orderid": 2,
            "products": [
                {"product_id": "somi", "product_name": "ao so mi", "size": "L", "price": 10.5, "quantity": 1},
                {"product_id": "vest", "product_name": "vest cong so", "size": "M", "price": 50, "quantity": 1}
            ],
            "total_amount": 60.5,
            "delivery_address": "Ho Chi Minh"
        },
        {
            "orderid": 3,
            "products": [
                {"product_id": "khancot", "product_name": "khan cot", "size": "one", "price": 5, "quantity": 3}
            ],
            "total_amount": 15,
            "delivery_address": "Da Nang"
        }
    ]
    result = collection.insert_many(orders)
    print(f"✅ Inserted {len(result.inserted_ids)} orders.")
    return result.inserted_ids

# -------------------------
# 3. Update delivery_address by orderid
# -------------------------
def update_delivery_address(collection, orderid, new_address):
    res = collection.update_one({"orderid": orderid}, {"$set": {"delivery_address": new_address}})
    if res.matched_count:
        print(f"✅ Updated delivery_address for orderid={orderid} -> {new_address}")
    else:
        print(f"⚠️ No order found with orderid={orderid}")

# -------------------------
# 4. Remove an order
# -------------------------
def remove_order(collection, orderid):
    res = collection.delete_one({"orderid": orderid})
    if res.deleted_count:
        print(f"✅ Deleted order with orderid={orderid}")
    else:
        print(f"⚠️ No order found with orderid={orderid} to delete")

# -------------------------
# 5. Read all orders and print table-like lines
# -------------------------
def read_all_orders(collection):
    print("\n📦 All orders and products (table-like):")
    for order in collection.find().sort("orderid", 1):
        print(f"\nOrder ID: {order.get('orderid')}, Delivery: {order.get('delivery_address')}, total_amount field: {order.get('total_amount')}")
        print(f"{'No':>3} | {'Product name':20} | {'Price':>6} | {'Qty':>3} | {'Total':>7}")
        print("-"*60)
        i = 1
        for p in order.get("products", []):
            price = p.get("price", 0)
            qty = p.get("quantity", 0)
            total = price * qty
            print(f"{i:3} | {p.get('product_name',''):20} | {price:6} | {qty:3} | {total:7}")
            i += 1

# -------------------------
# 6. Calculate total amount for a given orderid (compute from products)
# -------------------------
def calculate_order_total(collection, orderid):
    order = collection.find_one({"orderid": orderid})
    if not order:
        print(f"⚠️ No order with orderid={orderid}")
        return None
    total_amount = 0
    for p in order.get("products", []):
        price = p.get("price", 0)
        qty = p.get("quantity", 0)
        total_amount += price * qty
    print(f"🔢 Computed total for orderid={orderid}: {total_amount}")
    return total_amount

# -------------------------
# 7. Count orders containing a product_id and count total product quantity across all orders
# -------------------------
def count_orders_with_product(collection, product_id):
    count = collection.count_documents({"products.product_id": product_id})
    print(f"📈 Orders containing product_id='{product_id}': {count}")
    return count

def count_total_product_quantity(collection, product_id):
    pipeline = [
        {"$unwind": "$products"},
        {"$match": {"products.product_id": product_id}},
        {"$group": {"_id": None, "totalQty": {"$sum": "$products.quantity"}}}
    ]
    res = list(collection.aggregate(pipeline))
    total = res[0]['totalQty'] if res else 0
    print(f"📦 Total quantity of '{product_id}' across all orders: {total}")
    return total

# -------------------------
# Main demo flow
# -------------------------
def main():
    client, db, collection = connect_db()

    # Clear collection for demo (cẩn thận: chỉ dùng khi demo)
    collection.delete_many({})  # xóa hết trước khi chèn mẫu
    print("🔄 Cleared OrderCollection for demo.")

    # 2) Insert sample orders
    insert_sample_orders(collection)

    # 5) Read all orders (shows table)
    read_all_orders(collection)

    # 6) Calculate total amount for orderid=1
    calculate_order_total(collection, 1)

    # 3) Update delivery_address for orderid=1
    update_delivery_address(collection, 1, "Hai Phong")

    # Verify update
    order1 = collection.find_one({"orderid": 1})
    print("👀 After update orderid=1:", order1.get("delivery_address"))

    # 7) Count orders containing product_id "somi"
    count_orders_with_product(collection, "somi")

    # additional: count total quantity of 'somi'
    count_total_product_quantity(collection, "somi")

    # 4) Remove order with orderid=3
    remove_order(collection, 3)

    # Final read
    read_all_orders(collection)

    # close client
    client.close()
    print("\n✅ Demo finished.")

if __name__ == "__main__":
    main()
