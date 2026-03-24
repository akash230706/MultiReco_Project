import sqlite3

def init_db():
    conn = sqlite3.connect('watchlist.db')
    c = conn.cursor()
    
    # Create Users Table
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  username TEXT UNIQUE NOT NULL, 
                  password_hash TEXT NOT NULL)''')
                  
    # Create Watchlist Table (Now linked to a user_id)
    c.execute('''CREATE TABLE IF NOT EXISTS watchlist 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  user_id INTEGER,
                  title TEXT, 
                  category TEXT, 
                  image TEXT,
                  FOREIGN KEY(user_id) REFERENCES users(id))''')

    # Create Reviews Table (NEW TABLE)
    c.execute('''CREATE TABLE IF NOT EXISTS reviews 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  user_id INTEGER,
                  item_id TEXT, 
                  item_type TEXT, 
                  rating INTEGER,
                  review_text TEXT,
                  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY(user_id) REFERENCES users(id))''')
                  
    conn.commit()
    conn.close()
    print("Database successfully initialized with User Authentication and Reviews support!")

if __name__ == "__main__":
    init_db()