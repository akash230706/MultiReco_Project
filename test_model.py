import pickle

print("1. Loading the Machine Learning Model...")
try:
    with open('recommender_model.pkl', 'rb') as f:
        data = pickle.load(f)
        df = data['dataframe']
        similarity = data['similarity']
    print(f"Success! Dataset loaded with {len(df)} items.")
except Exception as e:
    print(f"Failed to load model: {e}")
    exit()

print("\n2. Here are 5 random titles actually inside your dataset:")
print(df['title'].sample(5).tolist())

# Let's test the math directly
test_movie = "Avatar" 
print(f"\n3. Testing recommendations for: '{test_movie}'")

if test_movie in df['title'].values:
    idx = df[df['title'] == test_movie].index[0]
    sim_scores = sorted(list(enumerate(similarity[idx])), key=lambda x: x[1], reverse=True)[1:6]
    
    print("MATCHES FOUND:")
    for i in sim_scores:
        rec = df.iloc[i[0]]
        print(f" -> [{rec['category']}] {rec['title']}")
else:
    print(f"Error: '{test_movie}' is not in your dataset. Try typing one of the random titles printed above.")