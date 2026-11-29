/* First card is the editorial lead: publishers prepend new articles to #latest .story-grid. */
(function () {
  "use strict";
  const cards = Array.from(document.querySelectorAll("#latest .story-grid > .story-card"));
  const read = card => {
    if (!card) return null;
    const link = card.querySelector("h3 a");
    const description = card.querySelector(".story-content > p");
    const category = card.querySelector(".story-meta .pill");
    const date = card.querySelector(".story-meta time, .story-meta span:not(.pill)");
    const href = link && link.getAttribute("href");
    if (!href || !/^\/articles\/[a-z0-9-]+$/.test(href) || !description || !category || !date) return null;
    return {href,title:link.textContent.trim(),description:description.textContent.trim(),category:category.textContent.trim(),date:date.textContent.trim()};
  };
  const featured = read(cards[0]);
  if (featured) {
    const isNews = featured.category.toLowerCase() === "news";
    document.getElementById("featured-label").textContent = (isNews ? "Featured News" : "Featured " + featured.category + " Guide") + " • " + featured.date;
    document.getElementById("hero-heading").textContent = "Featured: " + featured.title;
    document.getElementById("featured-description").textContent = featured.description;
    const link = document.getElementById("featured-link");
    link.href = featured.href;
    link.textContent = isNews ? "Read latest report →" : "Read latest guide →";
  }
  const news = cards.map(read).find(card => card && card.category.toLowerCase() === "news");
  if (news) {
    const link = document.getElementById("latest-news-link");
    link.href = news.href;
    link.textContent = news.title + " →";
    document.getElementById("latest-news-shortcut").href = news.href;
  }
})();
