from pathlib import Path
import csv
from itertools import chain
from datetime import datetime

if __package__:
    from .tweet_pages import pages
else:
    from tweet_pages import pages

API_KEY = ""
MAX_PAGES = 999
tweet_id = "1916042720134471964"  # tweet id
endpoint = "/twitter/tweet/replies"
params = {
    "tweetId": tweet_id,
    "cursor": ""
}

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
output_file = f"results/replies_{tweet_id}_{timestamp}.csv"


def strip_new_line(text):
    return text.replace('\n', ' ').replace('\r', ' ').strip() if text else ''


def write_to_file(writer, replies):
    for reply in replies:
        writer.writerow({
            "id": reply.get("id"),
            "url": reply.get("url"),
            "content": strip_new_line(reply.get("text")),
            "author": strip_new_line(reply.get("author").get("userName")),
            "created_at": reply.get("createdAt")
        })


def main():
    print("=== RUN CONFIGURATION ===")
    print(f"Tweet id: {tweet_id}")
    print("==========================")

    all_replies = 0
    batches = pages(endpoint, params, API_KEY, MAX_PAGES)
    first = next(batches, None)
    if not first:
        print("No replies found.")
        return

    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "url", "content", "author", "created_at"])
        writer.writeheader()
        for replies in chain([first], batches):
            write_to_file(writer, replies)
            all_replies += len(replies)

    print(f"Saved {all_replies} replies to {output_file}")


if __name__ == "__main__":
    main()
