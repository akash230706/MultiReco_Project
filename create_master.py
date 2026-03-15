import pandas as pd
import ast
import re

def clean_data():
    master_list = []

    # 1. PROCESS MOVIES
    print("Step 1: Processing Movies...")
    try:
        movies = pd.read_csv('tmdb_5000_movies.csv')
        credits = pd.read_csv('tmdb_5000_credits.csv')
        movies = movies.merge(credits, on='title')
        def get_names(obj):
            try: return " ".join([i['name'] for i in ast.literal_eval(obj)])
            except: return ""
        movies_df = pd.DataFrame()
        movies_df['id'] = movies['movie_id'].astype(str)
        movies_df['title'] = movies['title']
        movies_df['category'] = 'Movies'
        movies_df['tags'] = (movies['overview'].fillna('') + " " + 
                             movies['genres'].apply(get_names) + " " + 
                             movies['cast'].apply(get_names))
        movies_df['image'] = "" # Fetched via TMDB API in app.py
        master_list.append(movies_df)
    except Exception as e: print(f"Movie Error: {e}")

    # 2. PROCESS NEW GOODREADS BOOKS (Your new file!)
    print("Step 2: Processing Best Books Ever CSV...")
    try:
        books = pd.read_csv('books_1.Best_Books_Ever.csv')
        
        # Sampling 15,000 for speed/memory safety
        if len(books) > 15000:
            books = books.sample(15000, random_state=42)
            
        books_df = pd.DataFrame()
        books_df['id'] = books['bookId'].astype(str)
        books_df['title'] = books['title']
        books_df['category'] = 'Books'
        
        # Clean genres column for the ML engine
        clean_genres = books['genres'].str.replace(r"[\[\]\']", "", regex=True).fillna('')
        
        # Build rich tags for better ML recommendations
        books_df['tags'] = (books['title'].fillna('') + " " + 
                            books['author'].fillna('') + " " + 
                            books['description'].fillna('') + " " + 
                            clean_genres)
        
        # CRITICAL: We save the cover image URL directly!
        books_df['image'] = books['coverImg'].fillna('')
        
        master_list.append(books_df)
        print(f" -> Successfully loaded {len(books_df)} books WITH images.")
    except Exception as e: print(f"Book Error: {e}")

    # 3. PROCESS SONGS
    print("Step 3: Processing Songs...")
    try:
        songs = pd.read_csv('tracks_features.csv')
        if len(songs) > 15000:
            songs = songs.sample(15000, random_state=42)
        songs_df = pd.DataFrame()
        songs_df['id'] = songs['id'].astype(str)
        songs_df['title'] = songs['name']
        songs_df['category'] = 'Songs'
        clean_artists = songs['artists'].str.replace(r"[\[\]\']", "", regex=True)
        songs_df['tags'] = songs_df['title'] + " " + clean_artists + " " + songs['year'].astype(str)
        songs_df['image'] = "" # Fetched via iTunes API in app.py
        master_list.append(songs_df)
    except Exception as e: print(f"Song Error: {e}")

    # 4. MERGE
    if master_list:
        master = pd.concat(master_list, ignore_index=True)
        master['tags'] = master['tags'].str.lower().fillna('')
        master.to_csv('master_data.csv', index=False)
        print("\nSUCCESS: master_data.csv created with localized book images!")

if __name__ == "__main__":
    clean_data()