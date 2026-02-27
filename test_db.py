import psycopg2

try:
    conn = psycopg2.connect(
        host="localhost",
        database="sales_db",
        user="postgres",
        password="adarsh02022004"
    )
    print("Connection successful!")
    conn.close()

except Exception as e:
    print("Connection failed:", e)