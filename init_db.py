import sqlite3

def init_db():
    conn = sqlite3.connect('watchlist.db')
    c = conn.cursor()

    # 1. Handle Users Table
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  username TEXT UNIQUE, 
                  password TEXT)''')

    # 2. Handle Reviews Table
    c.execute('''CREATE TABLE IF NOT EXISTS reviews
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  user_id INTEGER, 
                  item_id TEXT, 
                  item_type TEXT,
                  rating INTEGER, 
                  review_text TEXT, 
                  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')

    # 3. FIX: Drop and Recreate Watchlist with CORRECT COLUMNS
    # This ensures the 'item_id' column physically exists in the database
    c.execute("DROP TABLE IF EXISTS watchlist")
    c.execute('''CREATE TABLE watchlist 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  user_id INTEGER, 
                  item_id TEXT, 
                  item_name TEXT, 
                  item_type TEXT, 
                  item_image TEXT)''')

    conn.commit()
    conn.close()
    print("✅ Database schema synchronized successfully!")

if __name__ == "__main__":
    init_db()