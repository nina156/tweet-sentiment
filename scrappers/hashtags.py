import re
from pathlib import Path
import csv
from itertools import chain
from datetime import datetime

if __package__:
    from .tweet_pages import pages
else:
    from tweet_pages import pages

# === CONFIGURATION ===
API_KEY = ""  # <-- tu trzeba dodać klucz apo
MAX_PAGES = 999
query_phrase = "#Trzaskowski2025"  # dla hasztagow #{hashtag}, dla użytkowników:{username}
query_type = "Latest"  # "Latest" albo "Top"
since = "2025-04-28_00:00:00_UTC"  # start (YYYY-MM-DD_HH:MM:SS_UTC)
until = "2025-05-05_00:00:00_UTC"  # end (YYYY-MM-DD_HH:MM:SS_UTC)
endpoint = "/twitter/tweet/advanced_search"

# Construct query
query = f"{query_phrase} since:{since} until:{until}"
params = {
    "query": query,
    "queryType": query_type,
    "cursor": ""
}

# Sanitize query for filename
safe_query = re.sub(r'[^a-zA-Z0-9_]+', '_', query_phrase)
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
output_file = f"results/tweets_{safe_query}_{timestamp}.csv"


def strip_new_line(text):
    return text.replace('\n', ' ').replace('\r', ' ').strip() if text else ''


def write_to_file(writer, tweets):
    for tweet in tweets:
        writer.writerow({
            "id": tweet.get("id"),
            "url": tweet.get("url"),
            "content": strip_new_line(tweet.get("text")),
            "author": strip_new_line(tweet.get("author").get("userName")),
            "created_at": tweet.get("createdAt")
        })


def main():
    print("=== RUN CONFIGURATION ===")
    print(f"Query: {query_phrase}")
    print(f"Query type: {query_type}")
    print(f"Since: {since}")
    print(f"Until: {until}")
    print("==========================")

    all_tweets = 0
    batches = pages(endpoint, params, API_KEY, MAX_PAGES)
    first = next(batches, None)
    if not first:
        print("No tweets found.")
        return

    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "url", "content", "author", "created_at"])
        writer.writeheader()
        for tweets in chain([first], batches):
            write_to_file(writer, tweets)
            all_tweets += len(tweets)

    print(f"Saved {all_tweets} tweets to {output_file}")


if __name__ == "__main__":
    main()
