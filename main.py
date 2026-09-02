from scraper import collect_all_hashtags
from analysis import run_analysis
from selenium import webdriver


driver = webdriver.Chrome()
# Collect tweets
all_tweets = collect_all_hashtags(driver)

# Analyze collected tweets
results = run_analysis(all_tweets)
