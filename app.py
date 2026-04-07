from flask import Flask, render_template, request, redirect, jsonify, flash, url_for
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import requests
import pickle
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.io as pio
import re

app = Flask(__name__)
app.secret_key = 'your_super_secret_key_here' # Required for secure login sessions

# --- AUTHENTICATION SETUP ---
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' # Redirects here if they try to access a protected page

class User(UserMixin):
    def __init__(self, id, username):
        self.id = id
        self.username = username

@login_manager.user_loader
def load_user(user_id):
    conn = sqlite3.connect('watchlist.db')
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = c.fetchone()
    conn.close()
    if user:
        return User(id=user[0], username=user[1])
    return None

# --- LOAD MACHINE LEARNING MODEL ---
try:
    with open('recommender_model.pkl', 'rb') as f:
        data_ml = pickle.load(f)
        df_reco = data_ml['df']
        similarity = data_ml['sim']
except Exception as e:
    df_reco = pd.DataFrame()

# --- HELPER FUNCTIONS ---
def get_recos(title):
    if df_reco.empty or not title: return []
    try:
        title_search = str(title).lower().strip()
        matches = df_reco[df_reco['title'].str.lower() == title_search]
        if matches.empty:
            matches = df_reco[df_reco['title'].str.lower().str.contains(title_search, regex=False)]
            if matches.empty: return []
        idx = matches.index[0]
        scores = list(enumerate(similarity[idx]))
        scores = sorted(scores, key=lambda x: x[1], reverse=True)
        top_indices = [i[0] for i in scores[1:6]] 
        return df_reco.iloc[top_indices].to_dict('records')
    except: return []

def get_youtube_trailer(title):
    try:
        YOUTUBE_API_KEY = 'AIzaSyCs3Ckf54M9D6YXBY3FvbkuCnT5DKhVL7Q'
        params = {'part': 'snippet', 'q': f"{title} official trailer", 'key': YOUTUBE_API_KEY, 'maxResults': 1, 'type': 'video'}
        res = requests.get("https://www.googleapis.com/youtube/v3/search", params=params, timeout=5).json()
        if 'items' in res and len(res['items']) > 0:
            return res['items'][0]['id']['videoId']
        return ""
    except: return ""

# --- AUTHENTICATION ROUTES ---
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        hashed_password = generate_password_hash(password)
        
        try:
            conn = sqlite3.connect('watchlist.db')
            c = conn.cursor()
            c.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, hashed_password))
            conn.commit()
            conn.close()
            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username already exists. Choose a different one.', 'danger')
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = sqlite3.connect('watchlist.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username = ?", (username,))
        user_data = c.fetchone()
        conn.close()
        
        if user_data and check_password_hash(user_data[2], password):
            user = User(id=user_data[0], username=user_data[1])
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

# --- CORE ROUTES ---
@app.route('/')
@app.route('/home')
def index():
    TMDB_API_KEY = '04cf6046df35cd3b39bfeb84ba35789e'
    query = request.args.get('q', '')
    movies, books, songs = [], [], []
    
    if query:
        try:
            m_res = requests.get(f"https://api.themoviedb.org/3/search/movie?api_key={TMDB_API_KEY}&query={query}", timeout=5).json().get('results', [])
            movies = [{'id': m['id'], 'title': m['title'], 'image': f"https://image.tmdb.org/t/p/w500{m['poster_path']}"} for m in m_res if m.get('poster_path')]
        except: pass
        try:
            b_res = requests.get(f"https://www.googleapis.com/books/v1/volumes?q={query}&maxResults=10", timeout=5).json().get('items', [])
            books = [{'id': b['id'], 'title': b['volumeInfo'].get('title', 'Unknown'), 'image': b['volumeInfo'].get('imageLinks', {}).get('thumbnail', '')} for b in b_res if b.get('volumeInfo', {}).get('imageLinks')]
        except: pass
        try:
            s_res = requests.get(f"https://itunes.apple.com/search?term={query}&entity=song&limit=10", timeout=5).json().get('results', [])
            songs = [{'id': str(s['trackId']), 'title': s['trackName'], 'image': s.get('artworkUrl100', '').replace('100x100', '300x300')} for s in s_res]
        except: pass
    else:
        try:
            m_res = requests.get(f"https://api.themoviedb.org/3/trending/movie/week?api_key={TMDB_API_KEY}", timeout=5).json().get('results', [])
            movies = [{'id': m['id'], 'title': m['title'], 'image': f"https://image.tmdb.org/t/p/w500{m['poster_path']}"} for m in m_res if m.get('poster_path')]
        except: pass
        if not df_reco.empty:
            local_books = df_reco[df_reco['category'] == 'Books'].sample(15)
            books = [{'id': r['id'], 'title': r['title'], 'image': r['image']} for _, r in local_books.iterrows()]
        try:
            s_res = requests.get("https://itunes.apple.com/search?term=top+hits&entity=song&limit=10", timeout=5).json().get('results', [])
            songs = [{'id': str(s['trackId']), 'title': s['trackName'], 'image': s.get('artworkUrl100', '').replace('100x100', '300x300')} for s in s_res]
        except: pass

    data = {'Movies': movies, 'Books': books, 'Songs': songs}
    return render_template('home.html', data=data, query=query)

@app.route('/detail/<category>/<item_id>')
def detail(category, item_id):
    TMDB_API_KEY = '04cf6046df35cd3b39bfeb84ba35789e'
    item, trailer_id, preview_audio = {}, "", ""
    
    try:
        if category == 'Movies':
            res = requests.get(f"https://api.themoviedb.org/3/movie/{item_id}?api_key={TMDB_API_KEY}&append_to_response=release_dates", timeout=5).json()
            
            age_rating = None
            is_adult = res.get('adult', False)
            
            if is_adult:
                age_rating = "18+ (Adult Content)"
            elif 'release_dates' in res:
                certs = []
                for country_data in res['release_dates'].get('results', []):
                    if country_data['iso_3166_1'] in ['IN', 'US']: 
                        for release in country_data['release_dates']:
                            if release.get('certification'):
                                certs.append(release['certification'])
                if certs:
                    age_rating = certs[0]

            item = {
                'id': item_id, 
                'title': res.get('title'), 
                'desc': res.get('overview'), 
                'image': f"https://image.tmdb.org/t/p/original{res.get('backdrop_path')}" if res.get('backdrop_path') else "",
                'age_rating': age_rating 
            }
            trailer_id = get_youtube_trailer(item.get('title'))
            
        elif category == 'Books':
            try:
                # 1. Fetch from Google Books API
                api_res = requests.get(f"https://www.googleapis.com/books/v1/volumes/{item_id}", timeout=5)
                
                # 2. CRITICAL FIX: Force an error if Google returns a 404 (Not Found)
                api_res.raise_for_status() 
                
                vol = api_res.json().get('volumeInfo', {})
                if not vol.get('title'): 
                    raise ValueError("Empty volume data") # Force fallback if title is missing
                
                item = {
                    'id': item_id, 
                    'title': vol.get('title'), 
                    'desc': f"<b>Author:</b> {', '.join(vol.get('authors', ['Unknown']))}<br><br>{vol.get('description', 'No description.')}", 
                    'image': vol.get('imageLinks', {}).get('thumbnail', '').replace('zoom=1', 'zoom=3')
                }
            except Exception as e:
                # 3. Fallback: Since the API failed, look it up in your local df_reco dataset!
                local_match = df_reco[(df_reco['category'] == 'Books') & (df_reco['id'] == str(item_id))]
                if not local_match.empty:
                    book_data = local_match.iloc[0]
                    item = {
                        'id': item_id, 
                        'title': book_data['title'], 
                        'desc': "<i>(Loaded from local dataset)</i><br><br><b>Tags:</b> " + book_data.get('tags', 'No description available.'), 
                        'image': book_data['image']
                    }
                    
        elif category == 'Songs':
            res = requests.get(f"https://itunes.apple.com/lookup?id={item_id}", timeout=5).json()['results'][0]
            item = {'id': item_id, 'title': res.get('trackName'), 'desc': f"Artist: {res.get('artistName')}", 'image': res.get('artworkUrl100', '').replace('100x100', '800x800')}
            preview_audio = res.get('previewUrl')
    except Exception as e: 
        print(f"API Fetch Error: {e}")

    if 'id' not in item:
        item['id'] = item_id

    recos = []
    try:
        if item.get('title'):
            recos = get_recos(item.get('title'))
    except Exception as e:
        print(f"Recommendation Error: {e}")

    reviews = []
    try:
        conn = sqlite3.connect('watchlist.db')
        c = conn.cursor()
        c.execute('''SELECT r.id, r.user_id, r.rating, r.review_text, r.timestamp, u.username 
                     FROM reviews r 
                     JOIN users u ON r.user_id = u.id 
                     WHERE r.item_id = ? AND r.item_type = ? 
                     ORDER BY r.timestamp DESC''', (str(item_id), category))
        reviews = c.fetchall()
        conn.close()
    except Exception as e:
        print(f"Database error fetching reviews: {e}")

    return render_template('detail.html', 
                           item=item, 
                           category=category, 
                           recommendations=recos, 
                           trailer=trailer_id, 
                           audio=preview_audio,
                           reviews=reviews) 

# --- PROTECTED USER FEATURES ---
@app.route('/watchlist/add', methods=['POST'])
@login_required 
def add_watchlist():
    # FIXED: Added item_id extraction and database alignment
    item_id = request.form.get('item_id') 
    title = request.form.get('title')
    category = request.form.get('category')
    image = request.form.get('image')
    
    conn = sqlite3.connect('watchlist.db')
    c = conn.cursor()
    # Correct columns matching init_db.py schema
    c.execute("INSERT INTO watchlist (user_id, item_id, item_name, item_type, item_image) VALUES (?, ?, ?, ?, ?)", 
              (current_user.id, str(item_id), title, category, image))
    conn.commit()
    conn.close()
    flash(f'"{title}" added to your watchlist!', 'success')
    return redirect('/dashboard')

@app.route('/dashboard')
@login_required
def dashboard():
    conn = sqlite3.connect('watchlist.db')
    c = conn.cursor()
    c.execute("SELECT id, item_id, item_name, item_type, item_image FROM watchlist WHERE user_id = ?", (current_user.id,))
    items = c.fetchall()
    conn.close()
    return render_template('dashboard.html', items=items)

@app.route('/stats')
@login_required
def stats():
    # --- GLOBAL METRICS ---
    total_items = len(df_reco)
    cat_counts = df_reco['category'].value_counts().to_dict()
    metrics = {
        'total': total_items,
        'movies': cat_counts.get('Movies', 0),
        'books': cat_counts.get('Books', 0),
        'songs': cat_counts.get('Songs', 0)
    }

    # Graph 1: Distribution
    fig1 = px.pie(df_reco, names='category', title='Global Dataset Distribution', hole=0.4, color_discrete_sequence=['#E50914', '#555555', '#222222'])
    fig1.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
    graph1 = pio.to_html(fig1, full_html=False)
    
    # Graph 2: NEW AND IMPROVED - Most Popular Genres
    # Instead of random words, we specifically count recognizable genres
    genres_to_track = ['action', 'comedy', 'drama', 'horror', 'romance', 'thriller', 
                       'sci-fi', 'fantasy', 'adventure', 'documentary', 'mystery', 'animation']
    
    genre_counts = {genre: 0 for genre in genres_to_track}
    
    # Scan the tags column for these specific genres
    for tags in df_reco['tags'].dropna():
        tags_lower = str(tags).lower()
        for genre in genres_to_track:
            if genre in tags_lower:
                genre_counts[genre] += 1
                
    # Convert to a sorted DataFrame for Plotly
    df_genres = pd.DataFrame(list(genre_counts.items()), columns=['Genre', 'Count'])
    df_genres['Genre'] = df_genres['Genre'].str.title() # Capitalize names (e.g., 'Action')
    df_genres = df_genres[df_genres['Count'] > 0].sort_values(by='Count', ascending=True)
    
    # Create a clean horizontal bar chart
    fig2 = px.bar(df_genres, y='Genre', x='Count', orientation='h', 
                  title='Most Popular Genres in Database', 
                  color='Count', color_continuous_scale='Blues') # Used Blues to contrast with the red theme
                  
    fig2.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
    graph2 = pio.to_html(fig2, full_html=False)

   # Graph 3: NEW AND IMPROVED - Metadata Richness (Box Plot)
    # Calculates the number of tags per item
    df_reco['tag_length'] = df_reco['tags'].apply(lambda x: len(str(x).split()))
    
    # Switched from a messy overlapping histogram to a clean Box Plot
    fig3 = px.box(df_reco, x='category', y='tag_length', color='category', 
                  title='Metadata Richness Distribution by Domain',
                  labels={'category': 'Domain', 'tag_length': 'Number of Tags per Item'},
                  color_discrete_sequence=['#E50914', '#555555', '#222222'])
                  
    # showlegend=False because the x-axis already labels the categories
    fig3.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', 
                       font=dict(color='white'), showlegend=False)
    graph3 = pio.to_html(fig3, full_html=False)

    # --- USER SPECIFIC & DB METRICS ---
    conn = sqlite3.connect('watchlist.db')
    c = conn.cursor()
    
    # Graph 4: User Watchlist Tastes
    c.execute("SELECT item_type, COUNT(*) FROM watchlist WHERE user_id = ? GROUP BY item_type", (current_user.id,))
    watchlist_data = c.fetchall()

    if watchlist_data:
        df_watch = pd.DataFrame(watchlist_data, columns=['Category', 'Count'])
        fig4 = px.pie(df_watch, values='Count', names='Category', title=f"{current_user.username}'s Watchlist Tastes", color_discrete_sequence=px.colors.qualitative.Pastel)
        fig4.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
        graph4 = pio.to_html(fig4, full_html=False)
    else:
        graph4 = "<div style='padding: 60px 20px; text-align: center; color: #888; border: 1px dashed #444; border-radius: 8px;'>Add items to your Watchlist to unlock your personal taste analytics!</div>"

    # Graph 5: NEW STAT - Average Community Rating by Category
    c.execute("SELECT item_type, AVG(rating) FROM reviews GROUP BY item_type")
    rating_data = c.fetchall()
    conn.close()

    if rating_data:
        df_rating = pd.DataFrame(rating_data, columns=['Category', 'Average Rating'])
        df_rating['Average Rating'] = df_rating['Average Rating'].round(1) # Round to 1 decimal point
        fig5 = px.bar(df_rating, x='Category', y='Average Rating', title="Community Average Ratings", color='Category', color_discrete_sequence=['#E50914', '#888888', '#444444'])
        fig5.update_yaxes(range=[0, 5.5]) # Lock y-axis to account for 5 stars
        fig5.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
        graph5 = pio.to_html(fig5, full_html=False)
    else:
        graph5 = "<div style='padding: 60px 20px; text-align: center; color: #888; border: 1px dashed #444; border-radius: 8px;'>No community ratings yet. Start reviewing to unlock this graph!</div>"

    # Notice we pass graph5 into the template here!
    return render_template('stats.html', metrics=metrics, graph1=graph1, graph2=graph2, graph3=graph3, graph4=graph4, graph5=graph5)

@app.route('/chat', methods=['POST'])
def chat():
    user_msg = request.json.get('message', '').lower()
    mood_to_genre = {'happy': 'comedy', 'scary': 'horror', 'future': 'science fiction', 'love': 'romance', 'sad': 'drama', 'exciting': 'action', 'magic': 'fantasy', 'learning': 'documentary'}
    target_category = None
    if any(word in user_msg for word in ['movie', 'film', 'watch']): target_category = 'Movies'
    elif any(word in user_msg for word in ['book', 'read', 'novel']): target_category = 'Books'
    elif any(word in user_msg for word in ['song', 'listen', 'music']): target_category = 'Songs'
    stop_words = ['i', 'want', 'to', 'watch', 'a', 'some', 'feel', 'feeling', 'like', 'show', 'me', 'recommend', 'give', 'good', 'the', 'an', 'is', 'for']
    search_terms = []
    for word in user_msg.split():
        if word in mood_to_genre: search_terms.append(mood_to_genre[word])
        elif word not in stop_words and word not in ['movie', 'book', 'song', 'film', 'read', 'listen']: search_terms.append(word)
    if not search_terms: return jsonify({"reply": "Could you be a bit more specific? Try asking for 'a scary movie'!"})
    temp_df = df_reco if target_category is None else df_reco[df_reco['category'] == target_category]
    search_pattern = '|'.join([re.escape(term) for term in search_terms])
    bot_results = temp_df[temp_df['tags'].str.contains(search_pattern, na=False, case=False)].head(3).to_dict('records')
    if not bot_results: return jsonify({"reply": "I couldn't find a direct match. Try asking for a popular genre!"})
    reply = "Here is what I found for you:<br><br>"
    for r in bot_results:
        reply += f"• <a href='/detail/{r['category']}/{r['id']}' style='color: #E50914; text-decoration: none; font-weight: bold;'>{r['title']}</a> <span style='color: #888; font-size: 0.8rem;'>({r['category']})</span><br>"
    return jsonify({"reply": reply})

@app.route('/submit_review/<category>/<item_id>', methods=['POST'])
@login_required
def submit_review(category, item_id):
    rating = request.form.get('rating')
    review_text = request.form.get('review_text')

    if not rating:
        flash('Please select a star rating!', 'danger')
        return redirect(request.referrer)

    try:
        user_id = int(current_user.get_id())
    except TypeError:
        flash('Session error. Please log out and log back in.', 'danger')
        return redirect(url_for('login'))

    conn = sqlite3.connect('watchlist.db')
    c = conn.cursor()

    c.execute("SELECT id FROM reviews WHERE user_id = ? AND item_id = ? AND item_type = ?", 
              (user_id, item_id, category))
    existing = c.fetchone()

    if existing:
        c.execute("UPDATE reviews SET rating = ?, review_text = ?, timestamp = CURRENT_TIMESTAMP WHERE id = ?",
                  (int(rating), review_text, existing[0]))
        flash('Your review has been updated!', 'success')
    else:
        c.execute("INSERT INTO reviews (user_id, item_id, item_type, rating, review_text) VALUES (?, ?, ?, ?, ?)",
                  (user_id, item_id, category, int(rating), review_text))
        flash('Thank you for your review!', 'success')

    conn.commit()
    conn.close()
    
    return redirect(request.referrer)

@app.route('/delete_review/<int:review_id>', methods=['POST'])
@login_required
def delete_review(review_id):
    try:
        user_id = int(current_user.get_id())
    except TypeError:
        flash('Session error. Please log in again.', 'danger')
        return redirect(url_for('login'))

    conn = sqlite3.connect('watchlist.db')
    c = conn.cursor()

    c.execute("DELETE FROM reviews WHERE id = ? AND user_id = ?", (review_id, user_id))
    conn.commit()
    
    if c.rowcount > 0:
        flash('Your review has been successfully deleted.', 'success')
    else:
        flash('Unauthorized to delete this review.', 'danger')
        
    conn.close()
    return redirect(request.referrer)

@app.route('/autocomplete')
def autocomplete():
    query = request.args.get('q', '').lower()
    if not query or len(query) < 2: 
        return jsonify([])

    matches = df_reco[df_reco['title'].str.contains(query, case=False, na=False)].head(6)
    
    results = []
    for _, row in matches.iterrows():
        results.append({
            'title': row['title'],
            'category': row['category'],
            'id': row['id']
        })
        
    return jsonify(results)

@app.route('/remove_from_watchlist/<int:watchlist_id>', methods=['POST'])
@login_required
def remove_from_watchlist(watchlist_id):
    try:
        user_id = int(current_user.get_id())
    except TypeError:
        flash('Session error. Please log in again.', 'danger')
        return redirect(url_for('login'))

    conn = sqlite3.connect('watchlist.db')
    c = conn.cursor()

    c.execute("DELETE FROM watchlist WHERE id = ? AND user_id = ?", (watchlist_id, user_id))
    conn.commit()
    
    if c.rowcount > 0:
        flash('Item removed from your watchlist.', 'success')
    else:
        flash('Error removing item.', 'danger')
        
    conn.close()
    return redirect(url_for('dashboard'))

if __name__ == "__main__":
    app.run(debug=True)