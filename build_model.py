import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import pickle

def train():
    print("Loading Master Data...")
    df = pd.read_csv('master_data.csv')
    
    print("Vectorizing text (TF-IDF)...")
    tfidf = TfidfVectorizer(stop_words='english', max_features=5000)
    matrix = tfidf.fit_transform(df['tags'].fillna(''))

    print("Calculating Cosine Similarity...")
    sim = cosine_similarity(matrix)

    print("Saving Recommender Model...")
    with open('recommender_model.pkl', 'wb') as f:
        pickle.dump({'df': df, 'sim': sim}, f)
    print("SUCCESS: recommender_model.pkl created!")

if __name__ == "__main__":
    train()