from selenium import webdriver
from selenium.webdriver.common.by import By
import pandas as pd
import time

def scrape_tweets(limit=200):

    driver = webdriver.Chrome()

    query = "%23nifty50 OR %23sensex OR %23banknifty OR %23intraday"

    driver.get(f"https://twitter.com/search?q={query}&f=live")

    time.sleep(5)

    tweets = []
    seen = set()

    while len(tweets) < limit:

        cards = driver.find_elements(By.TAG_NAME, "article")

        for card in cards:

            try:
                text = card.text

                if text not in seen:

                    seen.add(text)

                    tweets.append({
                        "content": text
                    })

            except:
                pass

        driver.execute_script(
            "window.scrollTo(0, document.body.scrollHeight);"
        )

        time.sleep(3)

    driver.quit()

    df = pd.DataFrame(tweets)

    # df.to_parquet("tweets.parquet", index=False)
    df.to_csv("tweets.csv", index=False)

    return df