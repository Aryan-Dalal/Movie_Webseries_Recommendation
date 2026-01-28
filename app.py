from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import os

# Import dataset operations and recommendation functions
from movies import get_movie_recommendations, movies_df
from webseries import get_recommendations, webseries

app = Flask(__name__)
CORS(app)

# ==============================
# DASHBOARD ROUTE
# ==============================
@app.route("/")
def dashboard():
    """
    Dashboard page where user selects mood and chooses
    either movies or web series recommendations
    """
    moods = ["happy", "sad", "romantic", "thrilling", "adventurous"]
    return render_template("dashboard.html", moods=moods)


# ==============================
# MOVIES PAGE
# ==============================
@app.route("/movies")
def movies_page():
    """
    Page to select a movie and get recommendations
    """
    movie_list = movies_df['title'].tolist()
    return render_template("movies.html", movie_list=movie_list)


# ==============================
# MOVIES RECOMMENDATION API
# ==============================
@app.route("/movies/recommend", methods=["POST"])
def recommend_movies():
    data = request.json
    title = data.get("movie")
    if title:
        titles, posters = get_movie_recommendations(title)
        return jsonify({"titles": titles, "posters": posters})
    return jsonify({"titles": [], "posters": []})


# ==============================
# WEB SERIES PAGE
# ==============================
@app.route("/webseries")
def webseries_page():
    """
    Page to select a web series and get recommendations
    """
    series_list = webseries['title'].tolist()
    return render_template("webseries.html", series_list=series_list)


# ==============================
# WEB SERIES RECOMMENDATION API
# ==============================
@app.route("/webseries/recommend", methods=["POST"])
def recommend_webseries():
    data = request.json
    title = data.get("series")
    if title:
        titles, posters = get_recommendations(title)
        return jsonify({"titles": titles, "posters": posters})
    return jsonify({"titles": [], "posters": []})


# ==============================
# RUN APP
# ==============================
if __name__ == "__main__":
    app.run(debug=True)
