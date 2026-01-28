document.addEventListener("DOMContentLoaded", function () {
  const recommendBtn = document.getElementById("recommend-btn");
  const seriesSelect = document.getElementById("series-select");
  const resultsDiv = document.getElementById("results");
  const selectedSeriesText = document.getElementById("selected-series");

  recommendBtn.addEventListener("click", async () => {
    const selectedSeries = seriesSelect.value;
    if (!selectedSeries) return alert("Please select a web series!");

    resultsDiv.innerHTML = `
      <div class="loading-state">
        <div class="loader"></div>
        Fetching recommendations...
      </div>
    `;
    selectedSeriesText.textContent = `Based on: ${selectedSeries}`;

    try {
      const response = await fetch("/webseries/recommend", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ series: selectedSeries })
      });
      const data = await response.json();
      displayRecommendations(data.titles, data.posters);
    } catch (err) {
      resultsDiv.innerHTML = "<p class='empty-state'>Failed to fetch recommendations.</p>";
    }
  });

  function displayRecommendations(titles, posters) {
    resultsDiv.innerHTML = "";
    if (titles.length === 0) {
      resultsDiv.innerHTML = "<p class='empty-state'>No recommendations found.</p>";
      return;
    }
    titles.forEach((title, index) => {
      const card = document.createElement("div");
      card.classList.add("movie-card");
      card.innerHTML = `
        <img src="${posters[index]}" alt="${title}">
        <p class="movie-title">${title}</p>
      `;
      resultsDiv.appendChild(card);
      card.animate([{ opacity: 0, transform: "translateY(20px)" }, { opacity: 1, transform: "translateY(0)" }], { duration: 400, easing: "ease-out" });
    });
  }
});
