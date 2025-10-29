# app.py
"""
Smart Canteen Ordering System - Streamlit App
Features:
- User ordering (menu, cart, customization, simulated payment)
- Order persistence in data/orders.csv
- Admin dashboard with simple analytics
- Creates default data/menu.json if not present

Run:
    streamlit run app.py
"""

import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime
import time
import uuid
import matplotlib.pyplot as plt
import numpy as np

# -------------------------
# Helpers / Initialization
# -------------------------
DATA_DIR = "data"
MENU_FILE = os.path.join(DATA_DIR, "menu.json")
ORDERS_FILE = os.path.join(DATA_DIR, "orders.csv")

def ensure_data_dir():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)

def default_menu():
    # Default menu inspired by the PPT content (editable)
    return {
        "Breakfast": [
            {"id": "b1", "name": "Veg Sandwich", "price": 40, "available": True},
            {"id": "b2", "name": "Poha", "price": 35, "available": True},
            {"id": "b3", "name": "Masala Dosa", "price": 60, "available": True}
        ],
        "Lunch": [
            {"id": "l1", "name": "Paneer Butter Masala + Roti", "price": 90, "available": True},
            {"id": "l2", "name": "Dal Tadka + Rice", "price": 70, "available": True},
            {"id": "l3", "name": "Veg Biryani", "price": 85, "available": True}
        ],
        "Snacks": [
            {"id": "s1", "name": "Samosa (2 pcs)", "price": 25, "available": True},
            {"id": "s2", "name": "French Fries", "price": 45, "available": True}
        ],
        "Drinks": [
            {"id": "d1", "name": "Tea", "price": 10, "available": True},
            {"id": "d2", "name": "Cold Drink", "price": 30, "available": True}
        ]
    }

def load_menu():
    ensure_data_dir()
    if not os.path.exists(MENU_FILE):
        with open(MENU_FILE, "w", encoding="utf-8") as f:
            json.dump(default_menu(), f, indent=2)
    with open(MENU_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_menu(menu):
    with open(MENU_FILE, "w", encoding="utf-8") as f:
        json.dump(menu, f, indent=2)

def load_orders():
    ensure_data_dir()
    if not os.path.exists(ORDERS_FILE):
        df = pd.DataFrame(columns=[
            "order_id", "timestamp", "user_name", "items", "total", "payment_method", "status"
        ])
        df.to_csv(ORDERS_FILE, index=False)
    return pd.read_csv(ORDERS_FILE)

def append_order(order_record):
    df = load_orders()
    df = pd.concat([df, pd.DataFrame([order_record])], ignore_index=True)
    df.to_csv(ORDERS_FILE, index=False)

# -------------------------
# Streamlit UI
# -------------------------
st.set_page_config(page_title="Smart Canteen Ordering System", layout="wide")
st.title("🍽️ THE MEALS HOUSE ")
st.markdown(" 'Good Food,Great Mood' ")

menu = load_menu()

# Initialize session state for cart
if "cart" not in st.session_state:
    st.session_state.cart = []

if "last_order_id" not in st.session_state:
    st.session_state.last_order_id = None

# Sidebar: Role selection
st.sidebar.header("Access")
role = st.sidebar.radio("I am a:", ("User / Employee", "Admin / Operator"))

# -------------------------
# User Interface
# -------------------------
def user_interface():
    st.header("Place an Order")
    st.subheader("Browse Menu")

    categories = list(menu.keys())
    cat_col1, cat_col2 = st.columns([3, 1])
    selected_category = cat_col1.selectbox("Category", categories)

    items = menu[selected_category]
    for it in items:
        if not it.get("available", True):
            availability = " (Not available)"
        else:
            availability = ""
        item_cols = st.columns([3, 1, 1])
        item_cols[0].markdown(f"**{it['name']}**{availability}  \nPrice: ₹{it['price']}")
        qty = item_cols[1].number_input(f"Qty - {it['id']}", min_value=1, value=1, key=f"qty_{it['id']}")
        add_key = f"add_{it['id']}"
        if item_cols[2].button("Add to Cart", key=add_key):
            if not it.get("available", True):
                st.warning("This item is currently unavailable.")
            else:
                # add item to cart with qty and optional notes
                cart_item = {
                    "id": it["id"],
                    "name": it["name"],
                    "price": it["price"],
                    "qty": int(qty)
                }
                st.session_state.cart.append(cart_item)
                st.success(f"Added {it['name']} x{qty} to cart")

    st.markdown("---")
    st.subheader("🛒 Your Cart")
    if st.session_state.cart:
        cart_df = pd.DataFrame(st.session_state.cart)
        cart_df["subtotal"] = cart_df["price"] * cart_df["qty"]
        st.dataframe(cart_df[["name", "price", "qty", "subtotal"]].reset_index(drop=True))
        total_amount = cart_df["subtotal"].sum()
        st.markdown(f"**Total: ₹{total_amount:.2f}**")

        # Payment method
        st.markdown("**Payment Method**")
        payment = st.radio("Choose payment", ["Wallet / Paytm / PayU (Simulated)", "Payroll Deduction (Simulated)", "Cash on Pickup"])
        name = st.text_input("Enter your name (for order)", value="Employee")
        # Special instructions
        instructions = st.text_area("Special instructions (optional)", placeholder="E.g., less spice, no onion...")

        if st.button("Place Order"):
            # create order record
            order_id = str(uuid.uuid4())[:8]
            timestamp = datetime.now().isoformat(sep=" ", timespec="seconds")
            order_items = [{"id": r["id"], "name": r["name"], "qty": r["qty"], "price": r["price"]} for r in st.session_state.cart]
            record = {
                "order_id": order_id,
                "timestamp": timestamp,
                "user_name": name,
                "items": json.dumps(order_items),
                "total": float(total_amount),
                "payment_method": payment,
                "status": "Placed"
            }
            append_order(record)
            st.session_state.last_order_id = order_id
            st.success(f"✅ Order placed! Order ID: {order_id}")
            st.session_state.cart = []  # clear cart

            # Simulate order status progress
            status_placeholder = st.empty()
            progress_bar = st.progress(0)
            steps = [("Queued for prep", 20), ("Preparing", 60), ("Ready for pickup / Out for delivery", 100)]
            current_progress = 0
            # small simulated delays (non-blocking is limited in Streamlit; sleep used for demo)
            for label, pct in steps:
                status_placeholder.info(f"Status: {label}")
                for p in range(current_progress, pct + 1):
                    progress_bar.progress(p)
                    time.sleep(0.01)
                current_progress = pct
                time.sleep(0.3)
            status_placeholder.success("✅ Your order is ready!")
            st.balloons()
    else:
        st.info("Your cart is empty. Add items from the menu to place an order.")

    st.markdown("---")
    st.info("Note: This is a demo. Payments and authentication are simulated.")

# -------------------------
# Admin Interface
# -------------------------
def admin_interface():
    st.header("Admin Dashboard")
    st.subheader("Orders")
    df = load_orders()
    if df.empty:
        st.info("No orders yet.")
        return

    # display orders (most recent first)
    df_display = df.copy()
    df_display = df_display.sort_values(by="timestamp", ascending=False).reset_index(drop=True)
    # Show a nicer items column (parse JSON)
    def fmt_items(x):
        try:
            items = json.loads(x)
            return ", ".join([f"{it['name']} x{it.get('qty',1)}" for it in items])
        except Exception:
            return x
    df_display["items_pretty"] = df_display["items"].apply(fmt_items)
    st.dataframe(df_display[["order_id", "timestamp", "user_name", "items_pretty", "total", "payment_method", "status"]])

    st.markdown("---")
    st.subheader("Analytics & Insights")

    total_orders = len(df)
    total_revenue = df["total"].astype(float).sum()
    avg_order_value = total_revenue / total_orders if total_orders else 0.0

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Orders", total_orders)
    col2.metric("Total Revenue (₹)", f"{total_revenue:.2f}")
    col3.metric("Avg Order Value (₹)", f"{avg_order_value:.2f}")

    # Top dishes
    # explode items and count
    items_list = []
    for items_json in df["items"]:
        try:
            items = json.loads(items_json)
            for it in items:
                items_list.append({"name": it["name"], "qty": int(it.get("qty", 1)), "revenue": float(it.get("price", 0)) * int(it.get("qty", 1))})
        except Exception:
            pass
    if items_list:
        items_df = pd.DataFrame(items_list)
        top_dishes = items_df.groupby("name").agg({"qty": "sum", "revenue": "sum"}).sort_values(by="qty", ascending=False).reset_index()
        st.markdown("**Top Dishes (by quantity)**")
        st.dataframe(top_dishes.head(10))
        # Plot sales trend (daily)
        st.markdown("**Orders over time**")
        try:
            df_time = df.copy()
            df_time["date_only"] = pd.to_datetime(df_time["timestamp"]).dt.date
            orders_by_date = df_time.groupby("date_only").size()
            fig, ax = plt.subplots()
            ax.plot(orders_by_date.index.astype(str), orders_by_date.values)
            ax.set_xlabel("Date")
            ax.set_ylabel("Number of Orders")
            ax.set_title("Orders by Date")
            plt.xticks(rotation=45)
            st.pyplot(fig)
        except Exception as e:
            st.warning(f"Could not plot orders over time: {e}")
    else:
        st.info("No item-level data available yet.")

    st.markdown("---")
    st.subheader("Manage Menu")
    st.write("You can toggle item availability or add a new item here.")
    for cat in menu:
        st.markdown(f"**{cat}**")
        for idx, it in enumerate(menu[cat]):
            cols = st.columns([3, 1, 1])
            cols[0].write(f"{it['name']} — ₹{it['price']}")
            available = cols[1].checkbox("Available", value=it.get("available", True), key=f"avail_{it['id']}")
            # update availability on change
            menu[cat][idx]["available"] = available
            if cols[2].button("Remove", key=f"remove_{it['id']}"):
                menu[cat].pop(idx)
                save_menu(menu)
                st.experimental_rerun()

    st.markdown("**Add a new item**")
    with st.form("add_item_form"):
        new_cat = st.selectbox("Category", list(menu.keys()))
        new_name = st.text_input("Item name")
        new_price = st.number_input("Price (₹)", min_value=1, value=50)
        submitted = st.form_submit_button("Add item")
        if submitted and new_name.strip():
            new_id = f"{new_cat[:1].lower()}{int(time.time())%100000}"
            menu[new_cat].append({"id": new_id, "name": new_name, "price": new_price, "available": True})
            save_menu(menu)
            st.success(f"Added {new_name} to {new_cat}")
            st.experimental_rerun()

# -------------------------
# Main Routing
# -------------------------
if role == "User / Employee":
    user_interface()
else:
    # Require a simple admin passcode to see admin
    st.sidebar.markdown("---")
    admin_pass = st.sidebar.text_input("Enter admin passcode", type="password")
    # For demo purposes the passcode is 'admin123' — change as required
    if admin_pass == "admin123":
        admin_interface()
    elif admin_pass == "":
        st.sidebar.info("Enter admin passcode to access the dashboard.")
    else:
        st.sidebar.error("Incorrect passcode.")

# -------------------------
# Footer
# -------------------------
st.markdown("---")
