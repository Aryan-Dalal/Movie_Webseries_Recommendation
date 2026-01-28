import pandas as pd
import pickle
import requests
from tqdm import tqdm
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from nltk.stem.porter import PorterStemmer
import os

API_KEY = "2e360a87b0eda9b69701937b14920969"
BASE_URL = "https://api.themoviedb.org/3"

# ==============================
# DATASET CREATION
# ==============================
def fetch_tv_shows(pages=5):
    shows = []
    for page in tqdm(range(1, pages + 1)):
        url = f"{BASE_URL}/tv/popular?api_key={API_KEY}&language=en-US&page={page}"
        response = requests.get(url)
        if response.status_code == 200:
            shows.extend(response.json().get("results", []))
    return shows

def fetch_detailed_info(tv_id):
    details = requests.get(f"{BASE_URL}/tv/{tv_id}?api_key={API_KEY}&language=en-US").json()
    credits = requests.get(f"{BASE_URL}/tv/{tv_id}/credits?api_key={API_KEY}&language=en-US").json()
    keywords = requests.get(f"{BASE_URL}/tv/{tv_id}/keywords?api_key={API_KEY}&language=en-US").json()

    data = {
        "id": details.get("id"),
        "title": details.get("name"),
        "overview": details.get("overview", ""),
        "genres": [g["name"] for g in details.get("genres", [])],
        "keywords": [k["name"] for k in keywords.get("results", [])],
        "cast": [c["name"] for c in credits.get("cast", [])[:3]],
        "crew": [c["name"] for c in credits.get("crew", []) if c.get("job") in ["Director", "Producer", "Writer"]][:2],
    }
    return data

def build_webseries_dataset(pages=5):
    shows = fetch_tv_shows(pages)
    data = []

    for show in tqdm(shows):
        try:
            info = fetch_detailed_info(show["id"])
            data.append(info)
        except:
            continue

    df = pd.DataFrame(data)
    df.dropna(subset=["overview"], inplace=True)
    df.drop_duplicates(subset=["title"], inplace=True)

    # Clean and process
    def replace_space(lst):
        return [i.replace(" ", "") for i in lst]

    df["overview"] = df["overview"].apply(lambda x: x.split())
    for col in ["genres", "keywords", "cast", "crew"]:
        df[col] = df[col].apply(replace_space)

    df["tags"] = df["overview"] + df["cast"] + df["genres"] + df["crew"] + df["keywords"]
    new_df = df[["id", "title", "tags"]]
    new_df["tags"] = new_df["tags"].apply(lambda x: " ".join(x).lower())

    # Stemming
    ps = PorterStemmer()
    new_df["tags"] = new_df["tags"].apply(lambda text: " ".join([ps.stem(word) for word in text.split()]))

    # Vectorize + similarity
    cv = CountVectorizer(max_features=5000, stop_words="english")
    vector = cv.fit_transform(new_df["tags"]).toarray()
    similarity = cosine_similarity(vector)

    os.makedirs("artifacts", exist_ok=True)
    pickle.dump(new_df, open("artifacts/webseries_list.pkl", "wb"))
    pickle.dump(similarity, open("artifacts/webseries_similarity.pkl", "wb"))

    return new_df, similarity

# ==============================
# LOAD DATA
# ==============================
if os.path.exists("artifacts/webseries_list.pkl"):
    webseries = pickle.load(open("artifacts/webseries_list.pkl", "rb"))
    similarity = pickle.load(open("artifacts/webseries_similarity.pkl", "rb"))
else:
    webseries, similarity = build_webseries_dataset()

# ==============================
# RECOMMENDATION FUNCTION
# ==============================
def get_recommendations(title, top_n=10):
    index = webseries[webseries["title"] == title].index[0]
    distances = sorted(list(enumerate(similarity[index])), reverse=True, key=lambda x: x[1])
    recommended_titles = []
    recommended_ids = []

    for i in distances[1:top_n+1]:
        recommended_titles.append(webseries.iloc[i[0]].title)
        recommended_ids.append(webseries.iloc[i[0]].id)

    # Fetch posters
    posters = []
    for tv_id in recommended_ids:
        url = f"{BASE_URL}/tv/{tv_id}?api_key={API_KEY}&language=en-US"
        response = requests.get(url).json()
        poster_path = response.get("poster_path")
        if poster_path:
            posters.append(f"https://image.tmdb.org/t/p/w500/{poster_path}")
        else:
            posters.append("https://via.placeholder.com/300x450/1a1a1a/ffcc00?text=No+Image")

    return recommended_titles, posters
