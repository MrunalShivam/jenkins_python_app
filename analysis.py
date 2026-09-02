
"""
analysis.py

Analysis module for X/Twitter financial tweets.

Expected input:
    all_tweets = collect_all_hashtags(driver)

Usage:
    from analysis import run_analysis

    results = run_analysis(all_tweets)
"""

import re
import math
import pandas as pd

from collections import Counter


# ============================================================
# FINANCIAL SENTIMENT WORDS
# ============================================================

BULLISH_WORDS = {
    "bullish",
    "buy",
    "buying",
    "long",
    "breakout",
    "breakouts",
    "uptrend",
    "rally",
    "rising",
    "rise",
    "strong",
    "strength",
    "positive",
    "profit",
    "profits",
    "gain",
    "gains",
    "higher",
    "high",
    "surge",
    "surging",
    "rocket",
    "moon",
    "support",
    "recovery",
    "recover",
    "outperform",
    "outperformance",
    "target",
    "targets",
    "accumulate",
    "accumulation",
}

BEARISH_WORDS = {
    "bearish",
    "sell",
    "selling",
    "short",
    "breakdown",
    "breakdowns",
    "downtrend",
    "fall",
    "falling",
    "weak",
    "weakness",
    "negative",
    "loss",
    "losses",
    "lower",
    "low",
    "crash",
    "crashing",
    "drop",
    "dropping",
    "decline",
    "declining",
    "resistance",
    "rejection",
    "reject",
    "underperform",
    "underperformance",
    "dump",
    "dumping",
}


# ============================================================
# 1. CLEAN TWEET TEXT
# ============================================================

def clean_tweet_text(text):
    """
    Clean tweet text before analysis.

    Removes:
        - URLs
        - @mentions
        - # symbols
        - extra whitespace
    """

    if not text:
        return ""

    text = str(text)

    # Remove URLs
    text = re.sub(
        r"https?://\S+|www\.\S+",
        "",
        text
    )

    # Remove mentions
    text = re.sub(
        r"@\w+",
        "",
        text
    )

    # Remove hashtag symbol
    # but preserve the hashtag word
    text = re.sub(
        r"#",
        "",
        text
    )

    # Remove excessive whitespace
    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# ============================================================
# 2. SENTIMENT ANALYSIS
# ============================================================

def calculate_sentiment(text):
    """
    Calculate basic financial sentiment.

    Returns:
        sentiment
        sentiment_score
        bullish_count
        bearish_count
    """

    if not text:
        return {
            "sentiment": "neutral",
            "sentiment_score": 0.0,
            "bullish_count": 0,
            "bearish_count": 0,
        }

    words = re.findall(
        r"\b[a-zA-Z]+\b",
        text.lower()
    )

    bullish_count = sum(
        1
        for word in words
        if word in BULLISH_WORDS
    )

    bearish_count = sum(
        1
        for word in words
        if word in BEARISH_WORDS
    )

    total_words = max(
        len(words),
        1
    )

    # Normalize score by text length
    score = (
        bullish_count - bearish_count
    ) / math.sqrt(total_words)

    # Classify sentiment
    if score > 0.5:
        sentiment = "bullish"

    elif score < -0.5:
        sentiment = "bearish"

    else:
        sentiment = "neutral"

    return {
        "sentiment": sentiment,
        "sentiment_score": round(
            score,
            4
        ),
        "bullish_count": bullish_count,
        "bearish_count": bearish_count,
    }


# ============================================================
# 3. ANALYZE INDIVIDUAL TWEETS
# ============================================================

def analyze_tweets(tweets):
    """
    Add analysis fields to every tweet.
    """

    analyzed_tweets = []

    for tweet in tweets:

        tweet_copy = tweet.copy()

        content = tweet_copy.get(
            "content",
            ""
        )

        # Clean text
        cleaned_text = clean_tweet_text(
            content
        )

        # Sentiment
        sentiment = calculate_sentiment(
            cleaned_text
        )

        tweet_copy["cleaned_text"] = (
            cleaned_text
        )

        tweet_copy["sentiment"] = (
            sentiment["sentiment"]
        )

        tweet_copy["sentiment_score"] = (
            sentiment["sentiment_score"]
        )

        tweet_copy["bullish_words"] = (
            sentiment["bullish_count"]
        )

        tweet_copy["bearish_words"] = (
            sentiment["bearish_count"]
        )

        # Engagement
        likes = tweet_copy.get(
            "likes",
            0
        )

        replies = tweet_copy.get(
            "replies",
            0
        )

        reposts = tweet_copy.get(
            "reposts",
            0
        )

        quotes = tweet_copy.get(
            "quotes",
            0
        )

        tweet_copy["total_engagement"] = (
            likes
            + replies
            + reposts
            + quotes
        )

        analyzed_tweets.append(
            tweet_copy
        )

    return analyzed_tweets


# ============================================================
# 4. CONVERT TO DATAFRAME
# ============================================================

def tweets_to_dataframe(tweets):
    """
    Convert analyzed tweets into pandas DataFrame.
    """

    df = pd.DataFrame(tweets)

    if df.empty:
        return df

    numeric_columns = [
        "likes",
        "replies",
        "reposts",
        "quotes",
        "sentiment_score",
        "bullish_words",
        "bearish_words",
        "total_engagement",
    ]

    for column in numeric_columns:

        if column in df.columns:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            ).fillna(0)

    return df


# ============================================================
# 5. SENTIMENT SUMMARY
# ============================================================

def sentiment_summary(df):
    """
    Calculate bullish/neutral/bearish distribution.
    """

    if df.empty:
        return pd.DataFrame()

    summary = (
        df["sentiment"]
        .value_counts()
        .rename_axis("sentiment")
        .reset_index(
            name="tweets"
        )
    )

    total = summary["tweets"].sum()

    summary["percentage"] = (
        summary["tweets"]
        / total
        * 100
    ).round(2)

    return summary


# ============================================================
# 6. HASHTAG ANALYSIS
# ============================================================

def analyze_hashtags(df):
    """
    Find the most frequently used hashtags.
    """

    if df.empty:
        return pd.DataFrame()

    counter = Counter()

    for hashtags in df["hashtags"]:

        if not isinstance(
            hashtags,
            list
        ):
            continue

        for hashtag in hashtags:

            if hashtag:

                counter[
                    hashtag.lower()
                ] += 1

    return pd.DataFrame(
        counter.most_common(),
        columns=[
            "hashtag",
            "count",
        ]
    )


# ============================================================
# 7. MENTION ANALYSIS
# ============================================================

def analyze_mentions(df):
    """
    Find the most frequently mentioned users.
    """

    if df.empty:
        return pd.DataFrame()

    counter = Counter()

    for mentions in df["mentions"]:

        if not isinstance(
            mentions,
            list
        ):
            continue

        for mention in mentions:

            if mention:

                counter[
                    mention.lower()
                ] += 1

    return pd.DataFrame(
        counter.most_common(),
        columns=[
            "username",
            "mentions",
        ]
    )


# ============================================================
# 8. USER ANALYSIS
# ============================================================

def analyze_users(df):
    """
    Analyze users based on:
        - tweet count
        - likes
        - replies
        - reposts
        - engagement
        - average sentiment
    """

    if df.empty:
        return pd.DataFrame()

    user_stats = (
        df.groupby("username")
        .agg(
            tweets=(
                "tweet_id",
                "count"
            ),
            likes=(
                "likes",
                "sum"
            ),
            replies=(
                "replies",
                "sum"
            ),
            reposts=(
                "reposts",
                "sum"
            ),
            total_engagement=(
                "total_engagement",
                "sum"
            ),
            average_sentiment=(
                "sentiment_score",
                "mean"
            ),
        )
        .reset_index()
    )

    user_stats[
        "average_sentiment"
    ] = user_stats[
        "average_sentiment"
    ].round(4)

    return user_stats.sort_values(
        "total_engagement",
        ascending=False
    )


# ============================================================
# 9. SEARCH HASHTAG ANALYSIS
# ============================================================

def analyze_by_search_hashtag(df):
    """
    Compare sentiment between:
        #nifty50
        #sensex
        #intraday
        #banknifty
    """

    if df.empty:
        return pd.DataFrame()

    result = (
        df.groupby("search_hashtag")
        .agg(
            tweets=(
                "tweet_id",
                "count"
            ),
            average_sentiment=(
                "sentiment_score",
                "mean"
            ),
            bullish=(
                "sentiment",
                lambda x:
                (x == "bullish").sum()
            ),
            neutral=(
                "sentiment",
                lambda x:
                (x == "neutral").sum()
            ),
            bearish=(
                "sentiment",
                lambda x:
                (x == "bearish").sum()
            ),
            total_likes=(
                "likes",
                "sum"
            ),
            total_reposts=(
                "reposts",
                "sum"
            ),
            total_engagement=(
                "total_engagement",
                "sum"
            ),
        )
        .reset_index()
    )

    result[
        "bullish_percentage"
    ] = (
        result["bullish"]
        / result["tweets"]
        * 100
    ).round(2)

    result[
        "neutral_percentage"
    ] = (
        result["neutral"]
        / result["tweets"]
        * 100
    ).round(2)

    result[
        "bearish_percentage"
    ] = (
        result["bearish"]
        / result["tweets"]
        * 100
    ).round(2)

    result[
        "average_sentiment"
    ] = result[
        "average_sentiment"
    ].round(4)

    return result


# ============================================================
# 10. TIME SERIES ANALYSIS
# ============================================================

def analyze_time_series(df):
    """
    Analyze sentiment over time.
    """

    if df.empty:
        return pd.DataFrame()

    data = df.copy()

    data["timestamp"] = pd.to_datetime(
        data["timestamp"],
        errors="coerce"
    )

    data = data.dropna(
        subset=["timestamp"]
    )

    if data.empty:
        return pd.DataFrame()

    data["date"] = (
        data["timestamp"]
        .dt.date
    )

    result = (
        data.groupby("date")
        .agg(
            tweets=(
                "tweet_id",
                "count"
            ),
            average_sentiment=(
                "sentiment_score",
                "mean"
            ),
            bullish=(
                "sentiment",
                lambda x:
                (x == "bullish").sum()
            ),
            neutral=(
                "sentiment",
                lambda x:
                (x == "neutral").sum()
            ),
            bearish=(
                "sentiment",
                lambda x:
                (x == "bearish").sum()
            ),
            engagement=(
                "total_engagement",
                "sum"
            ),
        )
        .reset_index()
    )

    result[
        "average_sentiment"
    ] = result[
        "average_sentiment"
    ].round(4)

    return result


# ============================================================
# 11. TOP ENGAGEMENT TWEETS
# ============================================================

def top_engagement_tweets(
    df,
    n=20
):
    """
    Return tweets with highest engagement.
    """

    if df.empty:
        return pd.DataFrame()

    columns = [
        "tweet_id",
        "username",
        "content",
        "sentiment",
        "sentiment_score",
        "likes",
        "replies",
        "reposts",
        "quotes",
        "total_engagement",
    ]

    available_columns = [
        column
        for column in columns
        if column in df.columns
    ]

    return (
        df[available_columns]
        .sort_values(
            "total_engagement",
            ascending=False
        )
        .head(n)
    )


# ============================================================
# 12. OVERALL MARKET SENTIMENT
# ============================================================

def calculate_market_sentiment(df):
    """
    Calculate overall sentiment across all tweets.
    """

    if df.empty:

        return {
            "market_sentiment": "neutral",
            "average_score": 0,
            "bullish_percentage": 0,
            "neutral_percentage": 0,
            "bearish_percentage": 0,
        }

    total = len(df)

    bullish = (
        df["sentiment"]
        == "bullish"
    ).sum()

    neutral = (
        df["sentiment"]
        == "neutral"
    ).sum()

    bearish = (
        df["sentiment"]
        == "bearish"
    ).sum()

    average_score = (
        df["sentiment_score"]
        .mean()
    )

    bullish_percentage = (
        bullish
        / total
        * 100
    )

    neutral_percentage = (
        neutral
        / total
        * 100
    )

    bearish_percentage = (
        bearish
        / total
        * 100
    )

    if average_score > 0.2:

        market_sentiment = "bullish"

    elif average_score < -0.2:

        market_sentiment = "bearish"

    else:

        market_sentiment = "neutral"

    return {
        "market_sentiment":
            market_sentiment,

        "average_score":
            round(
                average_score,
                4
            ),

        "bullish_percentage":
            round(
                bullish_percentage,
                2
            ),

        "neutral_percentage":
            round(
                neutral_percentage,
                2
            ),

        "bearish_percentage":
            round(
                bearish_percentage,
                2
            ),
    }


# ============================================================
# 13. EXPORT RESULTS
# ============================================================

def export_analysis(
    df,
    sentiment_df,
    hashtag_df,
    mention_df,
    user_df,
    search_hashtag_df,
    time_df,
    top_tweets
):
    """
    Save analysis results to CSV files.
    """

    df.to_csv(
        "tweets_analyzed.csv",
        index=False
    )

    sentiment_df.to_csv(
        "sentiment_summary.csv",
        index=False
    )

    hashtag_df.to_csv(
        "hashtag_analysis.csv",
        index=False
    )

    mention_df.to_csv(
        "mention_analysis.csv",
        index=False
    )

    user_df.to_csv(
        "user_analysis.csv",
        index=False
    )

    search_hashtag_df.to_csv(
        "hashtag_sentiment_analysis.csv",
        index=False
    )

    time_df.to_csv(
        "time_series_analysis.csv",
        index=False
    )

    top_tweets.to_csv(
        "top_engagement_tweets.csv",
        index=False
    )

    print(
        "\nAnalysis files exported successfully."
    )


# ============================================================
# 14. MAIN ANALYSIS FUNCTION
# ============================================================

def run_analysis(all_tweets):
    """
    Run the complete analysis pipeline.

    Input:
        all_tweets - list returned by scraper.py

    Output:
        dictionary containing all analysis DataFrames.
    """

    print()
    print("=" * 60)
    print("STARTING TWEET ANALYSIS")
    print("=" * 60)

    if not all_tweets:

        print(
            "No tweets received for analysis."
        )

        return None

    # --------------------------------------------------------
    # Analyze individual tweets
    # --------------------------------------------------------

    analyzed_tweets = analyze_tweets(
        all_tweets
    )

    # --------------------------------------------------------
    # Convert to DataFrame
    # --------------------------------------------------------

    df = tweets_to_dataframe(
        analyzed_tweets
    )

    if df.empty:

        print(
            "DataFrame is empty."
        )

        return None

    print(
        f"\nTweets analyzed: {len(df)}"
    )

    # --------------------------------------------------------
    # Run analysis modules
    # --------------------------------------------------------

    sentiment_df = sentiment_summary(
        df
    )

    hashtag_df = analyze_hashtags(
        df
    )

    mention_df = analyze_mentions(
        df
    )

    user_df = analyze_users(
        df
    )

    search_hashtag_df = (
        analyze_by_search_hashtag(df)
    )

    time_df = analyze_time_series(
        df
    )

    top_tweets = top_engagement_tweets(
        df,
        n=20
    )

    market_sentiment = (
        calculate_market_sentiment(df)
    )

    # ========================================================
    # PRINT OVERALL RESULTS
    # ========================================================

    print()
    print("=" * 60)
    print("OVERALL MARKET SENTIMENT")
    print("=" * 60)

    print(
        "Market Sentiment :",
        market_sentiment[
            "market_sentiment"
        ].upper()
    )

    print(
        "Average Score    :",
        market_sentiment[
            "average_score"
        ]
    )

    print(
        "Bullish          :",
        f"{market_sentiment['bullish_percentage']}%"
    )

    print(
        "Neutral          :",
        f"{market_sentiment['neutral_percentage']}%"
    )

    print(
        "Bearish          :",
        f"{market_sentiment['bearish_percentage']}%"
    )

    # ========================================================
    # SENTIMENT SUMMARY
    # ========================================================

    print()
    print("=" * 60)
    print("SENTIMENT SUMMARY")
    print("=" * 60)

    if not sentiment_df.empty:

        print(
            sentiment_df.to_string(
                index=False
            )
        )

    # ========================================================
    # HASHTAG SENTIMENT
    # ========================================================

    print()
    print("=" * 60)
    print("HASHTAG SENTIMENT")
    print("=" * 60)

    if not search_hashtag_df.empty:

        print(
            search_hashtag_df.to_string(
                index=False
            )
        )

    # ========================================================
    # TOP HASHTAGS
    # ========================================================

    print()
    print("=" * 60)
    print("TOP HASHTAGS")
    print("=" * 60)

    if not hashtag_df.empty:

        print(
            hashtag_df
            .head(20)
            .to_string(
                index=False
            )
        )

    # ========================================================
    # TOP USERS
    # ========================================================

    print()
    print("=" * 60)
    print("TOP USERS BY ENGAGEMENT")
    print("=" * 60)

    if not user_df.empty:

        print(
            user_df
            .head(20)
            .to_string(
                index=False
            )
        )

    # ========================================================
    # TOP TWEETS
    # ========================================================

    print()
    print("=" * 60)
    print("TOP ENGAGEMENT TWEETS")
    print("=" * 60)

    if not top_tweets.empty:

        display_columns = [
            "username",
            "sentiment",
            "likes",
            "replies",
            "reposts",
            "total_engagement",
        ]

        available_columns = [
            column
            for column in display_columns
            if column in top_tweets.columns
        ]

        print(
            top_tweets[
                available_columns
            ].to_string(
                index=False
            )
        )

    # ========================================================
    # EXPORT RESULTS
    # ========================================================

    export_analysis(
        df,
        sentiment_df,
        hashtag_df,
        mention_df,
        user_df,
        search_hashtag_df,
        time_df,
        top_tweets,
    )

    print()
    print("=" * 60)
    print("ANALYSIS COMPLETED")
    print("=" * 60)

    # ========================================================
    # RETURN EVERYTHING
    # ========================================================

    return {
        "tweets": df,

        "sentiment":
            sentiment_df,

        "hashtags":
            hashtag_df,

        "mentions":
            mention_df,

        "users":
            user_df,

        "hashtag_sentiment":
            search_hashtag_df,

        "time_series":
            time_df,

        "top_tweets":
            top_tweets,

        "market_sentiment":
            market_sentiment,
    }


# ============================================================
# OPTIONAL DIRECT EXECUTION
# ============================================================

if __name__ == "__main__":


    print(
        "analysis.py contains the analysis functions."
    )

    print(
        "Import run_analysis() from your main program."
    )

