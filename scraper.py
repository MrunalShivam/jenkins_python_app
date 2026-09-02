import re
import time
from selenium.webdriver.common.by import By


HASHTAGS = [
    "#nifty50",
    "#sensex",
    "#intraday",
    "#banknifty",
]

TARGET_PER_HASHTAG = 2000
MAX_NO_NEW_ROUNDS = 5


def extract_tweet_id(tweet_element):
    """
    Extract the unique tweet ID from the tweet's status URL.
    """

    try:
        links = tweet_element.find_elements(
            By.CSS_SELECTOR,
            'a[href*="/status/"]'
        )

        for link in links:

            href = link.get_attribute("href")

            if not href:
                continue

            match = re.search(
                r"/status/(\d+)",
                href
            )

            if match:
                return match.group(1)

    except Exception:
        pass

    return None


def extract_username(tweet_element):
    """
    Extract the username from the tweet.
    """

    try:
        links = tweet_element.find_elements(
            By.CSS_SELECTOR,
            'a[href^="/"]'
        )

        for link in links:

            href = link.get_attribute("href")

            if not href:
                continue

            if "/status/" in href:
                continue

            match = re.search(
                r"x\.com/([^/?]+)",
                href
            )

            if match:
                return match.group(1)

    except Exception:
        pass

    return ""


def extract_timestamp(tweet_element):
    """
    Extract tweet timestamp from the <time> element.
    """

    try:
        time_element = tweet_element.find_element(
            By.CSS_SELECTOR,
            "time"
        )

        timestamp = time_element.get_attribute(
            "datetime"
        )

        if timestamp:
            return timestamp

    except Exception:
        pass

    return None


def extract_content(tweet_element):
    """
    Extract the actual tweet text.
    """

    try:
        content_element = tweet_element.find_element(
            By.CSS_SELECTOR,
            '[data-testid="tweetText"]'
        )

        return content_element.text.strip()

    except Exception:
        # Fallback to the article's visible text
        return tweet_element.text.strip()


def extract_engagement(tweet_element):
    """
    Extract replies, reposts, likes and quotes.
    """

    metrics = {
        "likes": 0,
        "replies": 0,
        "reposts": 0,
        "quotes": 0,
    }

    try:

        buttons = tweet_element.find_elements(
            By.CSS_SELECTOR,
            "button"
        )

        for button in buttons:

            aria_label = (
                button.get_attribute("aria-label")
                or ""
            ).lower()

            if not aria_label:
                continue

            # Extract number from labels such as:
            # "25 Likes"
            # "10 Replies"
            # "100 Reposts"

            number_match = re.search(
                r"([\d,.]+[KkMm]?)",
                aria_label
            )

            if not number_match:
                continue

            number_text = number_match.group(1)

            value = parse_engagement_number(
                number_text
            )

            if "repl" in aria_label:

                metrics["replies"] = value

            elif (
                "repost" in aria_label
                or "retweet" in aria_label
            ):

                metrics["reposts"] = value

            elif "like" in aria_label:

                metrics["likes"] = value

            elif "quote" in aria_label:

                metrics["quotes"] = value

    except Exception:
        pass

    return metrics


def parse_engagement_number(value):
    """
    Convert values such as:
        25
        1,200
        1.5K
        2M

    into integers.
    """

    if not value:
        return 0

    value = value.upper().replace(",", "")

    try:

        if value.endswith("K"):

            return int(
                float(value[:-1]) * 1000
            )

        if value.endswith("M"):

            return int(
                float(value[:-1]) * 1_000_000
            )

        return int(float(value))

    except ValueError:

        return 0


def extract_hashtags(content):
    """
    Extract hashtags from tweet text.
    """

    if not content:
        return []

    return re.findall(
        r"(?<!\w)#([\w]+)",
        content
    )


def extract_mentions(content):
    """
    Extract @mentions from tweet text.
    """

    if not content:
        return []

    return re.findall(
        r"(?<!\w)@([\w_]+)",
        content
    )


def parse_tweet(tweet_element, search_hashtag):
    """
    Convert one browser-rendered tweet into
    a structured dictionary.
    """

    tweet_id = extract_tweet_id(
        tweet_element
    )

    content = extract_content(
        tweet_element
    )

    username = extract_username(
        tweet_element
    )

    timestamp = extract_timestamp(
        tweet_element
    )

    engagement = extract_engagement(
        tweet_element
    )

    hashtags = extract_hashtags(
        content
    )

    mentions = extract_mentions(
        content
    )

    return {
        "tweet_id": tweet_id,
        "username": username,
        "timestamp": timestamp,
        "content": content,
        "likes": engagement["likes"],
        "replies": engagement["replies"],
        "reposts": engagement["reposts"],
        "quotes": engagement["quotes"],
        "mentions": mentions,
        "hashtags": hashtags,
        "search_hashtag": search_hashtag,
    }


def collect_tweets_for_hashtag(
    driver,
    hashtag
):

    search_url = (
        "https://x.com/search"
        f"?q={hashtag}"
        "&src=typed_query"
        "&f=live"
    )

    print(
        f"Opening search page: {search_url}"
    )

    driver.get(search_url)

    # Give the page time to load
    time.sleep(5)

    tweets = {}

    no_new_data_count = 0

    while len(tweets) < TARGET_PER_HASHTAG:
        
        

        # Find currently loaded tweet elements
        tweet_elements = driver.find_elements(
            By.CSS_SELECTOR,
            "article"
        )
        

        previous_count = len(tweets)

        for tweet_element in tweet_elements:

            try:

                # Extract structured tweet data
                tweet = parse_tweet(
                    tweet_element,
                    hashtag
                )

                # ------------------------------------------------
                # IMPORTANT:
                # Use tweet ID instead of tweet text for
                # deduplication.
                # ------------------------------------------------

                tweet_id = tweet["tweet_id"]

                if not tweet_id:
                    continue

                if tweet_id not in tweets:

                    tweets[tweet_id] = tweet

                    if (
                        len(tweets)
                        >= TARGET_PER_HASHTAG
                    ):
                        break

            except Exception as exc:

                print(
                    f"Could not parse tweet: {exc}"
                )

                continue

        current_count = len(tweets)

        print(
            f"{hashtag}: "
            f"{current_count}/"
            f"{TARGET_PER_HASHTAG}"
        )

        # Check whether new tweets were found
        if current_count == previous_count:

            no_new_data_count += 1

        else:

            no_new_data_count = 0

        # Stop if scrolling is no longer producing
        # new unique tweets.
        if (
            no_new_data_count
            >= MAX_NO_NEW_ROUNDS
        ):

            print(
                f"No new tweets found for "
                f"{hashtag}. Stopping."
            )

            break

        # Scroll down to load more tweets
        driver.execute_script(
            "window.scrollTo("
            "0, document.body.scrollHeight"
            ");"
        )

        time.sleep(2)

    return list(
        tweets.values()
    )[:TARGET_PER_HASHTAG]


def collect_all_hashtags(driver):

    all_tweets = []

    for hashtag in HASHTAGS:

        print()
        print("=" * 50)
        print(
            f"Collecting {hashtag}"
        )
        print("=" * 50)

        tweets = collect_tweets_for_hashtag(
            driver,
            hashtag
        )

        all_tweets.extend(tweets)

        print(
            f"Finished {hashtag}: "
            f"{len(tweets)} tweets"
        )

    print()
    print("=" * 50)
    print(
        f"TOTAL TWEETS: {len(all_tweets)}"
    )
    print("=" * 50)

    return all_tweets
