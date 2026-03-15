# FLIX: Multi-Domain Recommendation Engine 🎬📚🎵

A full-stack, machine learning-powered recommendation system built for a B.Tech Data Science project. FLIX analyzes metadata across Movies, Books, and Songs to provide cross-domain recommendations using Content-Based Filtering, Natural Language Processing, and a persistent relational database.

## 🚀 Key Features
* **Hybrid Recommendation Engine:** Uses TF-IDF Vectorization and Cosine Similarity to find localized matches, with API fallbacks (TMDB, Google Books, iTunes) for trending live data.
* **Smart AI Chatbot:** Features a custom NLP-lite assistant that maps user moods (e.g., "scary", "happy") to genres and returns clickable HTML results.
* **Secure User Authentication:** Implements `Flask-Login` and `Werkzeug` password hashing (pbkdf2:sha256) for secure, multi-user session management.
* **Personalized Watchlist:** A relational SQLite database (`watchlist.db`) linking saved items to specific authenticated users.
* **Advanced Data Analytics:** An interactive Plotly dashboard showcasing dataset distributions, keyword frequency (with stop-word filtering), and personalized user watch-habits.

## 🛠️ Technology Stack
* **Backend:** Python, Flask, SQLite3
* **Machine Learning:** Pandas, Scikit-Learn (TF-IDF, Cosine Similarity)
* **Frontend:** HTML5, CSS3, JavaScript (AJAX/Fetch API)
* **Data Visualization:** Plotly
* **External APIs:** TMDB API, YouTube Data API v3, Google Books API, iTunes Search API

## ⚙️ How to Run Locally
*Note: The raw datasets (300MB+) and pre-computed `.pkl` models are excluded from this repository due to size constraints.*

1. **Clone the repository:**
   `git clone https://github.com/YourUsername/MultiReco_Project.git`
2. **Install dependencies:**
   `pip install -r requirements.txt`
3. **Generate the Machine Learning Model:**
   Download the datasets (link your data source here) and place them in the root folder. Run the model builder to generate the TF-IDF matrix:
   `python build_model.py`
4. **Initialize the Database:**
   `python init_db.py`
5. **Run the Application:**
   `python app.py`
   *Access the app at http://127.0.0.1:5000*