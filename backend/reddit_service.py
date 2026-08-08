"""Read-only Reddit search for real interview experiences, via the official API (asyncpraw).
No scraping - OAuth app credentials only, same ToS-safe approach as any Reddit API client.
"""
import os

import asyncpraw

SUBREDDITS = ["cscareerquestions", "interviews", "ExperiencedDevs", "recruitinghell"]


def _client():
    return asyncpraw.Reddit(
        client_id=os.environ["REDDIT_CLIENT_ID"],
        client_secret=os.environ["REDDIT_CLIENT_SECRET"],
        user_agent=os.environ.get("REDDIT_USER_AGENT", "job-application-assistant/1.0"),
    )


async def search_interview_experiences(company, role, limit=8):
    """Search a handful of career-focused subreddits for real interview experiences."""
    if not os.environ.get("REDDIT_CLIENT_ID") or not os.environ.get("REDDIT_CLIENT_SECRET"):
        return []

    query = f'"{company}" interview'
    results = []
    reddit = _client()
    try:
        subreddit = await reddit.subreddit("+".join(SUBREDDITS))
        async for submission in subreddit.search(query, sort="relevance", time_filter="all", limit=limit):
            results.append({
                "subreddit": str(submission.subreddit),
                "title": submission.title,
                "body_excerpt": (submission.selftext or "")[:600],
                "url": f"https://reddit.com{submission.permalink}",
            })
    finally:
        await reddit.close()
    return results
