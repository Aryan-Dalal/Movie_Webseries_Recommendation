import pandas as pd
import pickle
import ast
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from nltk.stem.porter import PorterStemmer
import os
import requests

API_KEY = "2e360a87b0eda9b69701937b14920969"
BASE_URL = "https://api.themoviedb.org/3"

# ==============================
# DATASET CREATION
# ==============================
def load_movies_dataset():
    movies = pd.read_csv("data/tmdb_5000_movies.csv")
    credits = pd.read_csv("data/tmdb_5000_credits.csv")
    movies = movies.merge(credits, on="title")
    movies = movies[['movie_id','title','overview','genres','keywords','cast','crew']]
    movies.dropna(subset=['overview'], inplace=True)
    movies.drop_duplicates(inplace=True)
    return movies

# ==============================
# CLEAN & PREPROCESS
# ==============================
def convert(text):
    """Convert stringified list of dicts to list of names"""
    try:
        l = [i['name'] for i in ast.literal_eval(text)]
        return l
    except:
        return []

def convert_cast(text):
    """Get top 3 cast members"""
    try:
        l = []
        counter = 0
        for i in ast.literal_eval(text):
            if counter < 3:
                l.append(i['name'])
            counter += 1
        return l
    except:
        return []

def fetch_director(text):
    """Get director name"""
    try:
        l = [i['name'] for i in ast.literal_eval(text) if i['job'] == 'Director']
        return l[:1]
    except:
        return []

def build_movies_dataset():
    movies = load_movies_dataset()
    movies['genres'] = movies['genres'].apply(convert)
    movies['keywords'] = movies['keywords'].apply(convert)
    movies['cast'] = movies['cast'].apply(convert_cast)
    movies['crew'] = movies['crew'].apply(fetch_director)

    # Remove spaces in multi-word names
    def remove_space(lst):
        return [i.replace(" ", "") for i in lst]

    for col in ['genres', 'keywords', 'cast', 'crew']:
        movies[col] = movies[col].apply(remove_space)

    # Create tags
    movies['overview'] = movies['overview'].apply(lambda x: x.split())
    movies['tags'] = movies['overview'] + movies['cast'] + movies['genres'] + movies['crew'] + movies['keywords']
    new_df = movies[['movie_id', 'title', 'tags']]
    new_df['tags'] = new_df['tags'].apply(lambda x: " ".join(x).lower())

    # Stemming
    ps = PorterStemmer()
    new_df['tags'] = new_df['tags'].apply(lambda x: " ".join([ps.stem(word) for word in x.split()]))

    # Vectorize + similarity
    cv = CountVectorizer(max_features=5000, stop_words='english')
    vector = cv.fit_transform(new_df['tags']).toarray()
    similarity = cosine_similarity(vector)

    # Save artifacts
    os.makedirs("artifacts", exist_ok=True)
    pickle.dump(new_df, open("artifacts/movie_list.pkl", "wb"))
    pickle.dump(similarity, open("artifacts/movie_similarity.pkl", "wb"))

    return new_df, similarity

# ==============================
# LOAD DATA
# ==============================
if os.path.exists("artifacts/movie_list.pkl"):
    movies_df = pickle.load(open("artifacts/movie_list.pkl", "rb"))
    similarity = pickle.load(open("artifacts/movie_similarity.pkl", "rb"))
else:
    movies_df, similarity = build_movies_dataset()

# ==============================
# RECOMMENDATION FUNCTION
# ==============================
def get_movie_recommendations(title, top_n=10):
    index = movies_df[movies_df['title'] == title].index[0]
    distances = sorted(list(enumerate(similarity[index])), reverse=True, key=lambda x: x[1])
    recommended_titles = []
    recommended_ids = []

    for i in distances[1:top_n+1]:
        recommended_titles.append(movies_df.iloc[i[0]].title)
        recommended_ids.append(movies_df.iloc[i[0]].movie_id)

    # Fetch posters from TMDB
    posters = []
    for movie_id in recommended_ids:
        url = f"{BASE_URL}/movie/{movie_id}?api_key={API_KEY}&language=en-US"
        response = requests.get(url).json()
        poster_path = response.get("poster_path")
        if poster_path:
            posters.append(f"https://image.tmdb.org/t/p/w500/{poster_path}")
        else:
            posters.append("https://via.placeholder.com/300x450/1a1a1a/ffcc00?text=No+Image")

    return recommended_titles, posters
